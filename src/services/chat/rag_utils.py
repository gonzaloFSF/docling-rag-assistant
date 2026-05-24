"""Helpers for grounding: context serialization from retrieval and LLM JSON cleanup."""

import json
import re
from typing import Any, Dict, List, Optional

from langchain_core.documents import Document
from langchain_core.retrievers import BaseRetriever

from src.config.config import settings
from src.services.chat.image_extractor import build_image_key_from_ref
from src.services.chat.prompts import CONTEXT_PLACEHOLDER, QUESTION_PLACEHOLDER, RAG_SYSTEM_PROMPT
from src.services.models.loaders import initialize_milvus_vector_store, load_embeddings_model_and_tokenizer
from src.utils.common import get_absolute_path
from src.utils.enums import ChunkItemType, ChunkMetadataKeys, DocItemKeys, MetadataKeys

_OPEN_BRACE = "{"
_CLOSE_BRACE = "}"
_MARKDOWN_CODE_BLOCK_PATTERN = r"^```(?:json)?\s*\n?"
_MARKDOWN_CODE_BLOCK_END_PATTERN = r"\n?```\s*$"
_DEFAULT_K = 8
_DEFAULT_SEARCH_TYPE = "similarity"
_UNKNOWN_SOURCE = "desconocido"
_CONTENT_KEY = "content"
_IMAGE_ID_KEY = "image_id"
_PAGE_KEY = "page"
_SOURCE_KEY = "source"
_TYPE_KEY = "type"


def _extract_human_page(metadata: Dict[str, Any]) -> Optional[int]:

    document_meta_layer = metadata.get(MetadataKeys.DL_META.value)
    bundled_document_slices = document_meta_layer.get(DocItemKeys.DOC_ITEMS.value, [])
    provider_payload = bundled_document_slices[0].get(DocItemKeys.PROVIDER.value)

    popped_page_descriptor = provider_payload.pop()

    return popped_page_descriptor[DocItemKeys.PAGE_NO.value]


def _build_context_item(document_record: Document) -> Dict[str, Any]:

    chunk_type_marker = document_record.metadata.get(
        ChunkMetadataKeys.ITEM_TYPE.value,
        ChunkItemType.TEXT.value,
    )

    flattened_row = {
        _SOURCE_KEY: document_record.metadata.get(MetadataKeys.SOURCE.value) or _UNKNOWN_SOURCE,
        _PAGE_KEY: _extract_human_page(document_record.metadata),
        _TYPE_KEY: chunk_type_marker,
        _CONTENT_KEY: document_record.page_content.strip(),
    }

    if chunk_type_marker != ChunkItemType.PICTURE.value:
        return flattened_row

    picture_identity_handle = document_record.metadata.get(ChunkMetadataKeys.PICTURE_REF.value)
    flattened_row[_IMAGE_ID_KEY] = build_image_key_from_ref(picture_identity_handle)

    return flattened_row


def _should_keep_full_item(
    accumulated_character_count: int,
    item_content_piece: str,
    max_context_characters: int,
) -> bool:

    extended_total = accumulated_character_count + len(item_content_piece)

    return extended_total <= max_context_characters


def _truncate_item_content(content_slice: str, remaining_room_units: int) -> str:

    if remaining_room_units <= 0:
        return ""

    return content_slice[:remaining_room_units]


def _attach_truncated_context_row(
    mutable_row: Dict[str, Any],
    context_bucket_rows: List[Dict[str, Any]],
    cumulative_character_budget: int,
    max_character_ceiling: int,
) -> None:

    slack_units = max_character_ceiling - cumulative_character_budget

    shrunken_content_piece = _truncate_item_content(mutable_row[_CONTENT_KEY], slack_units)
    mutable_row[_CONTENT_KEY] = shrunken_content_piece

    if not shrunken_content_piece:
        return

    context_bucket_rows.append(mutable_row)


def gather_context_chunks(
    retrieved_document_bundle: List[Document],
    max_context_characters: int,
) -> List[Dict[str, Any]]:
    """Flatten retrieved chunks into capped JSON-ready rows preserving source and optional image ids."""

    gathered_rows: List[Dict[str, Any]] = []
    running_character_tally = 0

    for single_document_piece in retrieved_document_bundle:
        context_row_piece = _build_context_item(single_document_piece)

        flattened_text_payload = context_row_piece[_CONTENT_KEY]

        fits_whole_piece = _should_keep_full_item(
            running_character_tally,
            flattened_text_payload,
            max_context_characters,
        )

        if fits_whole_piece:
            running_character_tally += len(flattened_text_payload)

            gathered_rows.append(context_row_piece)

            continue

        cloned_row = dict(context_row_piece)

        _attach_truncated_context_row(
            cloned_row,
            gathered_rows,
            running_character_tally,
            max_context_characters,
        )

        break

    return gathered_rows


def format_context_for_prompt(gathered_rows: List[Dict[str, Any]]) -> str:
    """Serialize grounded rows as indented JSON suitable for substitution into RAG prompts."""

    serialized_context_piece = json.dumps(gathered_rows, ensure_ascii=False, indent=2)

    return serialized_context_piece


def substitute_rag_system_instructions(
    context_json_plaintext: str,
    grounding_question_piece: str,
) -> str:
    """Embed serialized context and the user reformulation inside the RAG system template."""

    swapped_context_piece = RAG_SYSTEM_PROMPT.replace(CONTEXT_PLACEHOLDER, context_json_plaintext)

    swapped_full_prompt = swapped_context_piece.replace(
        QUESTION_PLACEHOLDER,
        grounding_question_piece,
    )

    return swapped_full_prompt


def sanitize_model_json_answer(raw_generation_text: str) -> str:
    """Strip markdown fences around JSON and clamp to outermost braces when the model decorates output."""

    stripped_leading_fence = re.sub(
        _MARKDOWN_CODE_BLOCK_PATTERN,
        "",
        raw_generation_text,
        flags=re.MULTILINE,
    )
    stripped_trailing_fence = re.sub(
        _MARKDOWN_CODE_BLOCK_END_PATTERN,
        "",
        stripped_leading_fence,
        flags=re.MULTILINE,
    )
    collapsing_whitespace = stripped_trailing_fence.strip()
    first_opening_brace = collapsing_whitespace.find(_OPEN_BRACE)
    trailing_closing_brace = collapsing_whitespace.rfind(_CLOSE_BRACE)

    failed_bracket_scan = first_opening_brace == -1 or trailing_closing_brace == -1

    if failed_bracket_scan or trailing_closing_brace <= first_opening_brace:
        return collapsing_whitespace

    extracted_json_slice = collapsing_whitespace[
        first_opening_brace : trailing_closing_brace + 1
    ].strip()

    return extracted_json_slice


def build_shared_retriever() -> BaseRetriever:
    resolved_database_path = get_absolute_path(settings.PIPELINE.RAG.DB_URI)

    embeddings_model, *_ = load_embeddings_model_and_tokenizer(
        embeddings_model_path=settings.PIPELINE.RAG.EMBEDDINGS_MODEL_PATH,
    )

    vector_store = initialize_milvus_vector_store(
        embeddings_model=embeddings_model,
        db_uri=str(resolved_database_path),
        index_type=settings.PIPELINE.RAG.INDEX_TYPE,
        auto_id=settings.PIPELINE.RAG.AUTO_ID,
        enable_dynamic_field=settings.PIPELINE.RAG.ENABLE_DYNAMIC_FIELD,
    )

    return vector_store.as_retriever(
        search_type=_DEFAULT_SEARCH_TYPE,
        search_kwargs={"k": _DEFAULT_K},
    )
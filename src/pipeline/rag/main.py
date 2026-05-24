import sys
from pathlib import Path
from typing import Dict, Iterable, List, Tuple, Union

from docling_core.types.doc.document import DoclingDocument
from langchain_core.documents import Document
from langchain_core.vectorstores import VectorStore
from langchain_huggingface import HuggingFaceEmbeddings

from src.config.config import settings
from src.services.docling.helpers import create_chunks_from_conversions, load_document_from_json
from src.services.models.loaders import initialize_milvus_vector_store, load_embeddings_model_and_tokenizer
from src.utils.common import get_absolute_path
from src.utils.logger import logger

_CONFIG_HINT = "See README.md and src/config/config.example.yml."
_RAG_ARTIFACT_MISSING_MESSAGE = "PIPELINE.CONVERSION.ARTIFACTS must point to the folder containing conversion JSON."
_SOURCES_MISSING_MESSAGE = "PIPELINE.RAG.SOURCES must list at least one converted JSON artifact path."
_EMBEDDINGS_MISSING_MESSAGE = "PIPELINE.RAG.EMBEDDINGS_MODEL_PATH must name a Hugging Face embedding model id."
_DATABASE_URI_MISSING_MESSAGE = "PIPELINE.RAG.DB_URI must point to the Milvus lite database file path."

_PathLike = Union[str, Path]


def _exit_with_configuration_hint(user_message: str) -> None:
    formatted_message = f"{user_message} {_CONFIG_HINT}"

    logger.error(formatted_message)

    sys.exit(1)


def _ensure_rag_pipeline_settings_or_exit() -> Tuple[str, List[_PathLike], str, str]:

    conversion_artifacts = settings.PIPELINE.CONVERSION.ARTIFACTS
    rag_sources = settings.PIPELINE.RAG.SOURCES
    embeddings_model_identifier = settings.PIPELINE.RAG.EMBEDDINGS_MODEL_PATH
    database_relative_uri = settings.PIPELINE.RAG.DB_URI

    if not str(conversion_artifacts or "").strip():
        _exit_with_configuration_hint(_RAG_ARTIFACT_MISSING_MESSAGE)

    if not rag_sources:
        _exit_with_configuration_hint(_SOURCES_MISSING_MESSAGE)

    if not str(embeddings_model_identifier or "").strip():
        _exit_with_configuration_hint(_EMBEDDINGS_MISSING_MESSAGE)

    if not str(database_relative_uri or "").strip():
        _exit_with_configuration_hint(_DATABASE_URI_MISSING_MESSAGE)

    return conversion_artifacts, rag_sources, embeddings_model_identifier, database_relative_uri


def _load_json_conversion_map(
    artifacts_directory: Path,
    absolute_sources: List[Path],
) -> Dict[str, DoclingDocument]:
    loaded_map: Dict[str, DoclingDocument] = {}

    for source_path in absolute_sources:
        json_path = artifacts_directory / source_path
        converted_document = load_document_from_json(json_path)

        loaded_map[str(json_path)] = converted_document
        logger.info(f"Loaded document from {json_path}")

    return loaded_map


def _resolve_conversion_documents(
    conversion_artifacts_root: _PathLike,
    rag_source_paths: Iterable[_PathLike],
) -> Dict[str, DoclingDocument]:

    artifact_root = get_absolute_path(Path(conversion_artifacts_root))
    resolved_inputs = [get_absolute_path(Path(entry)) for entry in rag_source_paths]

    conversion_map = _load_json_conversion_map(artifact_root, resolved_inputs)

    return conversion_map


def _build_embeddings_model_and_chunk_documents(
    conversion_map: Dict[str, DoclingDocument],
    embeddings_model_identifier: str,
) -> Tuple[HuggingFaceEmbeddings, List[Document]]:

    embeddings_model, embeddings_tokenizer = load_embeddings_model_and_tokenizer(
        embeddings_model_path=embeddings_model_identifier,
    )

    chunk_documents = create_chunks_from_conversions(
        conversions=conversion_map,
        embeddings_tokenizer=embeddings_tokenizer,
    )

    return embeddings_model, chunk_documents


def _reset_milvus_lite_if_requested(database_absolute: Path) -> None:
    if not bool(getattr(settings.PIPELINE.RAG, "RESET_INDEX", False)):
        return

    if not database_absolute.exists():
        logger.info("RESET_INDEX enabled; Milvus DB does not exist yet (%s).", database_absolute)
        return

    database_absolute.unlink()
    logger.info("RESET_INDEX enabled; removed Milvus DB at %s", database_absolute)


def _initialize_rag_milvus_vector_store(
    embeddings_model: HuggingFaceEmbeddings,
    database_relative_uri: str,
) -> VectorStore:

    database_absolute = get_absolute_path(Path(database_relative_uri))
    _reset_milvus_lite_if_requested(database_absolute)

    vector_store = initialize_milvus_vector_store(
        embeddings_model=embeddings_model,
        db_uri=str(database_absolute),
        index_type=settings.PIPELINE.RAG.INDEX_TYPE,
        auto_id=settings.PIPELINE.RAG.AUTO_ID,
        enable_dynamic_field=settings.PIPELINE.RAG.ENABLE_DYNAMIC_FIELD,
    )

    return vector_store


def _add_documents_to_vector_store(
    milvus_store: VectorStore,
    chunk_documents: List[Document],
) -> List[str]:
    logger.info("Adding documents to vector database...")

    saved_ids = milvus_store.add_documents(chunk_documents)

    logger.info(f"Successfully added {len(saved_ids)} documents to the vector database")

    return saved_ids


def main() -> None:
    """
    Run the RAG stage: hydrate JSON conversions, chunk, embed, and persist embeddings.

    Returns:
        None: On success, chunk embeddings are written to the configured Milvus store.

    Raises:
        SystemExit: When mandatory ingestion settings remain blank.
    """

    (
        conversion_artifacts_root,
        rag_source_paths,
        embeddings_model_identifier,
        database_relative_uri,
    ) = _ensure_rag_pipeline_settings_or_exit()

    conversion_map = _resolve_conversion_documents(
        conversion_artifacts_root=conversion_artifacts_root,
        rag_source_paths=rag_source_paths,
    )

    embeddings_model, chunk_documents = _build_embeddings_model_and_chunk_documents(
        conversion_map=conversion_map,
        embeddings_model_identifier=embeddings_model_identifier,
    )

    vector_store = _initialize_rag_milvus_vector_store(
        embeddings_model=embeddings_model,
        database_relative_uri=database_relative_uri,
    )

    _add_documents_to_vector_store(
        milvus_store=vector_store,
        chunk_documents=chunk_documents,
    )


if __name__ == "__main__":
    main()

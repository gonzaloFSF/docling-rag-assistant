from pathlib import Path
from typing import Dict, List
from src.utils.logger import logger
from docling.datamodel.base_models import InputFormat
from docling_core.types.doc.document import DoclingDocument
from docling.document_converter import DocumentConverter, PdfFormatOption
from src.utils.enums import DoclingDocumentComponents, DoclingModelOptions, HttpHeaders, ChunkItemType, ChunkMetadataKeys
from docling.datamodel.pipeline_options import PdfPipelineOptions, PictureDescriptionApiOptions

from transformers import AutoTokenizer
from langchain_core.documents import Document
from docling_core.transforms.chunker.hybrid_chunker import HybridChunker
from src.services.docling.custom_serializers import MDTableSerializerProvider
from docling_core.transforms.serializer.markdown import MarkdownTableSerializer
from src.services.docling.custom_serializers import AnyAnnotationPictureSerializer

# Reference patterns for identifying document item types
__PICTURES_REF_PREFIX = "#/pictures"
__TABLES_REF_PREFIX = "#/tables"
__PICTURE_REF_PATTERN = "#/pictures/"
__FILE_FORMAT_HASH = "{SOURCE_PATH}/{HASH}.json"
__FILE_FORMAT_NAME = "{SOURCE_PATH}/{NAME}.json"

def create_pdf_format_options(model_api_url: str, model_name: str, api_key: str, max_tokens: int, prompt: str, temperature: float, picture_area_threshold: float, concurrency: int) -> dict:

    pdf_pipeline_options = PdfPipelineOptions(
        generate_picture_images=True,
        generate_page_images=True,
        do_picture_description=True,
        enable_remote_services=True,
        picture_description_options=PictureDescriptionApiOptions(
            url=model_api_url,
            params={
                DoclingModelOptions.MODEL.value: model_name,
                DoclingModelOptions.MAX_TOKENS.value: max_tokens,
                DoclingModelOptions.TEMPERATURE.value: temperature
            },
            prompt=prompt,
            timeout=60,
            concurrency=concurrency,
            picture_area_threshold=float(picture_area_threshold),
            headers={HttpHeaders.AUTHORIZATION.value: f"{HttpHeaders.BEARER.value} {api_key}"}
        ),
        images_scale=1.0,
    )

    return {
        InputFormat.PDF: PdfFormatOption(pipeline_options=pdf_pipeline_options),
    }

def create_converter(format_options: dict = None):

    if format_options:
        return DocumentConverter(format_options=format_options)
    return DocumentConverter()

def convert_document(converter, source) -> DoclingDocument:

    result = converter.convert(source=source)
    return result.document

def save_document(docling_document: DoclingDocument, doc_store_root: Path, doc_store: dict, source: Path = None) -> Path:
    """
    Save a DoclingDocument to a JSON file.
    
    Args:
        docling_document: The DoclingDocument to save
        doc_store_root: Root directory where documents are stored
        doc_store: Dictionary to store document mappings
        source: Optional source file path to derive filename from
        
    Returns:
        Path to the saved JSON file
    """
    # Use source filename if provided, otherwise fall back to hash
    if source:
        # Get the filename without extension and add .json
        file_name = source.stem
        file_path = __FILE_FORMAT_NAME.format(SOURCE_PATH=doc_store_root, NAME=file_name)
    else:
        # Fallback to hash if no source provided
        file_path = __FILE_FORMAT_HASH.format(SOURCE_PATH=doc_store_root, HASH=docling_document.origin.binary_hash)
    
    docling_document.save_as_json(file_path)
    # Still use hash as key in doc_store for consistency
    doc_store[docling_document.origin.binary_hash] = file_path

    return file_path

def get_document_stats(docling_document: DoclingDocument) -> dict:

    return {
        DoclingDocumentComponents.DOCUMENT_ID.value: docling_document.origin.binary_hash,
        DoclingDocumentComponents.PAGES.value: len(docling_document.pages),
        DoclingDocumentComponents.TABLES.value: len(docling_document.tables),
        DoclingDocumentComponents.IMAGES.value: len(docling_document.pictures)
    }

def load_document_from_json(json_path: Path) -> DoclingDocument:
    """
    Load a DoclingDocument from a JSON file.
    
    Args:
        json_path: Path to the JSON file
        
    Returns:
        DoclingDocument instance loaded from JSON
    """
    return DoclingDocument.load_from_json(str(json_path))

def _detect_item_type(refs: str) -> str:
    """
    Detect the item type based on reference patterns.
    
    Args:
        refs: Space-separated reference string
        
    Returns:
        Item type: "picture", "table", or "text"
    """
    if __PICTURES_REF_PREFIX in refs:
        return ChunkItemType.PICTURE.value
    elif __TABLES_REF_PREFIX in refs:
        return ChunkItemType.TABLE.value
    else:
        return ChunkItemType.TEXT.value


def _extract_picture_ref(items) -> str:
    """
    Extract picture reference from document items.
    
    Args:
        items: List of document items
        
    Returns:
        Picture reference string, or empty string if not found
    """
    for item in items:
        cref = item.get_ref().cref
        if __PICTURE_REF_PATTERN in cref:
            return cref
    return ""


def _create_document_from_chunk(
    chunk,
    chunker: HybridChunker,
    doc_id: int,
    source: Path,
    docling_document: DoclingDocument,
) -> Document:
    """
    Create a Document from a chunk with enhanced metadata for visual grounding.
    
    Args:
        chunk: The chunk object from the chunker
        chunker: The HybridChunker instance
        doc_id: Document ID for this chunk
        source: Source file path
        docling_document: The original DoclingDocument
        
    Returns:
        Document instance with metadata
    """
    items = chunk.meta.doc_items
    refs = " ".join(map(lambda item: item.get_ref().cref, items))
    item_type = _detect_item_type(refs)
    picture_ref = _extract_picture_ref(items) if item_type == ChunkItemType.PICTURE.value else ""
    text = chunker.contextualize(chunk=chunk)
    
    return Document(
        page_content=text,
        metadata={
            ChunkMetadataKeys.DOC_ID.value: doc_id,
            ChunkMetadataKeys.SOURCE.value: str(source),
            ChunkMetadataKeys.REF.value: refs,
            ChunkMetadataKeys.DL_META.value: chunk.meta.model_dump(),
            ChunkMetadataKeys.ITEM_TYPE.value: item_type,
            ChunkMetadataKeys.PICTURE_REF.value: picture_ref,
            ChunkMetadataKeys.ORIGIN_HASH.value: docling_document.origin.binary_hash,
        },
    )


def _process_document_chunks(
    source: Path,
    docling_document: DoclingDocument,
    chunker: HybridChunker,
    doc_id_start: int,
) -> tuple[List[Document], int, Dict[str, int]]:
    """
    Process a single document and create chunks.
    
    Args:
        source: Source file path
        docling_document: The DoclingDocument to chunk
        chunker: The HybridChunker instance
        doc_id_start: Starting document ID for chunks
        
    Returns:
        Tuple containing:
            - List of Document chunks
            - Next available doc_id
            - Dictionary with chunk counts by type
    """
    chunks: List[Document] = []
    doc_id = doc_id_start
    counts = {
        ChunkItemType.TEXT.value: 0,
        ChunkItemType.TABLE.value: 0,
        ChunkItemType.PICTURE.value: 0,
    }
    
    for chunk in chunker.chunk(docling_document):
        document = _create_document_from_chunk(
            chunk=chunk,
            chunker=chunker,
            doc_id=doc_id,
            source=source,
            docling_document=docling_document,
        )
        chunks.append(document)
        
        item_type = document.metadata[ChunkMetadataKeys.ITEM_TYPE.value]
        counts[item_type] += 1
        doc_id += 1
    
    return chunks, doc_id, counts


def create_chunks_from_conversions(
    conversions: Dict[Path, DoclingDocument],
    embeddings_tokenizer: AutoTokenizer,
    serializer_provider: MDTableSerializerProvider | None = None,
) -> List[Document]:
    """
    Process all converted documents and create chunks with visual grounding metadata.
    
    Args:
        conversions: Dictionary mapping source paths to DoclingDocument instances
        embeddings_tokenizer: Tokenizer for embeddings
        serializer_provider: Optional serializer provider (defaults to MDTableSerializerProvider)
        
    Returns:
        List of Document chunks with enhanced metadata
    """
    if serializer_provider is None:
        serializer_provider = MDTableSerializerProvider(
            table_serializer=MarkdownTableSerializer(),
            picture_serializer=AnyAnnotationPictureSerializer(),
        )
    
    chunker = HybridChunker(
        tokenizer=embeddings_tokenizer,
        serializer_provider=serializer_provider,
    )
    
    all_chunks: List[Document] = []
    doc_id = 0
    total_counts = {
        ChunkItemType.TEXT.value: 0,
        ChunkItemType.TABLE.value: 0,
        ChunkItemType.PICTURE.value: 0,
    }
    
    logger.info("Processing text chunks with visual grounding metadata...")
    
    for source, docling_document in conversions.items():
        chunks, doc_id, counts = _process_document_chunks(
            source=source,
            docling_document=docling_document,
            chunker=chunker,
            doc_id_start=doc_id,
        )
        
        all_chunks.extend(chunks)
        
        # Accumulate counts
        for item_type, count in counts.items():
            total_counts[item_type] += count
    
    _log_chunk_statistics(len(all_chunks), total_counts)
    
    return all_chunks


def _log_chunk_statistics(total_chunks: int, counts: Dict[str, int]) -> None:
    """
    Log chunk creation statistics.
    
    Args:
        total_chunks: Total number of chunks created
        counts: Dictionary with counts by item type
    """
    logger.info(f"Created {total_chunks} chunks with visual grounding metadata")
    logger.info(f"  {counts[ChunkItemType.TEXT.value]} text-only chunks")
    logger.info(f"  {counts[ChunkItemType.TABLE.value]} table chunks")
    logger.info(f"  {counts[ChunkItemType.PICTURE.value]} picture chunks")



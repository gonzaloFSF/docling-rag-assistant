from pathlib import Path
from typing import Dict, List, Optional
from langchain_core.documents import Document
from docling_core.types.doc.document import DoclingDocument
from src.utils.enums import ChunkMetadataKeys, ChunkItemType
from src.services.docling.helpers import load_document_from_json

__PICTURE_REF_SEPARATOR = "/"

def extract_picture_index(picture_ref: str) -> int:
    """
    Extract picture index from picture reference.
    
    Args:
        picture_ref: Picture reference like "#/pictures/0"
        
    Returns:
        Picture index
    """
    return int(picture_ref.split(__PICTURE_REF_SEPARATOR)[-1])


def get_image_base64(docling_document: DoclingDocument, picture_index: int) -> str:
    """
    Get base64 encoded image from DoclingDocument.
    
    Args:
        docling_document: DoclingDocument instance
        picture_index: Index of the picture
        
    Returns:
        Base64 encoded image string
    """
    picture = docling_document.pictures[picture_index]
    return str(picture.image.uri)

def build_image_key_from_ref(picture_ref: str) -> str:
    picture_index = extract_picture_index(picture_ref)
    return f"image_{picture_index}"

def _is_picture_document(doc: Document) -> bool:
    """
    Check if document is a picture type.
    
    Args:
        doc: Document object
        
    Returns:
        True if document is a picture, False otherwise
    """

    return doc.metadata.get(ChunkMetadataKeys.ITEM_TYPE.value) == ChunkItemType.PICTURE.value


def _get_docling_document_path(doc: Document) -> Path:
    """
    Get path to DoclingDocument JSON file from document source.
    
    Args:
        doc: Document object
        
    Returns:
        Path to JSON file
    """

    source = doc.metadata.get(ChunkMetadataKeys.SOURCE.value)

    return Path(source)


def _get_or_load_docling_document(
    doc: Document, 
    documents_cache: Optional[Dict[str, DoclingDocument]]
) -> DoclingDocument:
    """
    Get DoclingDocument from cache or load it if not cached.
    
    Args:
        doc: Document object
        documents_cache: Optional dictionary mapping JSON paths to cached DoclingDocument instances
        
    Returns:
        DoclingDocument instance
    """

    json_path = _get_docling_document_path(doc)
    json_path_str = str(json_path)
    
    if json_path_str not in documents_cache:

        documents_cache[json_path_str] = load_document_from_json(json_path)

    return documents_cache[json_path_str]


def _extract_image_from_document(
    doc: Document, 
    documents_cache: Optional[Dict[str, DoclingDocument]],
    picture_ref: str
) -> Optional[str]:
    """
    Extract base64 image from a single document.
    
    Args:
        doc: Document object containing picture
        documents_cache: Optional dictionary mapping JSON paths to cached DoclingDocument instances
        
    Returns:
        Base64 encoded image string
    """

    docling_document = _get_or_load_docling_document(doc, documents_cache)
    picture_index = extract_picture_index(picture_ref)
    
    return get_image_base64(docling_document, picture_index)


def _should_process_document(doc: Document) -> bool:
    """
    Check if document should be processed for image extraction.
    
    Args:
        doc: Document object
        
    Returns:
        True if document should be processed, False otherwise
    """

    if not _is_picture_document(doc):
        return False
    
    picture_ref = doc.metadata.get(ChunkMetadataKeys.PICTURE_REF.value)

    return picture_ref is not None


def _process_picture_document(
    doc: Document, 
    images: Dict[str, str], 
    documents_cache: Dict[str, DoclingDocument]
) -> None:
    """
    Process a single picture document and add to images dict if not already present.
    
    Args:
        doc: Document object containing picture
        images: Dictionary to store extracted images
        documents_cache: Dictionary mapping JSON paths to cached DoclingDocument instances
    """

    picture_ref = doc.metadata.get(ChunkMetadataKeys.PICTURE_REF.value)
    image_key = build_image_key_from_ref(picture_ref)
    
    if image_key in images:
        return
    
    image_base64 = _extract_image_from_document(doc, documents_cache, picture_ref)
    images[image_key] = image_base64


def extract_images_from_documents(
    documents: List[Document], 
    documents_cache: Dict[str, DoclingDocument] = None
) -> Dict[str, str]:
    """
    Extract images from documents and return as base64 dictionary.
    Uses picture_ref to create consistent keys for the same image.
    
    Args:
        documents: List of retrieved Document objects
        documents_cache: Optional dictionary mapping JSON paths to cached DoclingDocument instances.
                        If provided, documents will be loaded once and reused for subsequent calls.
                        If None, a new cache dictionary will be created and used internally.
        
    Returns:
        Dictionary mapping image placeholders to base64 strings
    """

    if documents_cache is None:
        documents_cache = {}
    
    images = {}
    
    for doc in documents:

        if not _should_process_document(doc):
            continue
        
        _process_picture_document(doc, images, documents_cache)
    
    return images


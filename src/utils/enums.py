from enum import Enum

class DoclingDocumentComponents(Enum):
    DOCUMENT_ID = "document_id"
    PAGES = "pages"
    TABLES = "tables"
    IMAGES = "images"

class DoclingModelOptions(Enum):
    MAX_TOKENS = "max_tokens"
    TEMPERATURE = "temperature"
    PROMPT = "prompt"
    MODEL = "model"

class HttpHeaders(Enum):
    AUTHORIZATION = "Authorization"
    BEARER = "Bearer"

class PictureAnnotationLabel(Enum):
    """Labels for different types of picture annotations."""
    PICTURE_DESCRIPTION = "Picture description"
    PICTURE_TYPE = "Picture type"
    SMILES = "SMILES"
    ANNOTATION = "Annotation"

class ChunkItemType(Enum):
    """Item types for document chunks."""
    TEXT = "text"
    TABLE = "table"
    PICTURE = "picture"


class ChunkMetadataKeys(Enum):
    """Keys for chunk metadata."""
    DOC_ID = "doc_id"
    SOURCE = "source"
    REF = "ref"
    DL_META = "dl_meta"
    ITEM_TYPE = "item_type"
    PICTURE_REF = "picture_ref"
    ORIGIN_HASH = "origin_hash"

class MetadataKeys(Enum):
    """Keys for metadata extraction."""
    SOURCE = "source"
    DL_META = "dl_meta"

class DocItemKeys(Enum):
    """Keys for document items."""
    DOC_ITEMS = "doc_items"
    PROVIDER = "prov"
    PAGE_NO = "page_no"
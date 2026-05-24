from typing import Tuple

from langchain_core.vectorstores import VectorStore
from langchain_huggingface import HuggingFaceEmbeddings
from langchain_milvus import Milvus
from openai import OpenAI
from pymilvus import connections
from transformers import AutoTokenizer

from src.utils.logger import logger

# Stable alias so pymilvus ORM (Collection + MilvusClient) share one registered connection.
# Avoids ConnectionNotExistException when lazy Collection binds on first insert.
_DOC_LING_RAG_VECTOR_ALIAS = "docling_rag"

def load_model_configuration(
    api_key: str,
    base_url: str
) -> OpenAI:
    """
    Build an OpenAI-compatible client for chat/completions APIs (e.g. LM Studio).

    Args:
        api_key: API key accepted by the server (often ``"dummy"`` or ``"none"``
            for local OpenAI-compatible endpoints).
        base_url: Base URL for the API, including path if required (typically
            ``.../v1`` for OpenAI-compatible servers).

    Returns:
        An ``OpenAI`` client configured with the given credentials and endpoint.

    """

    model = OpenAI(
        api_key=api_key,
        base_url=base_url
    )
    
    return model

def load_embeddings_model_and_tokenizer(
    embeddings_model_path: str,
) -> Tuple[HuggingFaceEmbeddings, AutoTokenizer]:
    """
    Load a HuggingFace embeddings model and its corresponding tokenizer.
    
    Args:
        embeddings_model_path: Path to the embeddings model (HuggingFace model identifier)
        
    Returns:
        A ``(embeddings_model, tokenizer)`` pair: LangChain ``HuggingFaceEmbeddings``
        and the Hugging Face ``AutoTokenizer`` for the same model id.

    """
    # Initialize HuggingFace embeddings model
    embeddings_model = HuggingFaceEmbeddings(
        model_name=embeddings_model_path,
    )
    
    # Initialize tokenizer
    embeddings_tokenizer = AutoTokenizer.from_pretrained(embeddings_model_path)
    
    logger.info(f"Embeddings model loaded: {embeddings_model_path}")
    
    return embeddings_model, embeddings_tokenizer


def initialize_milvus_vector_store(
    embeddings_model: HuggingFaceEmbeddings,
    db_uri: str,
    index_type: str,
    auto_id: bool = True,
    enable_dynamic_field: bool = True,
) -> VectorStore:
    """
    Initialize a Milvus vector store with the specified configuration.
    
    Args:
        embeddings_model: Embeddings callable used to vectorize stored text.
        db_uri: Milvus connection URI (e.g. ``http://localhost:19530`` or a Milvus Lite path).
        index_type: Milvus index type passed to LangChain Milvus ``index_params``,
            for example ``"AUTOINDEX"`` or ``"IVF_FLAT"``.
        auto_id: If True, Milvus assigns entity IDs automatically.
        enable_dynamic_field: If True, extra metadata fields beyond the schema are allowed.

    Returns:
        A LangChain ``VectorStore`` backed by Milvus.

    """
    uri = str(db_uri)
    connection_args = {"uri": uri, "alias": _DOC_LING_RAG_VECTOR_ALIAS}

    if not connections.has_connection(_DOC_LING_RAG_VECTOR_ALIAS):
        # Match pymilvus milvus_client.create_connection(...) defaults so LangChain
        # reuse does not see a mismatched pooled connection config.
        connections.connect(
            _DOC_LING_RAG_VECTOR_ALIAS,
            user="",
            password="",
            db_name="",
            token="",
            uri=uri,
        )

    vector_db = Milvus(
        embedding_function=embeddings_model,
        connection_args=connection_args,
        auto_id=auto_id,
        enable_dynamic_field=enable_dynamic_field,
        index_params={"index_type": index_type},
    )
    
    logger.info(f"Milvus vector store initialized with URI: {db_uri}")
    logger.info(f"Index type: {index_type}, Auto ID: {auto_id}, Dynamic fields: {enable_dynamic_field}")
    
    return vector_db


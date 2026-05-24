"""OpenAI-compatible tool definitions for chat routing."""

RAG_TOOL_NAME = "answer_with_rag"

RAG_TOOL = {
    "type": "function",
    "function": {
        "name": RAG_TOOL_NAME,
        "description": (
            "Use this to answer questions based on uploaded documentation "
            "and manuals. It will search the knowledge base (RAG) and "
            "return a JSON answer with citations and image IDs."
        ),
        "parameters": {
            "type": "object",
            "properties": {
                "question": {
                    "type": "string",
                    "description": "The user question to answer using the documents."
                }
            },
            "required": ["question"],
        },
    },
}

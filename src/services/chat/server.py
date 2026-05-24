"""FastAPI application factory exposing the realtime chat WebSocket."""

from contextlib import asynccontextmanager

from fastapi import FastAPI, WebSocket
from fastapi.middleware.cors import CORSMiddleware
from openai import OpenAI

from src.services.chat.service import Chat
from src.services.chat.websocket_handler import WebSocketHandler

_QUESTION_KEY = "question"
_INITIALIZATION_MESSAGE = "Initialization service"


def create_chat_app(
    language_model_client: OpenAI,
    model_name: str,
    temperature: float,
) -> FastAPI:
    """Build FastAPI application with `/ws` chat endpoint.

    Args:
        language_model_client: OpenAI-compatible client used for orchestration completions.
        model_name: Model identifier served by that endpoint for chat requests.
        temperature: Sampling temperature applied to routed completion calls.

    Returns:
        FastAPI: Mounted websocket chat loop backed by ``Chat``.
    """

    application = FastAPI()

    application.add_middleware(
        CORSMiddleware,
        allow_origins=["*"],
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    @application.websocket("/ws")
    async def websocket_endpoint(websocket: WebSocket) -> None:

        await websocket.accept()
        websocket_handler = WebSocketHandler(websocket)
        await websocket_handler.send_initialization(_INITIALIZATION_MESSAGE)

        chat = Chat(
            client=language_model_client,
            model_name=model_name,
            temperature=temperature,
            ws_handler=websocket_handler,
        )

        while True:
            payload = await websocket.receive_json()
            question_text = payload[_QUESTION_KEY]

            await chat.generate_response(question_text)

    return application

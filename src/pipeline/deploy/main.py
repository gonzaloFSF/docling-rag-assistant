import sys
from typing import cast

import uvicorn
from fastapi import FastAPI

from src.config.config import settings
from src.services.chat.server import create_chat_app
from src.services.models.loaders import load_model_configuration
from src.utils.logger import logger

_OPENAI_ENV_KEY = "OPENAI_API_KEY"
_CONFIG_HINT = "See README.md and src/config/config.example.yml."
_LLM_BASE_URL_MISSING_MESSAGE = "PIPELINE.CHAT.LLM_BASE_URL must point to an OpenAI-compatible API base URL."
_LLM_MODEL_NAME_MISSING_MESSAGE = "PIPELINE.CHAT.LLM_MODEL_NAME must name the hosted model identifier exposed by that endpoint."
_CHAT_API_BIND_HOST = "0.0.0.0"
_CHAT_API_BIND_PORT = 8000


def _exit_with_configuration_hint(user_message: str) -> None:

    formatted_message = f"{user_message} {_CONFIG_HINT}"

    logger.error(formatted_message)

    sys.exit(1)


def _require_trimmed_llm_base_url(llm_base_url: object) -> str:

    trimmed = str(llm_base_url or "").strip()

    if not trimmed:
        _exit_with_configuration_hint(_LLM_BASE_URL_MISSING_MESSAGE)

    return trimmed


def _require_trimmed_llm_model_name(llm_model_name: object) -> str:

    trimmed = str(llm_model_name or "").strip()

    if not trimmed:
        _exit_with_configuration_hint(_LLM_MODEL_NAME_MISSING_MESSAGE)

    return trimmed


def _load_and_validate_chat_deploy_inputs() -> tuple[str, str, float, str | None]:

    llm_base_url = settings.PIPELINE.CHAT.LLM_BASE_URL
    llm_model_name = settings.PIPELINE.CHAT.LLM_MODEL_NAME
    llm_temperature = settings.PIPELINE.CHAT.LLM_TEMPERATURE

    resolved_openai_api_key = cast(str | None, settings.get(_OPENAI_ENV_KEY))

    validated_llm_base_url = _require_trimmed_llm_base_url(llm_base_url)
    validated_llm_model_name = _require_trimmed_llm_model_name(llm_model_name)

    return (
        validated_llm_base_url,
        validated_llm_model_name,
        llm_temperature,
        resolved_openai_api_key,
    )


def _build_chat_application(
    llm_base_url: str,
    llm_model_name: str,
    llm_temperature: float,
    openai_api_key: str | None,
) -> FastAPI:

    logger.info("Loading LLM configuration...")

    llm_http_client = load_model_configuration(
        api_key=openai_api_key,
        base_url=llm_base_url
    )

    logger.info("Creating chat application...")

    application = create_chat_app(
        language_model_client=llm_http_client,
        model_name=llm_model_name,
        temperature=llm_temperature,
    )

    return application


def _run_chat_api_server(application: FastAPI) -> None:

    logger.info("Starting chat API server...")

    uvicorn.run(application, host=_CHAT_API_BIND_HOST, port=_CHAT_API_BIND_PORT)


def main() -> None:
    """Deploy FastAPI websocket chat backed by configurable LLM.

    Reads pipeline chat settings from the configured YAML and environment, validates
    mandatory LLM endpoint fields, loads the HTTP client for the hosted model, builds
    the FastAPI application, and serves it until the process stops.

    Raises:
        SystemExit: When mandatory chat endpoint settings remain blank.
    """

    (
        validated_llm_base_url,
        validated_llm_model_name,
        llm_temperature,
        resolved_openai_api_key,
    ) = _load_and_validate_chat_deploy_inputs()

    application = _build_chat_application(
        llm_base_url=validated_llm_base_url,
        llm_model_name=validated_llm_model_name,
        llm_temperature=llm_temperature,
        openai_api_key=resolved_openai_api_key,
    )

    _run_chat_api_server(application)


if __name__ == "__main__":
    main()

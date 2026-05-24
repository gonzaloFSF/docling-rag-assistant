import sys
from pathlib import Path

from src.config.config import settings
from src.services.docling.helpers import (
    convert_document,
    create_converter,
    create_pdf_format_options,
    get_document_stats,
    save_document,
)
from src.utils.common import get_absolute_path
from src.utils.enums import DoclingDocumentComponents
from src.utils.logger import logger

_OPENAI_ENV_KEY = "OPENAI_API_KEY"
_CONFIG_HINT = "See README.md and src/config/config.example.yml."
_SOURCES_MISSING_MESSAGE = "PIPELINE.CONVERSION.SOURCES must list at least one PDF path."
_ARTIFACTS_MISSING_MESSAGE = "PIPELINE.CONVERSION.ARTIFACTS must point to a conversion JSON output folder."


def _exit_with_configuration_hint(user_message: str) -> None:

    formatted = f"{user_message} {_CONFIG_HINT}"

    logger.error(formatted)

    sys.exit(1)


def _log_conversion_statistics(stats: dict) -> None:

    logger.info(f"  - Document ID: {stats[DoclingDocumentComponents.DOCUMENT_ID.value]}")
    logger.info(f"  - Pages: {stats[DoclingDocumentComponents.PAGES.value]}")
    logger.info(f"  - Tables: {stats[DoclingDocumentComponents.TABLES.value]}")
    logger.info(f"  - Images: {stats[DoclingDocumentComponents.IMAGES.value]}")


def _run_conversions_batch(
    source_paths: list[Path],
    doc_store_root: Path,
    format_options: dict | None,
) -> None:

    conversions = {}

    converter = create_converter(format_options)

    for source_path in source_paths:
        logger.info(f"\n Processing: {source_path}")

        docling_document = convert_document(converter, source_path)

        save_document(docling_document, doc_store_root, conversions, source_path)

        statistics = get_document_stats(docling_document)

        _log_conversion_statistics(statistics)


def _build_optional_picture_description_options(api_key: str | None) -> dict | None:

    conversion_settings = settings.PIPELINE.CONVERSION
    api_url_raw = conversion_settings.MODEL_API_URL
    model_name_raw = conversion_settings.MODEL_NAME
    trimmed_url = str(api_url_raw or "").strip()
    trimmed_model_name = str(model_name_raw or "").strip()
    prompt_text = conversion_settings.PROMPT or ""

    if not trimmed_url or not trimmed_model_name:
        return None

    return create_pdf_format_options(
        trimmed_url,
        trimmed_model_name,
        api_key,
        conversion_settings.MAX_TOKENS,
        prompt_text,
        conversion_settings.TEMPERATURE,
        conversion_settings.PICTURE_AREA_THRESHOLD,
        conversion_settings.CONCURRENCY
    )


def main():
    """
    Coordinate ingestion of configured PDF paths into Docling-managed JSON artifacts.

    Raises:
        SystemExit: When ARTIFACTS is blank or SOURCE entries are absent.
    """

    artifacts_raw = settings.PIPELINE.CONVERSION.ARTIFACTS
    source_entries = settings.PIPELINE.CONVERSION.SOURCES

    if not str(artifacts_raw or "").strip():
        _exit_with_configuration_hint(_ARTIFACTS_MISSING_MESSAGE)

    if not source_entries:
        _exit_with_configuration_hint(_SOURCES_MISSING_MESSAGE)

    resolved_sources = [get_absolute_path(Path(entry)) for entry in source_entries]
    artifact_root = get_absolute_path(Path(artifacts_raw))

    api_key_value = settings.get(_OPENAI_ENV_KEY)
    format_bundle = _build_optional_picture_description_options(api_key_value)

    artifact_root.mkdir(parents=True, exist_ok=True)

    _run_conversions_batch(resolved_sources, artifact_root, format_bundle)


if __name__ == "__main__":
    main()

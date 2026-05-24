"""
Logging utilities for the Docling RAG Assistant.

Provides standardized logging configuration and utilities.
"""
import logging

from src.config.config import settings

_DEFAULT_LOGGER_NAME = "docling_rag_assistant"
_DEFAULT_LOG_LEVEL_NAME = "INFO"


def _resolve_log_level(level_value: str | int) -> int:
    """
    Resolve a logging level from a string name or integer.

    Args:
        level_value: Log level string (for example INFO) or int (logging.INFO).

    Returns:
        Integer log level compatible with logging.Logger.setLevel.
    """

    if isinstance(level_value, int):
        return level_value

    level_label = level_value if level_value else _DEFAULT_LOG_LEVEL_NAME
    resolved = getattr(logging, str(level_label).upper(), logging.INFO)

    return resolved


def setup_logger(name: str, level: int) -> logging.Logger:
    """
    Set up logging with stream handler and formatter.

    Args:
        name: Logger name identifier.
        level: Numeric logging level.

    Returns:
        Configured root logger instance for the requested name.

    Raises:
        None intentionally; unknown string levels mapped via _resolve_log_level at call sites.
    """

    configured_logger = logging.getLogger(name)
    configured_logger.setLevel(level)

    if not configured_logger.handlers:
        handler = logging.StreamHandler()
        formatter = logging.Formatter(
            "%(asctime)s - %(name)s - %(levelname)s - %(message)s",
        )
        handler.setFormatter(formatter)
        configured_logger.addHandler(handler)

    return configured_logger


def get_logger(name: str, level: int) -> logging.Logger:
    """
    Return or create the module logger using the setup helper.

    Args:
        name: Logger name identifier.
        level: Numeric logging level.

    Returns:
        Configured Logger instance.

    Raises:
        None intentionally.
    """

    return setup_logger(name, level)


def set_log_level(configured_logger: logging.Logger, level: int) -> None:
    """
    Update level on the logger and all attached handlers.

    Args:
        configured_logger: Target logger instance.
        level: Numeric logging level.

    Raises:
        None intentionally.
    """

    configured_logger.setLevel(level)

    for handler in configured_logger.handlers:
        handler.setLevel(level)


logger_name_raw = settings.COMMON.LOGGING.NAME
logger_level_raw = settings.COMMON.LOGGING.LEVEL or _DEFAULT_LOG_LEVEL_NAME
resolved_name = logger_name_raw or _DEFAULT_LOGGER_NAME
resolved_level = _resolve_log_level(logger_level_raw)

logger = get_logger(resolved_name, resolved_level)

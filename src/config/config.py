"""
Configuration loader for the Docling RAG Assistant project.

Uses Dynaconf to load settings from config.yml and merge environment variables.
"""
import os
from pathlib import Path

from dynaconf import Dynaconf

CONFIG_DIR = Path(__file__).parent
CONFIG_FILE = str(CONFIG_DIR / "config.yml")


def _load_config() -> Dynaconf:
    """
    Load Dynaconf settings from the YAML file and the process environment.

    Returns:
        Dynaconf settings object with merged environment overrides.
    """

    environment = dict(os.environ)
    dynaconf_settings = Dynaconf(
        settings_files=[CONFIG_FILE],
    )

    dynaconf_settings.update(environment)

    return dynaconf_settings


settings = _load_config()

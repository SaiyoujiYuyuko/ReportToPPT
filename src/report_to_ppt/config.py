"""Application configuration utilities."""

from __future__ import annotations

import os
from dataclasses import dataclass


class MissingSettingError(RuntimeError):
    """Raised when a required setting is missing."""


@dataclass(slots=True)
class OpenAISettings:
    """Settings for communicating with OpenAI services."""

    api_key: str
    base_url: str = "https://api.openai.com/v1"
    model: str = "gpt-4.1"


@dataclass(slots=True)
class AppSettings:
    """Top-level settings container."""

    openai: OpenAISettings
    chunk_size: int = 2_000
    chunk_overlap: int = 200


def load_settings() -> AppSettings:
    """Load settings from environment variables.

    Returns:
        AppSettings: Parsed application settings.

    Raises:
        MissingSettingError: If the OpenAI API key is missing.
    """

    api_key = os.getenv("OPENAI_API_KEY")
    if not api_key:
        raise MissingSettingError(
            "OPENAI_API_KEY environment variable is required to run the service."
        )

    base_url = os.getenv("OPENAI_BASE_URL", OpenAISettings.base_url)
    model = os.getenv("OPENAI_MODEL", OpenAISettings.model)

    return AppSettings(openai=OpenAISettings(api_key=api_key, base_url=base_url, model=model))

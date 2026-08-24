from __future__ import annotations

import os
from pathlib import Path

from dotenv import load_dotenv


BASE_DIR = Path(__file__).resolve().parents[2]

load_dotenv(BASE_DIR / ".env")


class Settings:
    """Application configuration."""

    def __init__(self) -> None:
        self.deepseek_api_key = self._require_env(
            "DEEPSEEK_API_KEY"
        )

        self.deepseek_model = os.getenv(
            "DEEPSEEK_MODEL",
            "deepseek-v4-flash",
        )

        self.deepseek_base_url = (
            "https://api.deepseek.com"
        )

        self.github_token = os.getenv(
            "GITHUB_TOKEN"
        )

        self.github_api_base_url = (
            "https://api.github.com"
        )

    @staticmethod
    def _require_env(
        name: str,
    ) -> str:
        value = os.getenv(name)

        if not value:
            raise RuntimeError(
                f"Required environment variable "
                f"is missing: {name}"
            )

        return value


settings = Settings()

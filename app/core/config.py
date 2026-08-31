from __future__ import annotations

from pathlib import Path

from pydantic_settings import (
    BaseSettings,
    SettingsConfigDict,
)


BASE_DIR = Path(__file__).resolve().parents[2]


class Settings(BaseSettings):
    """
    Application configuration loaded from environment variables
    and the project-level .env file.
    """

    deepseek_api_key: str

    deepseek_model: str = (
        "deepseek-v4-flash"
    )

    deepseek_base_url: str = (
        "https://api.deepseek.com"
    )

    github_token: str | None = None

    github_api_base_url: str = (
        "https://api.github.com"
    )

    model_config = SettingsConfigDict(
        env_file=BASE_DIR / ".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )


settings = Settings()

from pathlib import Path
from typing import Literal

from pydantic_settings import BaseSettings, SettingsConfigDict

BASE_DIR = Path(__file__).resolve().parents[2]


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=BASE_DIR / ".env",
        env_prefix="BLACKBOX_",
        extra="ignore",
    )

    app_name: str = "BlackBox"
    app_version: str = "0.1.0"

    database_url: str = (
        f"sqlite+aiosqlite:///{BASE_DIR / 'data' / 'blackbox.db'}"
    )

    model_provider: Literal["ollama", "groq"] = "ollama"
    groq_model: str = "qwen/qwen3.8-27b"

    ollama_url: str = "http://127.0.0.1:11434"
    ollama_model: str = "qwen3:4b"


settings = Settings()

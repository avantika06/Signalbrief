from __future__ import annotations

from functools import lru_cache
from pathlib import Path

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    app_env: str = "development"
    log_level: str = "INFO"

    ollama_base_url: str = "http://localhost:11434"
    ollama_chat_model: str = "qwen2.5:7b-instruct"
    ollama_embed_model: str = "nomic-embed-text"

    vector_store: str = "chroma"
    chroma_persist_dir: Path = Field(default=Path("./data/chroma"))
    chroma_collection: str = "signalbrief_kb"

    kb_root: Path = Field(default=Path("./data/kb"))
    competitor_signals_root: Path = Field(default=Path("./data/competitor_signals"))
    output_root: Path = Field(default=Path("./data/outputs"))

    gemini_api_key: str | None = None
    gemini_model: str = "gemini-2.0-flash"

    enable_tavily: bool = False
    tavily_api_key: str | None = None

    enable_notion: bool = False
    notion_api_key: str | None = None
    notion_database_id: str | None = None

    langchain_tracing_v2: str | None = None
    langchain_api_key: str | None = None
    langchain_project: str | None = None

    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8")


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    return Settings()

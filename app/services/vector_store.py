from __future__ import annotations

import chromadb
from chromadb.api.models.Collection import Collection

from app.core.config import get_settings


def get_chroma_client() -> chromadb.ClientAPI:
    settings = get_settings()
    settings.chroma_persist_dir.mkdir(parents=True, exist_ok=True)
    return chromadb.PersistentClient(path=str(settings.chroma_persist_dir))


def get_collection_name() -> str:
    settings = get_settings()
    return settings.chroma_collection


def get_or_create_collection() -> Collection:
    client = get_chroma_client()
    return client.get_or_create_collection(
        name=get_collection_name(),
        metadata={"hnsw:space": "cosine"},
    )

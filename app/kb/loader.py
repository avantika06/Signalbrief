from __future__ import annotations

from pathlib import Path

from app.core.config import get_settings
from app.kb.chunking import chunk_text


def load_kb_documents() -> list[dict]:
    """Load markdown KB source files from the configured KB root."""
    settings = get_settings()
    docs: list[dict] = []

    for path in sorted(Path(settings.kb_root).glob("*.md")):
        docs.append(
            {
                "source": path.name,
                "document_type": "markdown",
                "content": path.read_text(encoding="utf-8"),
            }
        )
    return docs


def build_kb_chunks(chunk_size: int = 800, overlap: int = 100) -> list[dict]:
    """Create chunk records from markdown KB source files."""
    docs = load_kb_documents()
    chunk_records: list[dict] = []

    for doc in docs:
        chunks = chunk_text(doc["content"], chunk_size=chunk_size, overlap=overlap)
        for index, chunk in enumerate(chunks):
            chunk_records.append(
                {
                    "chunk_id": f'{doc["source"]}::chunk-{index}',
                    "source": doc["source"],
                    "document_type": doc["document_type"],
                    "content": chunk,
                }
            )

    return chunk_records

from __future__ import annotations

from app.core.config import get_settings
from app.kb.loader import build_kb_chunks
from app.services.ollama_client import get_embedding_model
from app.services.vector_store import get_chroma_client, get_collection_name


def ingest_kb() -> dict[str, int | str]:
    """
    Embed KB chunks and upsert them into Chroma.

    This is intentionally simple and easy to inspect.
    """
    settings = get_settings()
    chunks = build_kb_chunks()
    if not chunks:
        return {"collection": settings.chroma_collection, "chunks": 0}

    embedding_model = get_embedding_model()
    client = get_chroma_client()
    collection_name = get_collection_name()

    texts = [chunk["content"] for chunk in chunks]
    vectors = embedding_model.embed_documents(texts)
    collection = client.get_or_create_collection(
        name=collection_name,
        metadata={"hnsw:space": "cosine"},
    )
    existing = collection.get(include=[])
    existing_ids = existing.get("ids", [])
    if existing_ids:
        collection.delete(ids=existing_ids)

    collection.upsert(
        ids=[chunk["chunk_id"] for chunk in chunks],
        embeddings=vectors,
        documents=texts,
        metadatas=[
            {
                "chunk_id": chunk["chunk_id"],
                "source": chunk["source"],
                "document_type": chunk["document_type"],
            }
            for chunk in chunks
        ],
    )
    return {"collection": settings.chroma_collection, "chunks": len(chunks)}


if __name__ == "__main__":
    result = ingest_kb()
    print(result)

from __future__ import annotations

from app.core.models import RetrievedChunk
from app.services.ollama_client import get_embedding_model
from app.services.vector_store import get_or_create_collection


def retrieve_context(query: str, top_k: int = 5) -> list[RetrievedChunk]:
    """Retrieve the top-k semantically similar KB chunks from Chroma."""
    collection = get_or_create_collection()
    embedding_model = get_embedding_model()
    query_vector = embedding_model.embed_query(query)

    response = collection.query(
        query_embeddings=[query_vector],
        n_results=top_k,
        include=["metadatas", "documents", "distances"],
    )

    chunks: list[RetrievedChunk] = []
    metadatas = response.get("metadatas", [[]])[0]
    documents = response.get("documents", [[]])[0]
    distances = response.get("distances", [[]])[0]

    for payload, document, distance in zip(metadatas, documents, distances):
        chunks.append(
            RetrievedChunk(
                chunk_id=payload.get("chunk_id"),
                source=payload.get("source", "unknown"),
                document_type=payload.get("document_type", "unknown"),
                content=document or "",
                score=1 - distance if distance is not None else None,
            )
        )
    return chunks

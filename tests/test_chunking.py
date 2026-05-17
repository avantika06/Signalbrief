from app.kb.chunking import chunk_text


def test_chunk_text_returns_content() -> None:
    text = "a" * 1200
    chunks = chunk_text(text, chunk_size=500, overlap=100)
    assert chunks
    assert len(chunks) >= 2


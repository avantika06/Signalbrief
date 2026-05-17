from __future__ import annotations

from langchain_ollama import ChatOllama, OllamaEmbeddings

from app.core.config import get_settings


def get_chat_model():
    settings = get_settings()
    if settings.gemini_api_key:
        from langchain_google_genai import ChatGoogleGenerativeAI
        return ChatGoogleGenerativeAI(
            model=settings.gemini_model,
            google_api_key=settings.gemini_api_key,
            max_output_tokens=4096,
            temperature=0.3,
        )
    return ChatOllama(model=settings.ollama_chat_model, base_url=settings.ollama_base_url)


def get_embedding_model() -> OllamaEmbeddings:
    settings = get_settings()
    return OllamaEmbeddings(model=settings.ollama_embed_model, base_url=settings.ollama_base_url)

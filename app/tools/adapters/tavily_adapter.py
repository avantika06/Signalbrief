from __future__ import annotations

import logging

logger = logging.getLogger(__name__)


def tavily_search(query: str, max_results: int = 5) -> list[dict]:
    """
    Search for competitor and market intelligence via Tavily.
    Returns a list of result dicts with keys: title, url, content.
    Raises ImportError if tavily-python is not installed.
    Raises ValueError if TAVILY_API_KEY is not set.
    """
    try:
        from tavily import TavilyClient
    except ImportError as exc:
        raise ImportError("Install tavily-python: pip install tavily-python") from exc

    from app.core.config import get_settings
    settings = get_settings()

    if not settings.tavily_api_key:
        raise ValueError("TAVILY_API_KEY is not set in environment.")

    client = TavilyClient(api_key=settings.tavily_api_key)
    response = client.search(
        query=query,
        search_depth="basic",
        max_results=max_results,
        include_answer=False,
    )
    results = response.get("results", [])
    logger.info("tavily_search returned %s results for query=%r", len(results), query[:80])
    return results

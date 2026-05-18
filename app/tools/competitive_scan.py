from __future__ import annotations

import json
import logging
from pathlib import Path

from app.core.config import get_settings
from app.core.models import ParsedRequest

logger = logging.getLogger(__name__)


def _signals_from_tavily(user_query: str, research_mode: bool = False) -> list[dict]:
    from app.tools.adapters.tavily_adapter import tavily_search

    if research_mode:
        search_query = user_query[:200]
    else:
        search_query = f"competitor marketing strategy campaign {user_query[:120]}"
    results = tavily_search(search_query, max_results=4)

    signals = []
    for r in results:
        signals.append({
            "competitor": r.get("url", "unknown").split("/")[2],
            "theme": r.get("title", "Unknown theme"),
            "channel_usage": ["web"],
            "creative_angle": (r.get("content") or "")[:200],
            "timing": None,
            "takeaway": r.get("title", ""),
        })
    return signals


def _signals_from_local() -> list[dict]:
    settings = get_settings()
    path = Path(settings.competitor_signals_root) / "signals.json"
    if not path.exists():
        logger.info("competitive_scan local dataset missing at %s", path)
        return []
    data = json.loads(path.read_text(encoding="utf-8"))
    return data.get("signals", [])


def run_competitive_scan(
    parsed_request: ParsedRequest | None,
    user_query: str,
    research_mode: bool = False,
) -> list[dict]:
    del parsed_request
    settings = get_settings()

    if settings.enable_tavily and settings.tavily_api_key:
        try:
            signals = _signals_from_tavily(user_query, research_mode=research_mode)
            logger.info("competitive_scan(tavily) returned %s signals", len(signals))
            return signals
        except Exception:
            logger.exception("Tavily scan failed — falling back to local dataset.")

    signals = _signals_from_local()
    logger.info("competitive_scan(local) returned %s signals for query=%r", len(signals), user_query[:80])
    return signals

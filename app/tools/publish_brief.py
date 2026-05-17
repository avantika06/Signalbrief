from __future__ import annotations

import json
import logging
import re
from datetime import datetime
from pathlib import Path

from app.core.config import get_settings

logger = logging.getLogger(__name__)


def _slugify(value: str, max_len: int = 80) -> str:
    normalized = re.sub(r"[^a-zA-Z0-9]+", "-", value).strip("-").lower()
    return (normalized or "strategy-brief")[:max_len].strip("-")


def publish_brief(title: str, content: str) -> dict[str, str]:
    settings = get_settings()
    output_root = Path(settings.output_root)
    output_root.mkdir(parents=True, exist_ok=True)

    timestamp = datetime.utcnow().strftime("%Y%m%d%H%M%S")
    filename = f"{timestamp}-{_slugify(title)}"

    markdown_path = output_root / f"{filename}.md"
    json_path = output_root / f"{filename}.json"

    markdown_path.write_text(content, encoding="utf-8")
    json_path.write_text(
        json.dumps({"title": title, "content": content}, indent=2),
        encoding="utf-8",
    )

    return {"markdown_path": str(markdown_path), "json_path": str(json_path)}

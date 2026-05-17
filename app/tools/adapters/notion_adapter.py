from __future__ import annotations

import logging

logger = logging.getLogger(__name__)

_HEADING_MAP = {"##": "heading_2", "###": "heading_3"}


def _markdown_to_blocks(markdown: str) -> list[dict]:
    """
    Convert simple markdown to Notion block objects.
    Handles headings (## / ###), bullet lists, and paragraphs.
    """
    blocks: list[dict] = []
    for line in markdown.splitlines():
        stripped = line.strip()
        if not stripped:
            continue

        heading_type = None
        for prefix, block_type in _HEADING_MAP.items():
            if stripped.startswith(prefix + " "):
                heading_type = block_type
                text = stripped[len(prefix) + 1:]
                break

        if heading_type:
            blocks.append({
                "object": "block",
                "type": heading_type,
                heading_type: {
                    "rich_text": [{"type": "text", "text": {"content": text}}]
                },
            })
        elif stripped.startswith("- ") or stripped.startswith("* "):
            text = stripped[2:]
            blocks.append({
                "object": "block",
                "type": "bulleted_list_item",
                "bulleted_list_item": {
                    "rich_text": [{"type": "text", "text": {"content": text}}]
                },
            })
        else:
            blocks.append({
                "object": "block",
                "type": "paragraph",
                "paragraph": {
                    "rich_text": [{"type": "text", "text": {"content": stripped}}]
                },
            })

    return blocks


def create_notion_page(title: str, content: str) -> str:
    """
    Create a Notion page under the configured parent page/database.
    Returns the URL of the created page.
    Raises ImportError if notion-client is not installed.
    Raises ValueError if env vars are missing.
    """
    try:
        from notion_client import Client
    except ImportError as exc:
        raise ImportError("Install notion-client: pip install notion-client") from exc

    from app.core.config import get_settings
    settings = get_settings()

    if not settings.notion_api_key:
        raise ValueError("NOTION_API_KEY is not set in environment.")
    if not settings.notion_database_id:
        raise ValueError("NOTION_DATABASE_ID (parent page ID) is not set in environment.")

    notion = Client(auth=settings.notion_api_key)
    blocks = _markdown_to_blocks(content)

    page = notion.pages.create(
        parent={"type": "page_id", "page_id": settings.notion_database_id},
        properties={
            "title": {
                "title": [{"type": "text", "text": {"content": title[:200]}}]
            }
        },
        children=blocks[:100],
    )

    url = page.get("url", "")
    logger.info("notion page created url=%s", url)
    return url

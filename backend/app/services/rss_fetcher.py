from __future__ import annotations

from datetime import datetime
from email.utils import parsedate_to_datetime
import feedparser

from app.core.sources import SOURCES

def _parse_datetime(entry):
    for key in ("published_parsed", "updated_parsed"):
        value = getattr(entry, key, None)
        if value:
            try:
                return datetime(*value[:6])
            except Exception:
                pass
    for key in ("published", "updated"):
        value = getattr(entry, key, None)
        if value:
            try:
                return parsedate_to_datetime(value)
            except Exception:
                pass
    return None

def fetch_feed_items():
    items = []
    for source in SOURCES:
        feed = feedparser.parse(source["feed_url"])
        for entry in feed.entries[:20]:
            title = getattr(entry, "title", "").strip()
            link = getattr(entry, "link", "").strip()
            summary = getattr(entry, "summary", "") or getattr(entry, "description", "") or ""
            if not title or not link:
                continue

            items.append({
                "title": title,
                "url": link,
                "source_name": source["name"],
                "source_type": source["type"],
                "category": source["category"],
                "content": summary,
                "published_at": _parse_datetime(entry),
            })
    return items

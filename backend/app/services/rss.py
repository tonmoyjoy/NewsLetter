from __future__ import annotations

import logging
from datetime import UTC, datetime
from email.utils import parsedate_to_datetime

import feedparser
import requests

from app.core.config import settings
from app.core.sources import SOURCES
from app.services.text import is_http_url, strip_html

log = logging.getLogger(__name__)

MAX_ENTRIES_PER_SOURCE = 25
_TIMEOUT = (5, 15)  # connect, read


def _user_agent() -> str:
    return f"{settings.SITE_NAME}Bot/1.0 (+{settings.PUBLIC_BASE_URL})"


def _parse_datetime(entry) -> datetime | None:
    for key in ("published_parsed", "updated_parsed"):
        value = entry.get(key)
        if value:
            try:
                return datetime(*value[:6], tzinfo=UTC)
            except (TypeError, ValueError):
                pass
    for key in ("published", "updated"):
        value = entry.get(key)
        if value:
            try:
                dt = parsedate_to_datetime(value)
                return dt if dt.tzinfo else dt.replace(tzinfo=UTC)
            except (TypeError, ValueError):
                pass
    return None


def fetch_source(source: dict, session: requests.Session | None = None) -> list[dict]:
    http = session or requests
    resp = http.get(source["feed_url"], timeout=_TIMEOUT, headers={"User-Agent": _user_agent()})
    resp.raise_for_status()
    feed = feedparser.parse(resp.content)
    items = []
    for entry in feed.entries[:MAX_ENTRIES_PER_SOURCE]:
        title = strip_html(entry.get("title", ""))
        link = (entry.get("link") or "").strip()
        if not title or not is_http_url(link):
            continue
        items.append(
            {
                "title": title[:500],
                "url": link,
                "source_name": source["name"],
                "category": source["category"],
                "trust": source.get("trust", 1.0),
                "content": strip_html(entry.get("summary") or entry.get("description") or "")[:8000],
                "published_at": _parse_datetime(entry),
            }
        )
    return items


def fetch_all(sources: list[dict] | None = None) -> tuple[list[dict], dict[str, str]]:
    """Returns (items, errors_by_source). One broken feed never stops the others."""
    items: list[dict] = []
    errors: dict[str, str] = {}
    with requests.Session() as session:
        for source in sources or SOURCES:
            try:
                got = fetch_source(source, session)
                items.extend(got)
                log.info("Fetched %d items from %s", len(got), source["name"])
            except Exception as exc:
                errors[source["name"]] = f"{exc.__class__.__name__}: {exc}"[:300]
                log.warning("Feed failed: %s: %s", source["name"], exc)
    return items, errors

from __future__ import annotations
from datetime import datetime, timezone

TRUSTED_SOURCE_BOOST = {
    "Reuters": 3.0,
    "BBC": 2.5,
    "TechCrunch": 2.0,
    "Hacker News": 1.5,
    "Google News - AI tools": 1.5,
    "Google News - Global": 1.5,
    "Google News - Bangladesh": 1.5,
}

CATEGORY_BOOST = {
    "AI": 2.5,
    "GLOBAL": 2.0,
    "BD": 2.0,
    "JOBS": 1.5,
}

def rank_article(item: dict) -> float:
    score = 0.0
    published_at = item.get("published_at")
    if published_at:
        if published_at.tzinfo is None:
            published_at = published_at.replace(tzinfo=timezone.utc)
        age_hours = max(0.0, (datetime.now(timezone.utc) - published_at).total_seconds() / 3600.0)
        score += max(0.0, 10.0 - age_hours / 6.0)

    source_name = item.get("source_name", "")
    for name, boost in TRUSTED_SOURCE_BOOST.items():
        if name.lower() in source_name.lower():
            score += boost

    score += CATEGORY_BOOST.get(item.get("category", "GLOBAL"), 0.0)

    text = f"{item.get('title','')} {item.get('content','')}".lower()
    if any(keyword in text for keyword in ["launch", "release", "funding", "jobs", "hiring", "model", "tool"]):
        score += 1.0

    return round(score, 3)

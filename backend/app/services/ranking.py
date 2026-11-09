from __future__ import annotations

from datetime import datetime

from app.db import as_utc, utcnow

CATEGORY_BOOST = {"AI": 2.5, "GLOBAL": 2.0, "BD": 2.0, "JOBS": 1.5}
KEYWORDS = ("launch", "release", "funding", "hiring", "jobs", "model", "regulation", "policy", "open source")


def base_score(item: dict, now: datetime | None = None) -> float:
    """Pre-LLM heuristic: freshness (0-10) + source trust + category + keyword signal."""
    now = now or utcnow()
    score = 0.0
    published = as_utc(item.get("published_at"))
    if published:
        age_hours = max(0.0, (now - published).total_seconds() / 3600.0)
        score += max(0.0, 10.0 - age_hours / 6.0)
    else:
        score += 3.0
    score += float(item.get("trust", 1.0))
    score += CATEGORY_BOOST.get(item.get("category", "GLOBAL"), 0.0)
    text = f"{item.get('title', '')} {item.get('content', '')}".lower()
    if any(k in text for k in KEYWORDS):
        score += 1.0
    return round(score, 3)


def final_score(base: float, llm_score: float | None) -> float:
    """Blend the heuristic with Gemini's editorial judgement (both roughly 0-15 / 1-10)."""
    if llm_score is None:
        return round(base, 3)
    return round(0.5 * base + 1.0 * llm_score, 3)


def personalize(articles: list, topics: list[str] | None) -> list:
    """Stable re-rank: preferred topics get a boost; nothing is dropped."""
    preferred = {t.upper() for t in (topics or [])}

    def key(a) -> float:
        return float(a.score or 0) + (3.0 if (a.category or "").upper() in preferred else 0.0)

    return sorted(articles, key=key, reverse=True)

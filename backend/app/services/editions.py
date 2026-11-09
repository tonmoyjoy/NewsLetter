"""The product: what each tier receives.

Free readers get a weekly digest (summaries, sponsor slot, upgrade prompt).
Premium readers get a daily brief with "why it matters" analysis and no ads."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import timedelta


@dataclass(frozen=True)
class Edition:
    key: str
    label: str
    premium: bool
    window: timedelta  # how far back to pick stories
    size: int  # stories per reader
    show_insight: bool
    show_sponsor: bool


EDITIONS: dict[str, Edition] = {
    "premium_daily": Edition(
        key="premium_daily",
        label="Daily Premium Brief",
        premium=True,
        window=timedelta(hours=36),
        size=10,
        show_insight=True,
        show_sponsor=False,
    ),
    "free_weekly": Edition(
        key="free_weekly",
        label="Weekly Digest",
        premium=False,
        window=timedelta(days=7),
        size=7,
        show_insight=False,
        show_sponsor=True,
    ),
}


def get_edition(key: str) -> Edition:
    try:
        return EDITIONS[key]
    except KeyError as exc:
        raise ValueError(f"Unknown edition '{key}'. Valid: {', '.join(EDITIONS)}") from exc

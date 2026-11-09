"""Jinja2 rendering for every email we send. Autoescaping is on for all HTML templates."""

from __future__ import annotations

from datetime import date
from pathlib import Path

from jinja2 import Environment, FileSystemLoader, select_autoescape

from app.core.config import settings
from app.core.security import make_confirm_token, make_manage_token, make_tracking_token
from app.services.editions import Edition

_env = Environment(
    loader=FileSystemLoader(Path(__file__).resolve().parent.parent / "templates"),
    autoescape=select_autoescape(["html"]),
    trim_blocks=True,
    lstrip_blocks=True,
)


def _base_context() -> dict:
    return {
        "site_name": settings.SITE_NAME,
        "tagline": settings.SITE_TAGLINE,
        "base_url": settings.PUBLIC_BASE_URL,
        "company_name": settings.COMPANY_NAME,
        "company_address": settings.COMPANY_ADDRESS,
        "support_email": settings.SUPPORT_EMAIL,
    }


def manage_links(subscriber_id: int) -> dict[str, str]:
    token = make_manage_token(subscriber_id)
    base = settings.PUBLIC_BASE_URL
    return {
        "unsubscribe_url": f"{base}/u/{token}",
        "preferences_url": f"{base}/preferences?token={token}",
        "billing_portal_url": f"{base}/api/billing/portal?token={token}",
        "upgrade_url": f"{base}/#pricing",
    }


def list_unsubscribe_headers(subscriber_id: int) -> dict[str, str]:
    """RFC 8058 one-click unsubscribe; Gmail and Yahoo require it for bulk senders."""
    return {
        "List-Unsubscribe": f"<{manage_links(subscriber_id)['unsubscribe_url']}>",
        "List-Unsubscribe-Post": "List-Unsubscribe=One-Click",
    }


def render_issue(
    *,
    edition: Edition,
    issue_date: date,
    title: str,
    intro: str,
    articles: list,
    subscriber_id: int,
    delivery_id: int | None,
    full_name: str | None = None,
) -> tuple[str, str]:
    base = settings.PUBLIC_BASE_URL
    tracking = make_tracking_token(delivery_id) if delivery_id else None

    def link(article) -> str:
        if tracking:
            return f"{base}/t/c/{tracking}/{article.id}"
        return article.url

    sponsor = None
    if edition.show_sponsor:
        if settings.SPONSOR_TEXT and settings.SPONSOR_URL:
            sponsor = {
                "name": settings.SPONSOR_NAME or "Our sponsor",
                "text": settings.SPONSOR_TEXT,
                "url": settings.SPONSOR_URL,
            }
        elif settings.SUPPORT_EMAIL:
            sponsor = {
                "name": f"Advertise in {settings.SITE_NAME}",
                "text": "Reach a growing audience of tech readers in Bangladesh and beyond.",
                "url": f"mailto:{settings.SUPPORT_EMAIL}?subject=Sponsorship",
            }

    ctx = {
        **_base_context(),
        **manage_links(subscriber_id),
        "edition": edition,
        "issue_date": issue_date.strftime("%d %b %Y"),
        "title": title,
        "intro": intro,
        "greeting_name": (full_name or "").split(" ")[0] if full_name else None,
        "items": [{"a": a, "href": link(a)} for a in articles],
        "sponsor": sponsor,
        "open_pixel": f"{base}/t/o/{tracking}.png" if tracking else None,
    }
    return _env.get_template("issue.html").render(ctx), _env.get_template("issue.txt").render(ctx)


def render_confirm(subscriber_id: int) -> tuple[str, str, str]:
    url = f"{settings.PUBLIC_BASE_URL}/api/subscribe/confirm?token={make_confirm_token(subscriber_id)}"
    ctx = {**_base_context(), "confirm_url": url}
    subject = f"Confirm your {settings.SITE_NAME} subscription"
    return subject, _env.get_template("confirm.html").render(ctx), _env.get_template("confirm.txt").render(ctx)

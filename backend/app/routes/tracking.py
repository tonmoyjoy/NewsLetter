"""Open/click tracking and one-click unsubscribe.

Tokens are HMAC-signed delivery ids, so nobody can forge opens/clicks for other readers.
Clicks redirect only to an article that is part of that delivery's issue: there is no
URL parameter at all, so this can never be an open redirect."""

from __future__ import annotations

import base64
import logging

from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import RedirectResponse, Response
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.security import read_manage_token, read_tracking_token
from app.db import get_db, utcnow
from app.models import Article, Delivery
from app.services import subscribers
from app.services.text import is_http_url

log = logging.getLogger(__name__)
router = APIRouter(tags=["tracking"])

PIXEL = base64.b64decode("R0lGODlhAQABAIAAAAAAAP///yH5BAEAAAAALAAAAAABAAEAAAIBRAA7")
_NO_STORE = {"Cache-Control": "no-store, max-age=0"}


@router.get("/t/o/{token}.png", include_in_schema=False)
def track_open(token: str, db: Session = Depends(get_db)):
    delivery_id = read_tracking_token(token)
    if delivery_id:
        d = db.get(Delivery, delivery_id)
        if d:
            d.open_count += 1
            d.opened_at = d.opened_at or utcnow()
            db.commit()
    return Response(PIXEL, media_type="image/gif", headers=_NO_STORE)


@router.get("/t/c/{token}/{article_id}", include_in_schema=False)
def track_click(token: str, article_id: int, db: Session = Depends(get_db)):
    delivery_id = read_tracking_token(token)
    d = db.get(Delivery, delivery_id) if delivery_id else None
    if d is None or article_id not in (d.newsletter.article_ids or []):
        raise HTTPException(404, "Link not found")
    article = db.get(Article, article_id)
    if article is None or not is_http_url(article.url):
        raise HTTPException(404, "Link not found")
    d.click_count += 1
    d.clicked_at = d.clicked_at or utcnow()
    d.opened_at = d.opened_at or d.clicked_at  # a click implies an open (pixels get blocked)
    db.commit()
    return RedirectResponse(article.url, status_code=302, headers=_NO_STORE)


@router.get("/u/{token}", include_in_schema=False)
def unsubscribe_page(token: str):
    # GET must not change state: link scanners pre-fetch URLs. Send people to a confirm page.
    return RedirectResponse(f"{settings.PUBLIC_BASE_URL}/unsubscribe?token={token}", status_code=303)


@router.post("/u/{token}", include_in_schema=False)
def one_click_unsubscribe(token: str, db: Session = Depends(get_db)):
    """RFC 8058 List-Unsubscribe-Post target used by Gmail/Yahoo/Apple Mail."""
    sub_id = read_manage_token(token)
    if not sub_id or not subscribers.unsubscribe(db, sub_id):
        raise HTTPException(400, "Invalid token")
    return Response(status_code=200)

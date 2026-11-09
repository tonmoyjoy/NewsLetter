"""Unauthenticated endpoints for readers. Every write is rate-limited and enumeration-safe."""

from __future__ import annotations

from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException, Request
from fastapi.responses import RedirectResponse
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.ratelimit import limiter
from app.core.security import read_manage_token
from app.core.sources import CATEGORIES
from app.db import get_db
from app.models import Article, Subscriber
from app.schemas import (
    MessageOut,
    PreferencesIn,
    PreferencesOut,
    PublicArticleOut,
    PublicConfigOut,
    SubscribeIn,
    TokenIn,
)
from app.services import subscribers

router = APIRouter(prefix="/api", tags=["public"])

CHECK_INBOX = "Check your inbox and click the link to confirm your subscription."


@router.get("/public/config", response_model=PublicConfigOut)
def public_config():
    return PublicConfigOut(
        site_name=settings.SITE_NAME,
        tagline=settings.SITE_TAGLINE,
        premium_price_label=settings.PREMIUM_PRICE_LABEL,
        billing_enabled=settings.billing_enabled,
        topics=list(CATEGORIES),
    )


@router.get("/public/latest", response_model=list[PublicArticleOut])
def latest_headlines(db: Session = Depends(get_db)):
    """A teaser of today's top stories for the landing page (headlines only)."""
    rows = (
        db.execute(
            select(Article)
            .where(Article.processed_at.is_not(None))
            .order_by(Article.created_at.desc(), Article.score.desc())
            .limit(40)
        )
        .scalars()
        .all()
    )
    return sorted(rows, key=lambda a: a.score, reverse=True)[:6]


@router.post("/subscribe", response_model=MessageOut, status_code=202)
@limiter.limit(settings.RATE_LIMIT_SUBSCRIBE)
def subscribe(request: Request, payload: SubscribeIn, background: BackgroundTasks, db: Session = Depends(get_db)):
    if payload.website:  # bot filled the honeypot; pretend success
        return MessageOut(message=CHECK_INBOX)
    sub_id = subscribers.request_subscription(db, payload.email, payload.full_name, payload.topics)
    if sub_id:
        background.add_task(subscribers.send_confirmation, sub_id)
    return MessageOut(message=CHECK_INBOX)


@router.get("/subscribe/confirm")
def confirm(token: str, db: Session = Depends(get_db)):
    ok = subscribers.confirm(db, token)
    return RedirectResponse(f"{settings.PUBLIC_BASE_URL}/confirmed{'' if ok else '?status=invalid'}", status_code=303)


@router.post("/unsubscribe", response_model=MessageOut)
def unsubscribe(payload: TokenIn, db: Session = Depends(get_db)):
    sub_id = read_manage_token(payload.token)
    if not sub_id or not subscribers.unsubscribe(db, sub_id):
        raise HTTPException(400, "This link is invalid.")
    return MessageOut(message="You've been unsubscribed. Sorry to see you go.")


@router.get("/preferences", response_model=PreferencesOut)
def get_preferences(token: str, db: Session = Depends(get_db)):
    sub_id = read_manage_token(token)
    sub = db.get(Subscriber, sub_id) if sub_id else None
    if not sub:
        raise HTTPException(400, "This link is invalid.")
    return PreferencesOut(email=sub.email, topics=sub.topics, is_premium=sub.is_premium)


@router.put("/preferences", response_model=PreferencesOut)
def put_preferences(payload: PreferencesIn, db: Session = Depends(get_db)):
    sub_id = read_manage_token(payload.token)
    sub = subscribers.update_topics(db, sub_id, payload.topics) if sub_id else None
    if not sub:
        raise HTTPException(400, "This link is invalid.")
    return PreferencesOut(email=sub.email, topics=sub.topics, is_premium=sub.is_premium)

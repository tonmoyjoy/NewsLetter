"""Subscriber lifecycle: double opt-in signup, confirmation, preferences, unsubscribe."""

from __future__ import annotations

import logging
from datetime import timedelta

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.security import read_confirm_token
from app.core.sources import CATEGORIES
from app.db import SessionLocal, as_utc, utcnow
from app.models import Subscriber, SubscriberStatus
from app.services import mailer, render

log = logging.getLogger(__name__)

RESEND_CONFIRM_AFTER = timedelta(minutes=2)
DEFAULT_TOPICS = ["AI", "GLOBAL", "BD"]


def clean_topics(topics: list[str] | None) -> list[str]:
    picked = [t.strip().upper() for t in (topics or []) if t and t.strip().upper() in CATEGORIES]
    return list(dict.fromkeys(picked)) or list(DEFAULT_TOPICS)


def get_by_email(db: Session, email: str) -> Subscriber | None:
    return db.execute(select(Subscriber).where(Subscriber.email == email.strip().lower())).scalar_one_or_none()


def get_or_create_pending(db: Session, email: str, source: str) -> Subscriber:
    sub = get_by_email(db, email)
    if sub is None:
        sub = Subscriber(
            email=email.strip().lower(), status=SubscriberStatus.PENDING, source=source, topics=list(DEFAULT_TOPICS)
        )
        db.add(sub)
        db.flush()
    return sub


def request_subscription(db: Session, email: str, full_name: str | None, topics: list[str] | None) -> int | None:
    """Returns the subscriber id that needs a confirmation email, or None.

    Responses to the caller are identical in every branch so the endpoint can't be used to
    discover who is subscribed, and an existing *active* record is never modified (no takeover).
    """
    sub = get_by_email(db, email)
    now = utcnow()
    if sub is None:
        sub = Subscriber(
            email=email.strip().lower(),
            full_name=(full_name or "").strip()[:200] or None,
            topics=clean_topics(topics),
            status=SubscriberStatus.PENDING,
        )
        db.add(sub)
    elif sub.status == SubscriberStatus.ACTIVE:
        return None
    else:  # pending, unsubscribed or bounced: reset to pending and (re)send confirmation
        last = as_utc(sub.confirm_sent_at)
        if sub.status == SubscriberStatus.PENDING and last and now - last < RESEND_CONFIRM_AFTER:
            return None
        sub.status = SubscriberStatus.PENDING
        sub.topics = clean_topics(topics)
        if full_name:
            sub.full_name = full_name.strip()[:200]
    sub.confirm_sent_at = now
    db.commit()
    return sub.id


def send_confirmation(subscriber_id: int) -> None:
    """Runs as a background task with its own session."""
    with SessionLocal() as db:
        sub = db.get(Subscriber, subscriber_id)
        if sub is None or sub.status != SubscriberStatus.PENDING:
            return
        subject, html, text = render.render_confirm(sub.id)
        try:
            mailer.send(
                mailer.OutgoingEmail(to=sub.email, subject=subject, html=html, text=text, tags={"type": "confirm"})
            )
        except (mailer.RetryableSendError, mailer.PermanentSendError) as exc:
            log.error("Confirmation email failed for subscriber %s: %s", sub.id, exc)


def confirm(db: Session, token: str) -> bool:
    sub_id = read_confirm_token(token)
    sub = db.get(Subscriber, sub_id) if sub_id else None
    if sub is None:
        return False
    if sub.status != SubscriberStatus.ACTIVE:
        sub.status = SubscriberStatus.ACTIVE
        sub.confirmed_at = utcnow()
        sub.unsubscribed_at = None
        db.commit()
    return True


def activate(db: Session, sub: Subscriber) -> None:
    """A completed checkout proves address ownership (the provider emails a receipt)."""
    if sub.status != SubscriberStatus.ACTIVE:
        sub.status = SubscriberStatus.ACTIVE
        sub.confirmed_at = sub.confirmed_at or utcnow()
        sub.unsubscribed_at = None


def unsubscribe(db: Session, subscriber_id: int) -> bool:
    sub = db.get(Subscriber, subscriber_id)
    if sub is None:
        return False
    if sub.status != SubscriberStatus.UNSUBSCRIBED:
        sub.status = SubscriberStatus.UNSUBSCRIBED
        sub.unsubscribed_at = utcnow()
        db.commit()
        log.info("Subscriber %s unsubscribed", sub.id)
    return True


def update_topics(db: Session, subscriber_id: int, topics: list[str]) -> Subscriber | None:
    sub = db.get(Subscriber, subscriber_id)
    if sub is None:
        return None
    sub.topics = clean_topics(topics)
    db.commit()
    return sub

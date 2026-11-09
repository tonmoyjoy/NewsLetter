"""Entitlements. The *only* code path that grants or revokes premium access."""

from __future__ import annotations

import logging
from datetime import datetime

from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.billing.base import BillingProvider, SubscriptionEvent
from app.billing.lemonsqueezy import LemonSqueezy
from app.core.security import sha256_hex
from app.db import as_utc, utcnow
from app.models import Subscriber, Subscription, WebhookEvent
from app.services import subscribers as subscriber_service

log = logging.getLogger(__name__)

# past_due keeps access while the provider retries the card (dunning).
ENTITLED_STATUSES = {"active", "on_trial", "past_due"}


def get_provider() -> BillingProvider:
    return LemonSqueezy()


def is_entitled(sub: Subscription, now: datetime | None = None) -> bool:
    now = now or utcnow()
    if sub.status in ENTITLED_STATUSES:
        return True
    ends_at = as_utc(sub.ends_at)
    # Cancelled subscriptions stay paid-up until the end of the billing period.
    return sub.status == "cancelled" and ends_at is not None and ends_at > now


def refresh_premium(db: Session, subscriber: Subscriber, now: datetime | None = None) -> bool:
    subs = db.execute(select(Subscription).where(Subscription.subscriber_id == subscriber.id)).scalars().all()
    subscriber.is_premium = any(is_entitled(s, now) for s in subs)
    return subscriber.is_premium


def refresh_all_entitlements(db: Session) -> int:
    """Daily job: expires cancelled subscriptions whose period has ended."""
    now = utcnow()
    changed = 0
    ids = db.execute(select(Subscription.subscriber_id).distinct()).scalars().all()
    for sid in ids:
        sub = db.get(Subscriber, sid)
        before = sub.is_premium
        if refresh_premium(db, sub, now) != before:
            changed += 1
    db.commit()
    return changed


def record_webhook(db: Session, provider: str, raw_body: bytes, event_name: str) -> WebhookEvent | None:
    """Returns None when this exact payload was already processed (provider retry)."""
    digest = sha256_hex(raw_body)
    existing = db.execute(
        select(WebhookEvent).where(WebhookEvent.provider == provider, WebhookEvent.payload_sha256 == digest)
    ).scalar_one_or_none()
    if existing and existing.processed_at:
        return None
    if existing:
        return existing
    ev = WebhookEvent(provider=provider, event_name=event_name, payload_sha256=digest)
    db.add(ev)
    try:
        db.commit()
    except IntegrityError:  # concurrent delivery of the same payload
        db.rollback()
        return None
    return ev


def _find_subscriber(db: Session, event: SubscriptionEvent) -> Subscriber | None:
    if event.subscriber_id:
        sub = db.get(Subscriber, event.subscriber_id)
        if sub and (not event.email or sub.email == event.email):
            return sub
    if event.email:
        return subscriber_service.get_or_create_pending(db, event.email, source="checkout")
    return None


def apply_subscription_event(db: Session, provider: str, event: SubscriptionEvent) -> Subscriber | None:
    subscriber = _find_subscriber(db, event)
    if subscriber is None:
        log.error("Webhook %s has no resolvable subscriber", event.provider_subscription_id)
        return None

    record = db.execute(
        select(Subscription).where(
            Subscription.provider == provider,
            Subscription.provider_subscription_id == event.provider_subscription_id,
        )
    ).scalar_one_or_none()
    if record is None:
        record = Subscription(
            provider=provider, provider_subscription_id=event.provider_subscription_id, subscriber_id=subscriber.id
        )
        db.add(record)

    record.subscriber_id = subscriber.id
    record.status = event.status
    record.provider_customer_id = event.customer_id or record.provider_customer_id
    record.variant_id = event.variant_id or record.variant_id
    record.renews_at = event.renews_at
    record.ends_at = event.ends_at
    record.customer_portal_url = event.customer_portal_url or record.customer_portal_url
    db.flush()

    if is_entitled(record):
        subscriber_service.activate(db, subscriber)
    refresh_premium(db, subscriber)
    db.commit()
    log.info(
        "Billing %s: subscriber=%s status=%s premium=%s",
        event.event_name,
        subscriber.id,
        event.status,
        subscriber.is_premium,
    )
    return subscriber


def portal_url(db: Session, subscriber_id: int) -> str | None:
    return db.execute(
        select(Subscription.customer_portal_url)
        .where(Subscription.subscriber_id == subscriber_id, Subscription.customer_portal_url.is_not(None))
        .order_by(Subscription.updated_at.desc())
        .limit(1)
    ).scalar_one_or_none()

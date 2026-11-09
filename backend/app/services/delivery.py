"""The send queue. `deliveries` rows are claimed with SELECT … FOR UPDATE SKIP LOCKED, so any
number of workers can run without double-sending; Resend's Idempotency-Key covers crashes
between "sent" and "marked sent"."""

from __future__ import annotations

import logging
import time
from datetime import timedelta

from sqlalchemy import or_, select, update
from sqlalchemy.orm import Session

from app.core.config import settings
from app.db import utcnow
from app.models import Delivery, DeliveryStatus, Newsletter, Subscriber, SubscriberStatus
from app.services import issues, mailer, render
from app.services.editions import get_edition

log = logging.getLogger(__name__)

STALE_CLAIM = timedelta(minutes=10)


def claim_batch(db: Session, limit: int = 50) -> list[int]:
    now = utcnow()
    # Recover rows a crashed worker left in "sending".
    db.execute(
        update(Delivery)
        .where(Delivery.status == DeliveryStatus.SENDING, Delivery.claimed_at < now - STALE_CLAIM)
        .values(status=DeliveryStatus.RETRY, next_attempt_at=now)
    )
    rows = (
        db.execute(
            select(Delivery)
            .where(
                Delivery.status.in_((DeliveryStatus.PENDING, DeliveryStatus.RETRY)),
                or_(Delivery.next_attempt_at.is_(None), Delivery.next_attempt_at <= now),
            )
            .order_by(Delivery.id)
            .limit(limit)
            .with_for_update(skip_locked=True)
        )
        .scalars()
        .all()
    )
    for d in rows:
        d.status = DeliveryStatus.SENDING
        d.claimed_at = now
    db.commit()
    return [d.id for d in rows]


def _backoff(attempts: int) -> timedelta:
    return timedelta(minutes=min(60, 2**attempts))


def send_one(db: Session, delivery_id: int) -> str:
    d = db.get(Delivery, delivery_id)
    issue: Newsletter = d.newsletter
    sub: Subscriber = d.subscriber
    edition = get_edition(issue.edition)

    # Re-check eligibility at send time: reader may have unsubscribed or lapsed since enqueue.
    if sub.status != SubscriberStatus.ACTIVE or (edition.premium and not sub.is_premium):
        d.status = DeliveryStatus.SKIPPED
        db.commit()
        return d.status

    html, text = render.render_issue(
        edition=edition,
        issue_date=issue.issue_date,
        title=issue.title,
        intro=issue.intro,
        articles=issues.articles_for(db, issue, sub.topics),
        subscriber_id=sub.id,
        delivery_id=d.id,
        full_name=sub.full_name,
    )
    email = mailer.OutgoingEmail(
        to=sub.email,
        subject=issue.subject,
        html=html,
        text=text,
        headers=render.list_unsubscribe_headers(sub.id),
        tags={"edition": edition.key, "issue": str(issue.id)},
        idempotency_key=f"delivery-{d.id}",
    )
    d.attempts += 1
    try:
        d.provider_message_id = mailer.send(email)
        d.status = DeliveryStatus.SENT
        d.sent_at = utcnow()
        d.last_error = None
    except mailer.PermanentSendError as exc:
        d.status = DeliveryStatus.FAILED
        d.last_error = str(exc)
        log.error("Delivery %s failed permanently: %s", d.id, exc)
    except mailer.RetryableSendError as exc:
        d.last_error = str(exc)
        if d.attempts >= settings.SEND_MAX_ATTEMPTS:
            d.status = DeliveryStatus.FAILED
            log.error("Delivery %s gave up after %d attempts: %s", d.id, d.attempts, exc)
        else:
            d.status = DeliveryStatus.RETRY
            d.next_attempt_at = utcnow() + _backoff(d.attempts)
            log.warning("Delivery %s will retry: %s", d.id, exc)
    db.commit()
    return d.status


def process_queue(db: Session, batch_size: int = 50, rate_per_second: float | None = None) -> dict[str, int]:
    """One pass over the queue. Returns counts by resulting status."""
    rate = rate_per_second if rate_per_second is not None else settings.SEND_RATE_PER_SECOND
    interval = 1.0 / rate if rate > 0 else 0.0
    counts: dict[str, int] = {}
    for delivery_id in claim_batch(db, batch_size):
        started = time.monotonic()
        try:
            status = send_one(db, delivery_id)
        except Exception:
            db.rollback()
            log.exception("Unexpected error sending delivery %s", delivery_id)
            db.execute(
                update(Delivery)
                .where(Delivery.id == delivery_id)
                .values(status=DeliveryStatus.RETRY, next_attempt_at=utcnow() + _backoff(1))
            )
            db.commit()
            status = "error"
        counts[status] = counts.get(status, 0) + 1
        sleep_for = interval - (time.monotonic() - started)
        if sleep_for > 0:
            time.sleep(sleep_for)
    issues.finalize_sent(db)
    return counts

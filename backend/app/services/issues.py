"""Build an issue once per edition per day, then enqueue one delivery per eligible reader."""

from __future__ import annotations

import logging
from datetime import date, datetime
from zoneinfo import ZoneInfo

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.billing.service import refresh_all_entitlements
from app.core.config import settings
from app.db import utcnow
from app.models import Article, Delivery, DeliveryStatus, IssueStatus, Newsletter, Subscriber, SubscriberStatus
from app.services import clustering, llm
from app.services.editions import Edition, get_edition
from app.services.ranking import personalize

log = logging.getLogger(__name__)

POOL_MULTIPLIER = 2  # candidates stored per issue, so personalisation has room to re-rank


class NotEnoughContent(Exception):
    pass


def local_today() -> date:
    return datetime.now(ZoneInfo(settings.TIMEZONE)).date()


def select_articles(db: Session, edition: Edition, now: datetime | None = None) -> list[Article]:
    now = now or utcnow()
    candidates = (
        db.execute(
            select(Article)
            .where(Article.processed_at.is_not(None), Article.created_at >= now - edition.window)
            .order_by(Article.score.desc(), Article.id.desc())
            .limit(300)
        )
        .scalars()
        .all()
    )
    return clustering.diversify(list(candidates), edition.size * POOL_MULTIPLIER)


def build_issue(db: Session, edition_key: str, issue_date: date | None = None) -> Newsletter:
    """Idempotent: returns the existing issue for (edition, date) if one was already built."""
    edition = get_edition(edition_key)
    issue_date = issue_date or local_today()
    existing = db.execute(
        select(Newsletter).where(Newsletter.edition == edition.key, Newsletter.issue_date == issue_date)
    ).scalar_one_or_none()
    if existing:
        return existing

    pool = select_articles(db, edition)
    if len(pool) < 3:
        raise NotEnoughContent(f"Only {len(pool)} processed stories in the {edition.label} window")

    headlines = [a.headline or a.title for a in pool[: edition.size]]
    issue = Newsletter(
        edition=edition.key,
        issue_date=issue_date,
        title=edition.label,
        subject=llm.write_subject(edition.label, headlines),
        intro=llm.write_intro(edition.label, headlines),
        article_ids=[a.id for a in pool],
        status=IssueStatus.DRAFT,
    )
    db.add(issue)
    db.commit()
    log.info("Built issue %s (%s, %s) with %d candidates", issue.id, edition.key, issue_date, len(pool))
    return issue


def recipients_query(edition: Edition):
    q = select(Subscriber.id).where(Subscriber.status == SubscriberStatus.ACTIVE)
    return q.where(Subscriber.is_premium.is_(edition.premium))


def enqueue(db: Session, issue: Newsletter) -> int:
    """Creates pending deliveries for every eligible reader. Safe to call repeatedly."""
    if issue.status == IssueStatus.SENT:
        return 0
    edition = get_edition(issue.edition)
    refresh_all_entitlements(db)  # expire lapsed cancellations before choosing recipients
    wanted = set(db.execute(recipients_query(edition)).scalars().all())
    already = set(db.execute(select(Delivery.subscriber_id).where(Delivery.newsletter_id == issue.id)).scalars().all())
    new_ids = sorted(wanted - already)
    now = utcnow()
    db.add_all(
        Delivery(newsletter_id=issue.id, subscriber_id=sid, status=DeliveryStatus.PENDING, next_attempt_at=now)
        for sid in new_ids
    )
    issue.status = IssueStatus.SENDING
    issue.recipients_count = len(already) + len(new_ids)
    db.commit()
    log.info("Enqueued %d deliveries for issue %s", len(new_ids), issue.id)
    return len(new_ids)


def articles_for(db: Session, issue: Newsletter, topics: list[str] | None) -> list[Article]:
    edition = get_edition(issue.edition)
    ids = issue.article_ids or []
    by_id = {a.id: a for a in db.execute(select(Article).where(Article.id.in_(ids))).scalars().all()}
    pool = [by_id[i] for i in ids if i in by_id]
    return personalize(pool, topics)[: edition.size]


def finalize_sent(db: Session) -> int:
    """Marks issues as sent once nothing is left in their queue."""
    open_states = (DeliveryStatus.PENDING, DeliveryStatus.SENDING, DeliveryStatus.RETRY)
    sending = db.execute(select(Newsletter).where(Newsletter.status == IssueStatus.SENDING)).scalars().all()
    done = 0
    for issue in sending:
        remaining = db.execute(
            select(func.count(Delivery.id)).where(Delivery.newsletter_id == issue.id, Delivery.status.in_(open_states))
        ).scalar_one()
        if remaining == 0:
            issue.status = IssueStatus.SENT
            issue.sent_at = utcnow()
            done += 1
    db.commit()
    return done

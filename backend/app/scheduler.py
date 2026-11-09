"""Cron process: `python -m app.scheduler`. Run exactly ONE replica.

Even if two ran by mistake, issues are unique per (edition, date) and deliveries per
(issue, reader), so readers would still get one email."""

from __future__ import annotations

import logging

from apscheduler.schedulers.blocking import BlockingScheduler

from app.billing.service import refresh_all_entitlements
from app.core.config import settings
from app.core.logging import configure_logging
from app.db import SessionLocal
from app.services import ingest, issues

log = logging.getLogger("app.scheduler")


def job_ingest() -> None:
    with SessionLocal() as db:
        ingest.run_pipeline(db)


def job_issue(edition_key: str) -> None:
    with SessionLocal() as db:
        ingest.run_pipeline(db)  # freshest possible content right before building
        try:
            issue = issues.build_issue(db, edition_key)
        except issues.NotEnoughContent as exc:
            log.error("Skipping %s: %s", edition_key, exc)
            return
        if settings.AUTO_SEND:
            issues.enqueue(db, issue)
        else:
            log.info("AUTO_SEND is off: issue %s left as draft for review", issue.id)


def job_entitlements() -> None:
    with SessionLocal() as db:
        changed = refresh_all_entitlements(db)
        log.info("Entitlements refreshed, %d changed", changed)


def build_scheduler() -> BlockingScheduler:
    sched = BlockingScheduler(timezone=settings.TIMEZONE, job_defaults={"coalesce": True, "misfire_grace_time": 3600})
    sched.add_job(job_ingest, "interval", hours=settings.INGEST_EVERY_HOURS, id="ingest", max_instances=1)
    sched.add_job(
        job_issue, "cron", args=["premium_daily"], hour=settings.PREMIUM_DAILY_HOUR, minute=0, id="premium_daily"
    )
    sched.add_job(
        job_issue,
        "cron",
        args=["free_weekly"],
        day_of_week=settings.FREE_WEEKLY_DAY,
        hour=settings.FREE_WEEKLY_HOUR,
        minute=0,
        id="free_weekly",
    )
    sched.add_job(job_entitlements, "cron", hour=0, minute=30, id="entitlements")
    return sched


def main() -> None:
    configure_logging()
    sched = build_scheduler()
    for job in sched.get_jobs():
        log.info("Scheduled %s: %s", job.id, job.trigger)
    sched.start()


if __name__ == "__main__":
    main()

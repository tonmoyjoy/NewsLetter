from datetime import timedelta

import pytest

from app.db import utcnow
from app.models import Delivery, DeliveryStatus, IssueStatus, SubscriberStatus
from app.services import delivery, issues, llm, mailer
from tests.conftest import make_article, make_subscriber


@pytest.fixture
def stories(db):
    return [make_article(db, category=c) for c in ["AI", "BD", "GLOBAL", "JOBS", "AI", "BD", "AI", "GLOBAL"] * 3]


def _send_all(db):
    return delivery.process_queue(db, rate_per_second=0)


def test_build_issue_once_per_edition_per_day(db, stories, flags, monkeypatch):
    flags(gemini_enabled=True)
    calls = []
    monkeypatch.setattr(llm, "_call", lambda prompt, schema=None: calls.append(prompt) or "Generated subject line ok")
    a = issues.build_issue(db, "premium_daily")
    b = issues.build_issue(db, "premium_daily")
    assert a.id == b.id and len(calls) == 2  # one subject + one intro, total
    assert len(a.article_ids) <= 20


def test_build_issue_requires_content(db):
    with pytest.raises(issues.NotEnoughContent):
        issues.build_issue(db, "free_weekly")
    with pytest.raises(ValueError):
        issues.build_issue(db, "nope")


def test_build_issue_respects_window(db):
    for _ in range(5):
        make_article(db, created_at=utcnow() - timedelta(days=3))
    with pytest.raises(issues.NotEnoughContent):
        issues.build_issue(db, "premium_daily")  # 36h window
    assert issues.build_issue(db, "free_weekly")  # 7-day window


def test_recipients_by_tier_and_status(db, stories):
    free = make_subscriber(db)
    paid = make_subscriber(db, premium=True)
    make_subscriber(db, status=SubscriberStatus.PENDING)
    make_subscriber(db, status=SubscriberStatus.UNSUBSCRIBED)

    weekly = issues.build_issue(db, "free_weekly")
    daily = issues.build_issue(db, "premium_daily")
    assert issues.enqueue(db, weekly) == 1
    assert issues.enqueue(db, daily) == 1
    assert {d.subscriber_id for d in weekly.deliveries} == {free.id}
    assert {d.subscriber_id for d in daily.deliveries} == {paid.id}
    assert issues.enqueue(db, weekly) == 0  # idempotent


def test_send_renders_personalised_compliant_email(db, stories, outbox):
    sub = make_subscriber(db, topics=["JOBS"], full_name="Karim Uddin")
    issue = issues.build_issue(db, "free_weekly")
    issues.enqueue(db, issue)
    assert _send_all(db) == {DeliveryStatus.SENT: 1}

    email = outbox[0]
    assert email.to == sub.email and email.subject == issue.subject
    assert email.headers["List-Unsubscribe-Post"] == "List-Unsubscribe=One-Click"
    assert email.headers["List-Unsubscribe"].startswith("<http://testserver/u/")
    assert email.idempotency_key.startswith("delivery-")
    assert "Hi Karim" in email.html and "Unsubscribe" in email.html and "Dhaka" in email.html
    assert "/t/c/" in email.html and "/t/o/" in email.html
    assert "Upgrade to Premium" in email.html and "Why it matters" not in email.html
    first_story = email.html.index("JOBS ·")
    assert first_story < email.html.index("AI ·")  # topic preference wins

    db.refresh(issue)
    assert issue.status == IssueStatus.SENT and issue.sent_at


def test_premium_email_has_insight_and_no_ads(db, stories, outbox):
    make_subscriber(db, premium=True)
    issue = issues.build_issue(db, "premium_daily")
    issues.enqueue(db, issue)
    _send_all(db)
    html = outbox[0].html
    assert "Why it matters" in html and "Sponsored" not in html and "Manage subscription" in html


def test_html_is_escaped(db, outbox):
    for i in range(3):
        make_article(db, headline=f"<script>alert({i})</script>", summary="<img src=x onerror=alert(1)>")
    make_subscriber(db)
    issues.enqueue(db, issues.build_issue(db, "free_weekly"))
    _send_all(db)
    assert "<script>alert" not in outbox[0].html and "&lt;script&gt;" in outbox[0].html
    assert "<img src=x" not in outbox[0].html


def test_llm_cost_does_not_scale_with_readers(db, stories, flags, monkeypatch, outbox):
    flags(gemini_enabled=True)
    calls = []
    monkeypatch.setattr(llm, "_call", lambda prompt, schema=None: calls.append(1) or "Long enough generated text")
    for _ in range(25):
        make_subscriber(db)
    issues.enqueue(db, issues.build_issue(db, "free_weekly"))
    _send_all(db)
    assert len(outbox) == 25 and len(calls) == 2


def test_retryable_errors_back_off_then_fail(db, stories, monkeypatch):
    make_subscriber(db)
    issues.enqueue(db, issues.build_issue(db, "free_weekly"))

    def flaky(email):
        raise mailer.RetryableSendError("429")

    monkeypatch.setattr(mailer, "send", flaky)
    assert _send_all(db) == {DeliveryStatus.RETRY: 1}
    d = db.query(Delivery).one()
    assert d.next_attempt_at > utcnow() and d.attempts == 1
    assert _send_all(db) == {}  # not due yet

    from app.core.config import settings

    for _ in range(settings.SEND_MAX_ATTEMPTS - 1):
        d.next_attempt_at = utcnow() - timedelta(seconds=1)
        db.commit()
        _send_all(db)
        db.refresh(d)
    assert d.status == DeliveryStatus.FAILED and "429" in d.last_error


def test_permanent_errors_fail_immediately(db, stories, monkeypatch):
    make_subscriber(db)
    issues.enqueue(db, issues.build_issue(db, "free_weekly"))
    monkeypatch.setattr(mailer, "send", lambda e: (_ for _ in ()).throw(mailer.PermanentSendError("422 invalid")))
    assert _send_all(db) == {DeliveryStatus.FAILED: 1}


def test_unexpected_errors_are_contained(db, stories, monkeypatch):
    make_subscriber(db)
    issues.enqueue(db, issues.build_issue(db, "free_weekly"))
    monkeypatch.setattr(mailer, "send", lambda e: 1 / 0)
    assert _send_all(db) == {"error": 1}
    assert db.query(Delivery).one().status == DeliveryStatus.RETRY


def test_reader_who_unsubscribes_mid_send_is_skipped(db, stories, outbox):
    sub = make_subscriber(db)
    issues.enqueue(db, issues.build_issue(db, "free_weekly"))
    sub.status = SubscriberStatus.UNSUBSCRIBED
    db.commit()
    assert _send_all(db) == {DeliveryStatus.SKIPPED: 1}
    assert outbox == []


def test_stale_claims_are_recovered(db, stories, outbox):
    make_subscriber(db)
    issues.enqueue(db, issues.build_issue(db, "free_weekly"))
    d = db.query(Delivery).one()
    d.status, d.claimed_at = DeliveryStatus.SENDING, utcnow() - timedelta(hours=1)
    db.commit()
    assert _send_all(db) == {DeliveryStatus.SENT: 1}


def test_empty_issue_is_finalised(db, stories):
    issue = issues.build_issue(db, "free_weekly")
    assert issues.enqueue(db, issue) == 0
    _send_all(db)
    db.refresh(issue)
    assert issue.status == IssueStatus.SENT
    assert issues.enqueue(db, issue) == 0

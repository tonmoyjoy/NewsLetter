import hashlib
import hmac
import json
from datetime import timedelta
from unittest.mock import MagicMock

import pytest

from app.billing import lemonsqueezy, service
from app.core.config import settings
from app.core.security import make_manage_token
from app.db import utcnow
from app.models import Subscriber, SubscriberStatus, Subscription, WebhookEvent
from tests.conftest import make_subscriber


def _payload(
    event="subscription_created",
    status="active",
    sub_id="sub_1",
    email="buyer@reader.io",
    subscriber_id=None,
    ends_at=None,
    store_id=1234,
    data_type="subscriptions",
):
    custom = {"subscriber_id": str(subscriber_id)} if subscriber_id else {}
    return {
        "meta": {"event_name": event, "custom_data": custom},
        "data": {
            "type": data_type,
            "id": sub_id,
            "attributes": {
                "store_id": store_id,
                "customer_id": 99,
                "variant_id": 5678,
                "status": status,
                "user_email": email,
                "renews_at": (utcnow() + timedelta(days=30)).isoformat().replace("+00:00", "Z"),
                "ends_at": ends_at,
                "urls": {"customer_portal": "https://store.lemonsqueezy.com/billing?x=1"},
            },
        },
    }


def _post(client, body: dict, secret=None, signature=None):
    raw = json.dumps(body).encode()
    sig = (
        signature
        or hmac.new((secret or settings.LEMONSQUEEZY_WEBHOOK_SECRET).encode(), raw, hashlib.sha256).hexdigest()
    )
    return client.post(
        "/api/billing/webhook", content=raw, headers={"X-Signature": sig, "Content-Type": "application/json"}
    )


def _get(db, email):
    db.expire_all()
    return db.query(Subscriber).filter_by(email=email).one()


def test_webhook_rejects_bad_or_missing_signature(client, db):
    assert _post(client, _payload(), secret="wrong-secret").status_code == 401
    r = client.post("/api/billing/webhook", content=b"{}")
    assert r.status_code == 401
    assert db.query(Subscription).count() == 0


def test_subscription_created_grants_premium_and_activates(client, db):
    sub = make_subscriber(db, email="buyer@reader.io", status=SubscriberStatus.PENDING)
    r = _post(client, _payload(subscriber_id=sub.id))
    assert r.status_code == 200 and r.json() == {"ok": True}
    s = _get(db, "buyer@reader.io")
    assert s.is_premium and s.status == SubscriberStatus.ACTIVE
    rec = db.query(Subscription).one()
    assert rec.customer_portal_url.startswith("https://")


def test_webhook_without_custom_data_matches_or_creates_by_email(client, db):
    _post(client, _payload(email="fresh@reader.io"))
    assert _get(db, "fresh@reader.io").is_premium


def test_custom_data_for_other_email_falls_back_to_email(client, db):
    victim = make_subscriber(db, email="victim@reader.io")
    _post(client, _payload(subscriber_id=victim.id, email="payer@reader.io"))
    assert not _get(db, "victim@reader.io").is_premium
    assert _get(db, "payer@reader.io").is_premium


def test_duplicate_webhook_processed_once(client, db, monkeypatch):
    calls = []
    orig = service.apply_subscription_event
    monkeypatch.setattr(service, "apply_subscription_event", lambda *a, **k: calls.append(1) or orig(*a, **k))
    body = _payload()
    assert _post(client, body).json() == {"ok": True}
    assert _post(client, body).json() == {"ok": True, "duplicate": True}
    assert len(calls) == 1
    assert db.query(WebhookEvent).count() == 1


def test_processing_failure_returns_500_and_is_retried(client, db, monkeypatch):
    def boom(*a, **k):
        raise RuntimeError("db down")

    monkeypatch.setattr(service, "apply_subscription_event", boom)
    assert _post(client, _payload()).status_code == 500
    ev = db.query(WebhookEvent).one()
    assert ev.processed_at is None and "db down" in ev.error
    monkeypatch.undo()
    assert _post(client, _payload()).json() == {"ok": True}


def test_cancelled_keeps_access_until_period_end(client, db):
    _post(client, _payload())
    future = (utcnow() + timedelta(days=5)).isoformat()
    _post(client, _payload(event="subscription_cancelled", status="cancelled", ends_at=future))
    assert _get(db, "buyer@reader.io").is_premium

    rec = db.query(Subscription).one()
    rec.ends_at = utcnow() - timedelta(minutes=1)
    db.commit()
    assert service.refresh_all_entitlements(db) == 1
    assert not _get(db, "buyer@reader.io").is_premium


@pytest.mark.parametrize("status", ["expired", "unpaid", "paused"])
def test_non_entitled_statuses_revoke(client, db, status):
    _post(client, _payload())
    _post(client, _payload(event="subscription_updated", status=status))
    assert not _get(db, "buyer@reader.io").is_premium


def test_past_due_keeps_access_during_dunning(client, db):
    _post(client, _payload())
    _post(client, _payload(event="subscription_updated", status="past_due"))
    assert _get(db, "buyer@reader.io").is_premium


def test_ignores_foreign_store_and_non_subscription_events(client, db):
    assert _post(client, _payload(store_id=999)).json()["ignored"] is True
    assert _post(client, _payload(event="order_created", data_type="orders")).json()["ignored"] is True
    assert db.query(Subscription).count() == 0


def test_malformed_payload_rejected(client):
    raw = b"not json"
    sig = hmac.new(settings.LEMONSQUEEZY_WEBHOOK_SECRET.encode(), raw, hashlib.sha256).hexdigest()
    assert client.post("/api/billing/webhook", content=raw, headers={"X-Signature": sig}).status_code == 401


def test_checkout_creates_session_with_subscriber_reference(client, db, monkeypatch):
    resp = MagicMock(status_code=201)
    resp.json.return_value = {"data": {"attributes": {"url": "https://pay.lemonsqueezy.com/checkout/abc"}}}
    post = MagicMock(return_value=resp)
    monkeypatch.setattr(lemonsqueezy.requests, "post", post)

    r = client.post("/api/billing/checkout", json={"email": "Buyer@Reader.io"})
    assert r.status_code == 200 and r.json()["url"].startswith("https://pay.lemonsqueezy.com/")
    sent = json.loads(post.call_args.kwargs["data"])
    sub = _get(db, "buyer@reader.io")
    assert sent["data"]["attributes"]["checkout_data"]["custom"]["subscriber_id"] == str(sub.id)
    assert sent["data"]["relationships"]["variant"]["data"]["id"] == "5678"
    assert sub.status == SubscriberStatus.PENDING and not sub.is_premium


def test_checkout_errors(client, db, flags, monkeypatch):
    make_subscriber(db, email="paid@reader.io", premium=True)
    assert client.post("/api/billing/checkout", json={"email": "paid@reader.io"}).status_code == 409

    resp = MagicMock(status_code=500, text="oops")
    resp.raise_for_status.side_effect = RuntimeError("500")
    monkeypatch.setattr(lemonsqueezy.requests, "post", MagicMock(return_value=resp))
    assert client.post("/api/billing/checkout", json={"email": "new@reader.io"}).status_code == 502

    flags(billing_enabled=False)
    assert client.post("/api/billing/checkout", json={"email": "new@reader.io"}).status_code == 503


def test_portal_redirect(client, db):
    _post(client, _payload())
    sub = _get(db, "buyer@reader.io")
    r = client.get(f"/api/billing/portal?token={make_manage_token(sub.id)}", follow_redirects=False)
    assert r.headers["location"].startswith("https://store.lemonsqueezy.com/")
    r = client.get("/api/billing/portal?token=forged", follow_redirects=False)
    assert r.headers["location"].endswith("/#pricing")

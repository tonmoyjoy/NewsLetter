from app.core.security import make_confirm_token, make_manage_token
from app.models import Subscriber, SubscriberStatus
from tests.conftest import make_article, make_subscriber


def _sub(db, email):
    db.expire_all()
    return db.query(Subscriber).filter_by(email=email).one_or_none()


def test_subscribe_creates_pending_and_sends_confirmation(client, db, outbox):
    r = client.post(
        "/api/subscribe", json={"email": "New@Reader.io", "full_name": "Rahim", "topics": ["ai", "jobs", "bogus"]}
    )
    assert r.status_code == 202
    sub = _sub(db, "new@reader.io")
    assert sub.status == SubscriberStatus.PENDING
    assert sub.topics == ["AI", "JOBS"]
    assert len(outbox) == 1
    assert "/api/subscribe/confirm?token=" in outbox[0].html


def test_subscribe_cannot_grant_premium(client, db, outbox):
    client.post("/api/subscribe", json={"email": "x@reader.io", "is_premium": True})
    assert _sub(db, "x@reader.io").is_premium is False


def test_subscribe_never_modifies_an_active_subscriber(client, db, outbox):
    make_subscriber(db, email="victim@reader.io", full_name="Victim", topics=["BD"])
    r = client.post("/api/subscribe", json={"email": "victim@reader.io", "full_name": "Attacker", "topics": ["AI"]})
    assert r.status_code == 202
    sub = _sub(db, "victim@reader.io")
    assert (sub.full_name, sub.topics) == ("Victim", ["BD"])
    assert outbox == []


def test_subscribe_response_does_not_reveal_membership(client, db, outbox):
    make_subscriber(db, email="known@reader.io")
    a = client.post("/api/subscribe", json={"email": "known@reader.io"})
    b = client.post("/api/subscribe", json={"email": "unknown@reader.io"})
    assert (a.status_code, a.json()) == (b.status_code, b.json())


def test_confirmation_resend_is_throttled(client, db, outbox):
    client.post("/api/subscribe", json={"email": "t@reader.io"})
    client.post("/api/subscribe", json={"email": "t@reader.io"})
    assert len(outbox) == 1


def test_honeypot_silently_drops_bots(client, db, outbox):
    r = client.post("/api/subscribe", json={"email": "bot@reader.io", "website": "http://spam"})
    assert r.status_code == 202
    assert _sub(db, "bot@reader.io") is None


def test_resubscribe_after_unsubscribe_requires_confirmation(client, db, outbox):
    make_subscriber(db, email="back@reader.io", status=SubscriberStatus.UNSUBSCRIBED)
    client.post("/api/subscribe", json={"email": "back@reader.io"})
    assert _sub(db, "back@reader.io").status == SubscriberStatus.PENDING
    assert len(outbox) == 1


def test_confirm_activates(client, db):
    sub = make_subscriber(db, status=SubscriberStatus.PENDING)
    r = client.get(f"/api/subscribe/confirm?token={make_confirm_token(sub.id)}", follow_redirects=False)
    assert r.status_code == 303 and r.headers["location"].endswith("/confirmed")
    db.refresh(sub)
    assert sub.status == SubscriberStatus.ACTIVE and sub.confirmed_at


def test_confirm_rejects_bad_and_wrong_purpose_tokens(client, db):
    sub = make_subscriber(db, status=SubscriberStatus.PENDING)
    for token in ("garbage-token-value", make_manage_token(sub.id)):
        r = client.get(f"/api/subscribe/confirm?token={token}", follow_redirects=False)
        assert r.headers["location"].endswith("?status=invalid")
    db.refresh(sub)
    assert sub.status == SubscriberStatus.PENDING


def test_unsubscribe_via_page(client, db):
    sub = make_subscriber(db)
    r = client.post("/api/unsubscribe", json={"token": make_manage_token(sub.id)})
    assert r.status_code == 200
    db.refresh(sub)
    assert sub.status == SubscriberStatus.UNSUBSCRIBED and sub.unsubscribed_at


def test_unsubscribe_rejects_forged_token(client):
    assert client.post("/api/unsubscribe", json={"token": "forged-token-12345"}).status_code == 400


def test_one_click_unsubscribe_and_get_is_side_effect_free(client, db):
    sub = make_subscriber(db)
    token = make_manage_token(sub.id)
    r = client.get(f"/u/{token}", follow_redirects=False)
    assert r.status_code == 303 and "/unsubscribe?token=" in r.headers["location"]
    db.refresh(sub)
    assert sub.status == SubscriberStatus.ACTIVE  # link scanners can't unsubscribe people
    assert client.post(f"/u/{token}", data={"List-Unsubscribe": "One-Click"}).status_code == 200
    db.refresh(sub)
    assert sub.status == SubscriberStatus.UNSUBSCRIBED
    assert client.post("/u/forged-token-xyz").status_code == 400


def test_preferences_roundtrip(client, db):
    sub = make_subscriber(db, topics=["AI"])
    token = make_manage_token(sub.id)
    assert client.get(f"/api/preferences?token={token}").json()["topics"] == ["AI"]
    r = client.put("/api/preferences", json={"token": token, "topics": ["bd", "JOBS", "nope"]})
    assert r.json()["topics"] == ["BD", "JOBS"]
    assert client.get("/api/preferences?token=forged-token-zzz").status_code == 400
    assert client.put("/api/preferences", json={"token": "forged-token-zzz", "topics": []}).status_code == 400


def test_public_config_and_latest_expose_no_urls(client, db):
    make_article(db, title="Public headline one")
    cfg = client.get("/api/public/config").json()
    assert cfg["billing_enabled"] is True and "AI" in cfg["topics"]
    latest = client.get("/api/public/latest").json()
    assert latest and "url" not in latest[0] and "summary" not in latest[0]


def test_unknown_routes_from_old_api_are_gone(client):
    assert client.get("/api/subscribers").status_code == 404
    assert client.post("/api/bootstrap").status_code == 404
    assert client.get("/t/click?url=https://evil.test").status_code == 404

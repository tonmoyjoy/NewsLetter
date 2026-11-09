from app.models import Delivery, DeliveryStatus
from app.services import rss
from tests.conftest import make_article, make_subscriber


def _stories(db, n=6):
    return [make_article(db) for _ in range(n)]


def test_issue_workflow_build_preview_test_send(admin_client, db, outbox):
    _stories(db)
    make_subscriber(db)
    r = admin_client.post("/api/admin/issues", json={"edition": "free_weekly"})
    assert r.status_code == 201
    issue_id = r.json()["id"]

    preview = admin_client.get(f"/api/admin/issues/{issue_id}/preview")
    assert preview.status_code == 200 and "script-src 'none'" in preview.headers["content-security-policy"]
    assert "Weekly Digest" in preview.text

    r = admin_client.post(f"/api/admin/issues/{issue_id}/test", json={"email": "me@team.io"})
    assert r.status_code == 200 and outbox[-1].subject.startswith("[TEST]")

    r = admin_client.post(f"/api/admin/issues/{issue_id}/send")
    assert r.status_code == 200 and "Queued 1" in r.json()["message"]
    assert db.query(Delivery).filter_by(status=DeliveryStatus.PENDING).count() == 1

    listing = admin_client.get("/api/admin/issues").json()
    assert listing[0]["id"] == issue_id and listing[0]["status"] == "sending"


def test_issue_errors(admin_client, db):
    assert admin_client.post("/api/admin/issues", json={"edition": "free_weekly"}).status_code == 409
    assert admin_client.post("/api/admin/issues", json={"edition": "bogus"}).status_code == 400
    assert admin_client.get("/api/admin/issues/999/preview").status_code == 404


def test_sent_issue_cannot_be_resent(admin_client, db):
    _stories(db)
    issue_id = admin_client.post("/api/admin/issues", json={"edition": "free_weekly"}).json()["id"]
    admin_client.post(f"/api/admin/issues/{issue_id}/send")
    from app.services.delivery import process_queue

    process_queue(db, rate_per_second=0)
    assert admin_client.post(f"/api/admin/issues/{issue_id}/send").status_code == 409


def test_subscribers_and_articles_are_paginated(admin_client, db):
    for i in range(5):
        make_subscriber(db, email=f"p{i}@page.io")
    page = admin_client.get("/api/admin/subscribers?page=2&page_size=2").json()
    assert page["total"] == 5 and len(page["items"]) == 2 and page["page"] == 2
    assert admin_client.get("/api/admin/subscribers?q=p3").json()["total"] == 1
    assert admin_client.get("/api/admin/subscribers?status=pending").json()["total"] == 0

    _stories(db, 3)
    arts = admin_client.get("/api/admin/articles?page_size=2&category=ai").json()
    assert arts["total"] == 3 and len(arts["items"]) == 2


def test_analytics(admin_client, db):
    make_subscriber(db, premium=True)
    make_subscriber(db)
    data = admin_client.get("/api/admin/analytics").json()
    assert data["subscribers"]["active"] == 2 and data["subscribers"]["premium"] == 1
    assert data["revenue"]["mrr_usd"] == 5.0
    assert data["email_30d"]["open_rate"] == 0.0


def test_pipeline_run(admin_client, db, monkeypatch):
    monkeypatch.setattr(rss, "fetch_all", lambda: ([], {}))
    r = admin_client.post("/api/admin/pipeline/run")
    assert r.status_code == 200 and r.json()["ingest"]["fetched"] == 0


def test_me_reports_integrations(admin_client):
    me = admin_client.get("/api/admin/me").json()
    assert me["integrations"] == {"gemini": False, "email": False, "billing": True}
    assert {e["key"] for e in me["editions"]} == {"premium_daily", "free_weekly"}

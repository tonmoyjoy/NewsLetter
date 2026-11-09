from datetime import date

from app.core.security import make_manage_token, make_tracking_token
from app.models import Delivery, DeliveryStatus, Newsletter
from tests.conftest import make_article, make_subscriber


def _delivery(db, article_ids):
    sub = make_subscriber(db)
    issue = Newsletter(
        edition="free_weekly", issue_date=date.today(), title="T", subject="S", intro="I", article_ids=article_ids
    )
    db.add(issue)
    db.commit()
    d = Delivery(newsletter_id=issue.id, subscriber_id=sub.id, status=DeliveryStatus.SENT)
    db.add(d)
    db.commit()
    return d


def test_click_redirects_only_to_issue_articles(client, db):
    inside = make_article(db, url="https://good.test/a")
    outside = make_article(db, url="https://elsewhere.test/b")
    d = _delivery(db, [inside.id])
    token = make_tracking_token(d.id)

    r = client.get(f"/t/c/{token}/{inside.id}", follow_redirects=False)
    assert r.status_code == 302 and r.headers["location"] == "https://good.test/a"
    assert client.get(f"/t/c/{token}/{outside.id}", follow_redirects=False).status_code == 404

    db.refresh(d)
    assert d.click_count == 1 and d.clicked_at and d.opened_at


def test_click_rejects_forged_or_cross_purpose_tokens(client, db):
    a = make_article(db)
    d = _delivery(db, [a.id])
    for token in ("forged", make_manage_token(d.id)):
        assert client.get(f"/t/c/{token}/{a.id}", follow_redirects=False).status_code == 404


def test_click_refuses_non_http_article_urls(client, db):
    a = make_article(db, url="javascript:alert(1)")
    d = _delivery(db, [a.id])
    assert client.get(f"/t/c/{make_tracking_token(d.id)}/{a.id}", follow_redirects=False).status_code == 404


def test_open_pixel_counts_signed_tokens_only(client, db):
    d = _delivery(db, [])
    r = client.get(f"/t/o/{make_tracking_token(d.id)}.png")
    assert r.status_code == 200 and r.headers["content-type"] == "image/gif"
    assert "no-store" in r.headers["cache-control"]
    db.refresh(d)
    assert d.open_count == 1 and d.opened_at

    assert client.get("/t/o/forged.png").status_code == 200  # still a pixel, but…
    db.refresh(d)
    assert d.open_count == 1  # …nothing recorded

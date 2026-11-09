import os
import tempfile
from datetime import timedelta

import bcrypt

# Configure the app BEFORE anything imports app.core.config.
_tmp = tempfile.mkdtemp(prefix="ss-tests-")
ADMIN_EMAIL = "admin@signalstack.io"
ADMIN_PASSWORD = "correct horse battery staple"
os.environ.update(
    {
        "ENV": "test",
        # CI also runs the suite against Postgres by setting TEST_DATABASE_URL.
        "DATABASE_URL": os.environ.get("TEST_DATABASE_URL", f"sqlite:///{_tmp}/test.db"),
        "SECRET_KEY": "t" * 48,
        "PUBLIC_BASE_URL": "http://testserver",
        "ADMIN_EMAIL": ADMIN_EMAIL,
        "ADMIN_PASSWORD_HASH": bcrypt.hashpw(ADMIN_PASSWORD.encode(), bcrypt.gensalt(4)).decode(),
        "GEMINI_API_KEY": "",
        "RESEND_API_KEY": "",
        "LEMONSQUEEZY_API_KEY": "lsk_" + "a1b2c3d4" * 4,
        "LEMONSQUEEZY_STORE_ID": "1234",
        "LEMONSQUEEZY_VARIANT_ID": "5678",
        "LEMONSQUEEZY_WEBHOOK_SECRET": "whsec-unit-tests",
        "COMPANY_ADDRESS": "House 1, Road 2, Dhaka 1207, Bangladesh",
        "SUPPORT_EMAIL": "hello@signalstack.io",
    }
)

import pytest  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402

from app.core.config import settings  # noqa: E402
from app.db import Base, SessionLocal, engine, utcnow  # noqa: E402
from app.main import app  # noqa: E402
from app.models import Article, Subscriber, SubscriberStatus  # noqa: E402
from app.services import llm, mailer  # noqa: E402
from app.services.text import fingerprint, normalize_title, normalize_url  # noqa: E402


@pytest.fixture(autouse=True)
def _fresh_db():
    Base.metadata.drop_all(engine)
    Base.metadata.create_all(engine)
    llm.breaker.record(True)  # reset circuit breaker between tests
    yield


@pytest.fixture
def db():
    with SessionLocal() as session:
        yield session


@pytest.fixture
def client():
    with TestClient(app) as c:
        yield c


@pytest.fixture
def admin_client(client):
    r = client.post("/api/admin/login", json={"email": ADMIN_EMAIL, "password": ADMIN_PASSWORD})
    assert r.status_code == 200
    client.headers["Origin"] = "http://testserver"
    return client


@pytest.fixture
def flags(monkeypatch):
    """Toggle cached settings flags: flags(gemini_enabled=True, email_enabled=False)."""

    def _set(**values):
        for k, v in values.items():
            monkeypatch.setitem(settings.__dict__, k, v)

    return _set


@pytest.fixture
def outbox(monkeypatch):
    """Captures every email instead of sending it."""
    sent: list[mailer.OutgoingEmail] = []

    def fake_send(email):
        sent.append(email)
        return f"msg-{len(sent)}"

    monkeypatch.setattr(mailer, "send", fake_send)
    return sent


_counter = {"n": 0}


def make_article(db, **kw) -> Article:
    _counter["n"] += 1
    n = _counter["n"]
    title = kw.pop("title", f"Story number {n} about something unique {n * 7919}")
    url = kw.pop("url", f"https://news.test/story-{n}")
    defaults = {
        "title": title,
        "url": url,
        "url_fingerprint": fingerprint(normalize_url(url)),
        "title_fingerprint": fingerprint(normalize_title(title)),
        "source_name": "Test Wire",
        "category": "AI",
        "content": "Body text",
        "headline": title,
        "summary": f"Summary for {title}",
        "insight": f"Insight for {title}",
        "base_score": 5.0,
        "score": 5.0 + n % 3,
        "processed_at": utcnow(),
        "created_at": utcnow() - timedelta(hours=1),
    }
    defaults.update(kw)
    a = Article(**defaults)
    db.add(a)
    db.commit()
    return a


def make_subscriber(db, email=None, status=SubscriberStatus.ACTIVE, premium=False, **kw) -> Subscriber:
    _counter["n"] += 1
    s = Subscriber(
        email=email or f"reader{_counter['n']}@mail.io",
        status=status,
        is_premium=premium,
        topics=kw.pop("topics", ["AI", "GLOBAL", "BD"]),
        **kw,
    )
    db.add(s)
    db.commit()
    return s

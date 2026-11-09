"""Mailer, config guards, migrations and scheduler wiring."""

from unittest.mock import MagicMock

import pytest
import requests
from alembic import command
from alembic.config import Config

from app.core.config import Settings
from app.services import mailer


def _email():
    return mailer.OutgoingEmail(
        to="a@b.io", subject="S", html="<p>h</p>", text="t", headers={"X": "1"}, idempotency_key="delivery-7"
    )


def test_mailer_dry_run_without_key():
    assert mailer.send(_email()).startswith("dry-run:")


@pytest.mark.parametrize(
    ("status", "exc"),
    [(429, mailer.RetryableSendError), (503, mailer.RetryableSendError), (422, mailer.PermanentSendError)],
)
def test_mailer_classifies_errors(flags, monkeypatch, status, exc):
    flags(email_enabled=True)
    monkeypatch.setattr(mailer.requests, "post", MagicMock(return_value=MagicMock(status_code=status, text="err")))
    with pytest.raises(exc):
        mailer.send(_email())


def test_mailer_network_error_is_retryable(flags, monkeypatch):
    flags(email_enabled=True)
    monkeypatch.setattr(mailer.requests, "post", MagicMock(side_effect=requests.ConnectionError("reset")))
    with pytest.raises(mailer.RetryableSendError):
        mailer.send(_email())


def test_mailer_success_sends_idempotency_key(flags, monkeypatch):
    flags(email_enabled=True)
    resp = MagicMock(status_code=200)
    resp.json.return_value = {"id": "re_123"}
    post = MagicMock(return_value=resp)
    monkeypatch.setattr(mailer.requests, "post", post)
    assert mailer.send(_email()) == "re_123"
    assert post.call_args.kwargs["headers"]["Idempotency-Key"] == "delivery-7"
    assert post.call_args.kwargs["json"]["headers"] == {"X": "1"}
    assert post.call_args.kwargs["timeout"]


def test_production_config_guards():
    with pytest.raises(ValueError, match="SECRET_KEY"):
        Settings(ENV="production", SECRET_KEY="short", _env_file=None)
    with pytest.raises(ValueError, match="https"):
        Settings(ENV="production", PUBLIC_BASE_URL="http://plain.site", _env_file=None)
    staging = Settings(ENV="production", PUBLIC_BASE_URL="http://203.0.113.7", ALLOW_INSECURE_HTTP=True, _env_file=None)
    assert not staging.cookie_secure
    ok = Settings(
        ENV="production",
        SECRET_KEY="x" * 40,
        ADMIN_EMAIL="a@b.io",
        ADMIN_PASSWORD_HASH="$2b$12$abcdefghijklmnopqrstuv",
        PUBLIC_BASE_URL="https://news.site.test/",
        COMPANY_ADDRESS="Dhaka",
        _env_file=None,
    )
    assert ok.cookie_secure and ok.PUBLIC_BASE_URL == "https://news.site.test"


def test_placeholder_keys_disable_integrations():
    s = Settings(
        GEMINI_API_KEY="your_gemini_api_key_here",
        RESEND_API_KEY="re_your_key_here",
        LEMONSQUEEZY_API_KEY="your_lemonsqueezy_api_key",
        _env_file=None,
    )
    assert not s.gemini_enabled and not s.email_enabled and not s.billing_enabled


def test_migrations_apply_cleanly_and_match_models(tmp_path):
    cfg = Config("alembic.ini")
    cfg.attributes["skip_logging"] = True
    cfg.set_main_option("sqlalchemy.url", f"sqlite:///{tmp_path}/m.db")
    command.upgrade(cfg, "head")
    command.check(cfg)  # raises if models drifted from migrations
    command.downgrade(cfg, "base")


def test_scheduler_registers_jobs():
    from app.scheduler import build_scheduler

    jobs = {j.id for j in build_scheduler().get_jobs()}
    assert jobs == {"ingest", "premium_daily", "free_weekly", "entitlements"}


def test_scheduler_issue_job_skips_without_content(db, caplog):
    from app import scheduler
    from app.services import rss

    rss_fetch = rss.fetch_all
    try:
        rss.fetch_all = lambda: ([], {})
        scheduler.job_issue("premium_daily")
    finally:
        rss.fetch_all = rss_fetch
    assert "Skipping premium_daily" in caplog.text

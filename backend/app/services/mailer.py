"""Resend client. Distinguishes retryable from permanent failures so the worker can back off
correctly, and sends an Idempotency-Key so a retried delivery is never sent twice."""

from __future__ import annotations

import logging
import uuid
from dataclasses import dataclass, field

import requests

from app.core.config import settings

log = logging.getLogger(__name__)

RESEND_URL = "https://api.resend.com/emails"


class RetryableSendError(Exception):
    pass


class PermanentSendError(Exception):
    pass


@dataclass
class OutgoingEmail:
    to: str
    subject: str
    html: str
    text: str
    headers: dict[str, str] = field(default_factory=dict)
    tags: dict[str, str] = field(default_factory=dict)
    idempotency_key: str | None = None


def send(email: OutgoingEmail) -> str:
    """Returns the provider message id. In dry-run mode (no key) logs and returns 'dry-run:…'."""
    if not settings.email_enabled:
        log.info("[dry-run] email to=%s subject=%r", email.to, email.subject)
        return f"dry-run:{uuid.uuid4().hex[:12]}"

    payload: dict = {
        "from": settings.EMAIL_FROM,
        "to": [email.to],
        "subject": email.subject,
        "html": email.html,
        "text": email.text,
        "headers": email.headers,
        "tags": [{"name": k, "value": v} for k, v in email.tags.items()],
    }
    if settings.EMAIL_REPLY_TO:
        payload["reply_to"] = settings.EMAIL_REPLY_TO
    req_headers = {"Authorization": f"Bearer {settings.RESEND_API_KEY}"}
    if email.idempotency_key:
        req_headers["Idempotency-Key"] = email.idempotency_key

    try:
        resp = requests.post(RESEND_URL, json=payload, headers=req_headers, timeout=(5, 20))
    except requests.RequestException as exc:
        raise RetryableSendError(f"network: {exc}") from exc

    if resp.status_code == 429 or resp.status_code >= 500:
        raise RetryableSendError(f"{resp.status_code}: {resp.text[:300]}")
    if resp.status_code >= 400:
        raise PermanentSendError(f"{resp.status_code}: {resp.text[:300]}")
    return str(resp.json().get("id", ""))

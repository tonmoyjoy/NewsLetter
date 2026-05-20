from __future__ import annotations

import json
import requests
from app.core.config import settings

def send_email(to_email: str, subject: str, html: str, text: str = "") -> dict:
    if not settings.RESEND_API_KEY:
        return {
            "ok": True,
            "mode": "dry-run",
            "to": to_email,
            "subject": subject,
            "message": "RESEND_API_KEY missing; email not sent."
        }

    payload = {
        "from": settings.EMAIL_FROM,
        "to": [to_email],
        "subject": subject,
        "html": html,
        "text": text or None,
    }
    response = requests.post(
        "https://api.resend.com/emails",
        headers={
            "Authorization": f"Bearer {settings.RESEND_API_KEY}",
            "Content-Type": "application/json",
        },
        data=json.dumps(payload),
        timeout=30,
    )
    response.raise_for_status()
    return response.json()

from __future__ import annotations

import stripe
from app.core.config import settings

if settings.STRIPE_SECRET_KEY:
    stripe.api_key = settings.STRIPE_SECRET_KEY

def create_checkout_session(email: str, success_url: str, cancel_url: str):
    if not settings.STRIPE_SECRET_KEY or not settings.STRIPE_PRICE_ID:
        return {
            "ok": False,
            "error": "Stripe is not configured. Set STRIPE_SECRET_KEY and STRIPE_PRICE_ID."
        }

    session = stripe.checkout.Session.create(
        mode="subscription",
        customer_email=email,
        line_items=[{"price": settings.STRIPE_PRICE_ID, "quantity": 1}],
        success_url=success_url,
        cancel_url=cancel_url,
        metadata={"email": email},
    )
    return {"ok": True, "url": session.url, "id": session.id}

def verify_webhook_event(payload: bytes, sig_header: str):
    if not settings.STRIPE_SECRET_KEY or not settings.STRIPE_WEBHOOK_SECRET:
        raise RuntimeError("Stripe webhook is not configured.")
    return stripe.Webhook.construct_event(
        payload=payload,
        sig_header=sig_header,
        secret=settings.STRIPE_WEBHOOK_SECRET,
    )

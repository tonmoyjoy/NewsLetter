from __future__ import annotations

import logging

from fastapi import APIRouter, Depends, HTTPException, Request
from fastapi.responses import RedirectResponse
from sqlalchemy.orm import Session

from app.billing import service
from app.billing.base import BillingNotConfigured, InvalidWebhook
from app.core.config import settings
from app.core.ratelimit import limiter
from app.core.security import read_manage_token
from app.db import get_db, utcnow
from app.schemas import CheckoutIn, CheckoutOut
from app.services import subscribers

log = logging.getLogger(__name__)
router = APIRouter(prefix="/api/billing", tags=["billing"])


@router.post("/checkout", response_model=CheckoutOut)
@limiter.limit(settings.RATE_LIMIT_CHECKOUT)
def checkout(request: Request, payload: CheckoutIn, db: Session = Depends(get_db)):
    if not settings.billing_enabled:
        raise HTTPException(503, "Payments are not available yet.")
    sub = subscribers.get_or_create_pending(db, payload.email, source="checkout")
    db.commit()
    if sub.is_premium:
        raise HTTPException(409, "This email already has Premium. Use 'Manage subscription' in any issue.")
    try:
        url = service.get_provider().create_checkout(
            subscriber_id=sub.id, email=sub.email, redirect_url=f"{settings.PUBLIC_BASE_URL}/premium/success"
        )
    except BillingNotConfigured as exc:
        raise HTTPException(503, "Payments are not available yet.") from exc
    except Exception as exc:
        log.exception("Checkout creation failed")
        raise HTTPException(502, "Could not start checkout. Please try again.") from exc
    return CheckoutOut(url=url)


@router.post("/webhook", include_in_schema=False)
async def webhook(request: Request, db: Session = Depends(get_db)):
    raw = await request.body()
    provider = service.get_provider()
    headers = {k.lower(): v for k, v in request.headers.items()}
    try:
        event = provider.parse_webhook(raw, headers)
    except InvalidWebhook as exc:
        # Non-2xx: the provider flags the delivery as failed and retries it.
        raise HTTPException(401, "Invalid signature") from exc
    except BillingNotConfigured as exc:
        raise HTTPException(503, "Billing not configured") from exc

    if event is None:
        return {"ok": True, "ignored": True}

    record = service.record_webhook(db, provider.name, raw, event.event_name)
    if record is None:
        return {"ok": True, "duplicate": True}
    try:
        service.apply_subscription_event(db, provider.name, event)
    except Exception as exc:
        db.rollback()
        record.error = repr(exc)[:2000]
        db.commit()
        log.exception("Webhook processing failed")
        raise HTTPException(500, "Processing failed; please retry") from exc
    record.processed_at = utcnow()
    db.commit()
    return {"ok": True}


@router.get("/portal", include_in_schema=False)
def portal(token: str, db: Session = Depends(get_db)):
    sub_id = read_manage_token(token)
    url = service.portal_url(db, sub_id) if sub_id else None
    if not url:
        return RedirectResponse(f"{settings.PUBLIC_BASE_URL}/#pricing", status_code=303)
    return RedirectResponse(url, status_code=303)

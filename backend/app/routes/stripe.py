from fastapi import APIRouter, Depends, Header, Request
from sqlalchemy.orm import Session
from pydantic import EmailStr
import json

from app.db import get_db
from app.schemas import StripeCheckoutRequest
from app.services.stripe_service import create_checkout_session, verify_webhook_event
from app.services.pipeline import apply_stripe_subscription
from app.models.subscriber import Subscriber

router = APIRouter(prefix="/api/stripe", tags=["stripe"])

@router.post("/create-checkout-session")
def create_checkout(payload: StripeCheckoutRequest):
    success_url = payload.success_url or "http://localhost:3000/success"
    cancel_url = payload.cancel_url or "http://localhost:3000/cancel"
    return create_checkout_session(payload.email, success_url, cancel_url)

@router.post("/webhook")
async def stripe_webhook(request: Request, stripe_signature: str = Header(default=""), db: Session = Depends(get_db)):
    payload = await request.body()
    try:
        event = verify_webhook_event(payload, stripe_signature)
    except Exception as exc:
        return {"ok": False, "error": str(exc)}

    event_type = event["type"]
    obj = event["data"]["object"]

    if event_type in {"customer.subscription.created", "customer.subscription.updated", "customer.subscription.deleted"}:
        customer_id = obj.get("customer")
        subscription_id = obj.get("id")
        status = obj.get("status", "inactive")
        email = obj.get("metadata", {}).get("email")
        if not email and obj.get("customer_email"):
            email = obj["customer_email"]

        if email:
            apply_stripe_subscription(db, email=email, customer_id=customer_id, subscription_id=subscription_id, status=status)
            subscriber = db.query(Subscriber).filter(Subscriber.email == email).first()
            if subscriber:
                subscriber.is_premium = status in {"active", "trialing"}
                db.commit()

    return {"ok": True}

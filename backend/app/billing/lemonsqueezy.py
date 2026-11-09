"""Lemon Squeezy (merchant of record: handles global VAT/sales tax; pays out to Bangladeshi banks)."""

from __future__ import annotations

import hashlib
import hmac
import json
import logging
from datetime import datetime

import requests

from app.billing.base import BillingNotConfigured, InvalidWebhook, SubscriptionEvent
from app.core.config import settings

log = logging.getLogger(__name__)

API = "https://api.lemonsqueezy.com/v1"
_JSONAPI = "application/vnd.api+json"


def _parse_dt(value: str | None) -> datetime | None:
    if not value:
        return None
    try:
        return datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError:
        return None


class LemonSqueezy:
    name = "lemonsqueezy"

    def create_checkout(self, *, subscriber_id: int, email: str, redirect_url: str) -> str:
        if not settings.billing_enabled:
            raise BillingNotConfigured("Lemon Squeezy is not configured")
        body = {
            "data": {
                "type": "checkouts",
                "attributes": {
                    "checkout_data": {"email": email, "custom": {"subscriber_id": str(subscriber_id)}},
                    "product_options": {
                        "redirect_url": redirect_url,
                        "enabled_variants": [int(settings.LEMONSQUEEZY_VARIANT_ID)],
                    },
                    "checkout_options": {"embed": False},
                },
                "relationships": {
                    "store": {"data": {"type": "stores", "id": settings.LEMONSQUEEZY_STORE_ID}},
                    "variant": {"data": {"type": "variants", "id": settings.LEMONSQUEEZY_VARIANT_ID}},
                },
            }
        }
        resp = requests.post(
            f"{API}/checkouts",
            data=json.dumps(body),
            headers={
                "Accept": _JSONAPI,
                "Content-Type": _JSONAPI,
                "Authorization": f"Bearer {settings.LEMONSQUEEZY_API_KEY}",
            },
            timeout=(5, 20),
        )
        if resp.status_code != 201:
            log.error("Lemon Squeezy checkout failed: %s %s", resp.status_code, resp.text[:500])
            resp.raise_for_status()
            raise RuntimeError(f"Unexpected status {resp.status_code}")
        return resp.json()["data"]["attributes"]["url"]

    def verify(self, raw_body: bytes, signature: str | None) -> None:
        secret = settings.LEMONSQUEEZY_WEBHOOK_SECRET
        if not secret:
            raise BillingNotConfigured("Webhook secret not configured")
        expected = hmac.new(secret.encode(), raw_body, hashlib.sha256).hexdigest()
        if not signature or not hmac.compare_digest(expected, signature.strip()):
            raise InvalidWebhook("Bad signature")

    def parse_webhook(self, raw_body: bytes, headers: dict[str, str]) -> SubscriptionEvent | None:
        self.verify(raw_body, headers.get("x-signature"))
        try:
            payload = json.loads(raw_body)
            meta = payload["meta"]
            data = payload["data"]
        except (ValueError, KeyError, TypeError) as exc:
            raise InvalidWebhook("Malformed payload") from exc

        event_name = meta.get("event_name") or headers.get("x-event-name", "")
        if not event_name.startswith("subscription_") or data.get("type") != "subscriptions":
            return None  # orders, license keys, subscription_invoices... not needed for access

        attrs = data.get("attributes") or {}
        if settings.LEMONSQUEEZY_STORE_ID and str(attrs.get("store_id")) != settings.LEMONSQUEEZY_STORE_ID:
            log.warning("Ignoring webhook for foreign store %s", attrs.get("store_id"))
            return None

        custom = meta.get("custom_data") or {}
        try:
            subscriber_id = int(custom.get("subscriber_id")) if custom.get("subscriber_id") else None
        except (TypeError, ValueError):
            subscriber_id = None

        return SubscriptionEvent(
            event_name=event_name,
            provider_subscription_id=str(data["id"]),
            status=str(attrs.get("status", "expired")),
            email=(attrs.get("user_email") or "").strip().lower() or None,
            subscriber_id=subscriber_id,
            customer_id=str(attrs["customer_id"]) if attrs.get("customer_id") else None,
            variant_id=str(attrs["variant_id"]) if attrs.get("variant_id") else None,
            renews_at=_parse_dt(attrs.get("renews_at")),
            ends_at=_parse_dt(attrs.get("ends_at")),
            customer_portal_url=(attrs.get("urls") or {}).get("customer_portal"),
        )

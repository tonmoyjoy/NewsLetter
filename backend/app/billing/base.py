"""Billing provider contract. Implement this to add Paddle, Polar, etc."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from typing import Protocol


class BillingNotConfigured(Exception):
    pass


class InvalidWebhook(Exception):
    pass


@dataclass
class SubscriptionEvent:
    """Provider-neutral view of a subscription webhook."""

    event_name: str
    provider_subscription_id: str
    status: str  # normalised: active | on_trial | past_due | paused | unpaid | cancelled | expired
    email: str | None
    subscriber_id: int | None  # from checkout custom data
    customer_id: str | None
    variant_id: str | None
    renews_at: datetime | None
    ends_at: datetime | None
    customer_portal_url: str | None


class BillingProvider(Protocol):
    name: str

    def create_checkout(self, *, subscriber_id: int, email: str, redirect_url: str) -> str:
        """Returns a hosted checkout URL."""
        ...

    def parse_webhook(self, raw_body: bytes, headers: dict[str, str]) -> SubscriptionEvent | None:
        """Verifies the signature (raises InvalidWebhook) and returns a subscription event,
        or None for event types we don't act on."""
        ...

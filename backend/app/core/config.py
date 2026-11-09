"""Application settings, loaded from environment variables (and `.env` in development)."""

from __future__ import annotations

from functools import cached_property

from pydantic import field_validator, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

# Values copied from `.env.example` that must never count as "configured".
_PLACEHOLDER_MARKERS = ("your_", "changeme", "change-me", "replace", "xxx", "example", "placeholder")

DEV_SECRET = "dev-insecure-secret-change-me"  # noqa: S105 - refused in production


def is_configured(value: str | None, min_length: int = 8) -> bool:
    """True only for a real-looking secret: not empty, not a placeholder, not too short."""
    if not value:
        return False
    v = value.strip()
    if len(v) < min_length:
        return False
    lowered = v.lower()
    return not any(marker in lowered for marker in _PLACEHOLDER_MARKERS)


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    # --- Core -------------------------------------------------------------
    ENV: str = "development"  # development | test | production
    SITE_NAME: str = "SignalStack"
    SITE_TAGLINE: str = "The AI, tech and Bangladesh news that matters, minus the noise."
    # Public origin readers hit (Caddy serves frontend + API on it). In dev: the Next.js dev server.
    PUBLIC_BASE_URL: str = "http://localhost:3000"
    # Staging escape hatch: run production over plain HTTP (e.g. by server IP) before you own a
    # domain. Admin cookies then travel unencrypted, so turn this off as soon as HTTPS works.
    ALLOW_INSECURE_HTTP: bool = False
    DATABASE_URL: str = "sqlite:///./newsletter.db"
    SECRET_KEY: str = DEV_SECRET
    TIMEZONE: str = "Asia/Dhaka"
    LOG_LEVEL: str = "INFO"
    LOG_FORMAT: str = "text"  # text | json
    SENTRY_DSN: str = ""

    # --- Admin --------------------------------------------------------------
    ADMIN_EMAIL: str = ""
    ADMIN_PASSWORD_HASH: str = ""  # bcrypt hash, generate with `python -m app.cli hash-password`
    ADMIN_SESSION_HOURS: int = 12

    # --- Legal / sender identity (required by CAN-SPAM / GDPR) ---------------
    COMPANY_NAME: str = "Trivora Dev"
    COMPANY_ADDRESS: str = ""  # physical mailing address shown in every email footer
    SUPPORT_EMAIL: str = ""

    # --- Gemini ---------------------------------------------------------------
    GEMINI_API_KEY: str = ""
    GEMINI_MODEL: str = "gemini-2.5-flash"
    GEMINI_EMBEDDING_MODEL: str = "gemini-embedding-001"
    GEMINI_EMBEDDING_DIM: int = 768
    GEMINI_TIMEOUT_SECONDS: float = 30.0

    # --- Email (Resend) -------------------------------------------------------
    RESEND_API_KEY: str = ""
    EMAIL_FROM: str = "SignalStack <newsletter@yourdomain.com>"
    EMAIL_REPLY_TO: str = ""
    SEND_RATE_PER_SECOND: float = 2.0  # Resend's default API limit
    SEND_MAX_ATTEMPTS: int = 5

    # --- Billing (Lemon Squeezy) ----------------------------------------------
    LEMONSQUEEZY_API_KEY: str = ""
    LEMONSQUEEZY_STORE_ID: str = ""
    LEMONSQUEEZY_VARIANT_ID: str = ""
    LEMONSQUEEZY_WEBHOOK_SECRET: str = ""
    PREMIUM_PRICE_LABEL: str = "$5 / month"
    PREMIUM_PRICE_MONTHLY_USD: float = 5.0

    # --- Monetisation: sponsor slot in the free edition ------------------------
    SPONSOR_NAME: str = ""
    SPONSOR_TEXT: str = ""
    SPONSOR_URL: str = ""

    # --- Scheduling -------------------------------------------------------------
    AUTO_SEND: bool = True  # False = scheduler builds drafts only; admin reviews and sends
    INGEST_EVERY_HOURS: int = 3
    PREMIUM_DAILY_HOUR: int = 7
    FREE_WEEKLY_DAY: str = "fri"
    FREE_WEEKLY_HOUR: int = 8

    # --- Rate limits (slowapi syntax) --------------------------------------------
    RATE_LIMIT_SUBSCRIBE: str = "5/minute"
    RATE_LIMIT_LOGIN: str = "5/minute"
    RATE_LIMIT_CHECKOUT: str = "10/minute"

    @field_validator("PUBLIC_BASE_URL")
    @classmethod
    def _strip_slash(cls, v: str) -> str:
        return v.rstrip("/")

    @model_validator(mode="after")
    def _production_guards(self) -> Settings:
        if self.ENV == "production":
            problems = []
            if self.SECRET_KEY == DEV_SECRET or len(self.SECRET_KEY) < 32:
                problems.append("SECRET_KEY must be a random string of 32+ chars")
            if not self.ADMIN_EMAIL or not self.ADMIN_PASSWORD_HASH.startswith("$2"):
                problems.append("ADMIN_EMAIL and a bcrypt ADMIN_PASSWORD_HASH are required")
            if not self.PUBLIC_BASE_URL.startswith("https://") and not self.ALLOW_INSECURE_HTTP:
                problems.append("PUBLIC_BASE_URL must be https (or set ALLOW_INSECURE_HTTP=true for staging)")
            if not self.COMPANY_ADDRESS:
                problems.append("COMPANY_ADDRESS is legally required in commercial email")
            if problems:
                raise ValueError("Invalid production config: " + "; ".join(problems))
        return self

    # --- Derived flags ------------------------------------------------------------
    @cached_property
    def gemini_enabled(self) -> bool:
        return is_configured(self.GEMINI_API_KEY, min_length=20)

    @cached_property
    def email_enabled(self) -> bool:
        return is_configured(self.RESEND_API_KEY, min_length=10) and self.RESEND_API_KEY.startswith("re_")

    @cached_property
    def billing_enabled(self) -> bool:
        return (
            is_configured(self.LEMONSQUEEZY_API_KEY, min_length=20)
            and self.LEMONSQUEEZY_STORE_ID.isdigit()
            and self.LEMONSQUEEZY_VARIANT_ID.isdigit()
            and is_configured(self.LEMONSQUEEZY_WEBHOOK_SECRET, min_length=6)
        )

    @property
    def cookie_secure(self) -> bool:
        return self.PUBLIC_BASE_URL.startswith("https://")

    @property
    def is_production(self) -> bool:
        return self.ENV == "production"


settings = Settings()

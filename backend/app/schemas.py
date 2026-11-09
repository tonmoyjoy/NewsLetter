from __future__ import annotations

from datetime import date, datetime

from pydantic import BaseModel, ConfigDict, EmailStr, Field


class SubscribeIn(BaseModel):
    email: EmailStr
    full_name: str | None = Field(default=None, max_length=200)
    topics: list[str] = Field(default_factory=list, max_length=10)
    # Honeypot: real users never see or fill this field.
    website: str | None = Field(default=None, max_length=200)


class MessageOut(BaseModel):
    message: str


class TokenIn(BaseModel):
    token: str = Field(min_length=10, max_length=500)


class PreferencesIn(TokenIn):
    topics: list[str] = Field(max_length=10)


class PreferencesOut(BaseModel):
    email: str
    topics: list[str]
    is_premium: bool


class CheckoutIn(BaseModel):
    email: EmailStr


class CheckoutOut(BaseModel):
    url: str


class LoginIn(BaseModel):
    email: EmailStr
    password: str = Field(min_length=1, max_length=200)


class PublicConfigOut(BaseModel):
    site_name: str
    tagline: str
    premium_price_label: str
    billing_enabled: bool
    topics: list[str]


class PublicArticleOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    headline: str | None
    title: str
    category: str
    source_name: str


class ArticleOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    title: str
    headline: str | None
    url: str
    source_name: str
    category: str
    summary: str | None
    insight: str | None
    score: float
    cluster_id: int | None
    ai_generated: bool
    published_at: datetime | None
    created_at: datetime


class SubscriberOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    email: str
    full_name: str | None
    topics: list[str]
    status: str
    is_premium: bool
    source: str
    created_at: datetime


class IssueOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    edition: str
    issue_date: date
    title: str
    subject: str
    status: str
    recipients_count: int
    created_at: datetime
    sent_at: datetime | None


class IssueStatsOut(IssueOut):
    sent: int = 0
    failed: int = 0
    opened: int = 0
    clicked: int = 0


class BuildIssueIn(BaseModel):
    edition: str


class TestSendIn(BaseModel):
    email: EmailStr


class Page[T](BaseModel):
    items: list[T]
    total: int
    page: int
    page_size: int

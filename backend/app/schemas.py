from pydantic import BaseModel, EmailStr, Field
from typing import List, Optional
from datetime import datetime

class UserPreferenceIn(BaseModel):
    topics: List[str] = Field(default_factory=list)
    include_keywords: List[str] = Field(default_factory=list)
    exclude_keywords: List[str] = Field(default_factory=list)
    preferred_sources: List[str] = Field(default_factory=list)
    frequency: str = "daily"
    preferred_time: str = "08:00"
    delivery_email_enabled: bool = True
    delivery_dashboard_enabled: bool = True

class UserPreferenceOut(UserPreferenceIn):
    id: int
    user_id: int
    created_at: datetime
    updated_at: Optional[datetime] = None

    class Config:
        from_attributes = True
class SubscriberCreate(BaseModel):
    email: EmailStr
    full_name: Optional[str] = None
    topics: List[str] = Field(default_factory=lambda: ["AI", "GLOBAL", "BD"])
    is_premium: bool = False

class SubscriberOut(BaseModel):
    id: int
    email: EmailStr
    full_name: Optional[str] = None
    topics_csv: str
    is_premium: bool

    class Config:
        from_attributes = True

class ArticleOut(BaseModel):
    id: int
    title: str
    url: str
    source_name: str
    category: str
    summary: Optional[str] = None
    insight: Optional[str] = None
    headline: Optional[str] = None
    score: float
    cluster_id: Optional[int] = None
    published_at: Optional[datetime] = None
    
    # Classification fields
    detected_topics: Optional[str] = None
    detected_keywords: Optional[str] = None
    language: str
    processing_status: str
    summary_status: str
    source_score: float

    class Config:
        from_attributes = True

class NewsletterCreateRequest(BaseModel):
    issue_type: str = "daily"
    limit: int = 12

class NewsletterOut(BaseModel):
    id: int
    issue_type: str
    title: str
    subject: str
    html_content: str

    class Config:
        from_attributes = True

class StripeCheckoutRequest(BaseModel):
    email: EmailStr
    success_url: Optional[str] = None
    cancel_url: Optional[str] = None

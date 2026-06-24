from sqlalchemy import Column, Integer, String, Boolean, ForeignKey, DateTime, Text
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
from app.db import Base

class UserPreference(Base):
    __tablename__ = "user_preferences"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, unique=True, index=True)
    topics_json = Column(Text, nullable=False, default="[]")
    include_keywords_json = Column(Text, nullable=False, default="[]")
    exclude_keywords_json = Column(Text, nullable=False, default="[]")
    preferred_sources_json = Column(Text, nullable=False, default="[]")
    frequency = Column(String(50), nullable=False, default="daily")
    preferred_time = Column(String(10), nullable=True, default="08:00")
    delivery_email_enabled = Column(Boolean, nullable=False, default=True)
    delivery_dashboard_enabled = Column(Boolean, nullable=False, default=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())

    user = relationship("User")

from sqlalchemy import Column, Integer, String, Text, Float, DateTime, Boolean
from sqlalchemy.sql import func
from app.db import Base

class Article(Base):
    __tablename__ = "articles"

    id = Column(Integer, primary_key=True, index=True)
    title = Column(String(500), nullable=False)
    url = Column(String(1000), unique=True, nullable=False, index=True)
    source_name = Column(String(200), nullable=False)
    source_type = Column(String(50), nullable=False, default="rss")
    category = Column(String(50), nullable=False, default="GLOBAL")
    content = Column(Text, nullable=True)
    published_at = Column(DateTime, nullable=True)
    summary = Column(Text, nullable=True)
    insight = Column(Text, nullable=True)
    headline = Column(String(300), nullable=True)
    score = Column(Float, nullable=False, default=0.0)
    embedding_json = Column(Text, nullable=True)
    cluster_id = Column(Integer, nullable=True)
    
    # Classification fields
    detected_topics = Column(Text, nullable=True)
    detected_keywords = Column(Text, nullable=True)
    language = Column(String(10), nullable=False, default="en")
    processing_status = Column(String(50), nullable=False, default="pending")
    summary_status = Column(String(50), nullable=False, default="pending")
    source_score = Column(Float, nullable=False, default=1.0)
    
    is_processed = Column(Boolean, nullable=False, default=False)
    created_at = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)

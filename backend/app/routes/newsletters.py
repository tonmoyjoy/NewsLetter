from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.db import get_db
from app.models.newsletter import Newsletter
from app.schemas import NewsletterCreateRequest
from app.services.pipeline import build_issue, send_issue_to_subscribers

router = APIRouter(prefix="/api/newsletters", tags=["newsletters"])

@router.post("/generate")
def generate_issue(payload: NewsletterCreateRequest, db: Session = Depends(get_db)):
    issue = build_issue(db, issue_type=payload.issue_type, limit=payload.limit)
    return {
        "newsletter_id": issue["newsletter_id"],
        "subject": issue["subject"],
        "title": issue["title"],
        "preview": issue["text_content"][:600],
    }

@router.post("/send/daily")
def send_daily(db: Session = Depends(get_db)):
    return send_issue_to_subscribers(db, issue_type="daily", limit=12)

@router.post("/send/weekly")
def send_weekly(db: Session = Depends(get_db)):
    return send_issue_to_subscribers(db, issue_type="weekly", limit=20)

@router.get("")
def list_newsletters(db: Session = Depends(get_db)):
    return db.query(Newsletter).order_by(Newsletter.id.desc()).limit(50).all()

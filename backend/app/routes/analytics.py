from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from sqlalchemy import func

from app.db import get_db
from app.models.newsletter import NewsletterDelivery
from app.models.subscriber import Subscriber
from app.models.article import Article

router = APIRouter(prefix="/api/analytics", tags=["analytics"])

@router.get("/summary")
def summary(db: Session = Depends(get_db)):
    total_subscribers = db.query(func.count(Subscriber.id)).scalar() or 0
    active_subscribers = db.query(func.count(Subscriber.id)).filter(Subscriber.is_active == True).scalar() or 0  # noqa: E712
    premium_subscribers = db.query(func.count(Subscriber.id)).filter(Subscriber.is_premium == True).scalar() or 0  # noqa: E712
    delivered = db.query(func.count(NewsletterDelivery.id)).filter(NewsletterDelivery.sent_status == "sent").scalar() or 0
    opened = db.query(func.count(NewsletterDelivery.id)).filter(NewsletterDelivery.opened == 1).scalar() or 0
    clicked = db.query(func.count(NewsletterDelivery.id)).filter(NewsletterDelivery.clicked == 1).scalar() or 0
    articles = db.query(func.count(Article.id)).scalar() or 0

    open_rate = round((opened / delivered) * 100, 2) if delivered else 0.0
    click_rate = round((clicked / delivered) * 100, 2) if delivered else 0.0

    return {
        "total_subscribers": total_subscribers,
        "active_subscribers": active_subscribers,
        "premium_subscribers": premium_subscribers,
        "delivered": delivered,
        "opened": opened,
        "clicked": clicked,
        "open_rate": open_rate,
        "click_rate": click_rate,
        "articles": articles,
    }

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.db import get_db
from app.models.subscriber import Subscriber
from app.schemas import SubscriberCreate, SubscriberOut

router = APIRouter(prefix="/api/subscribers", tags=["subscribers"])

@router.get("", response_model=list[SubscriberOut])
def list_subscribers(db: Session = Depends(get_db)):
    return db.query(Subscriber).order_by(Subscriber.id.desc()).all()

@router.post("", response_model=SubscriberOut)
def create_subscriber(payload: SubscriberCreate, db: Session = Depends(get_db)):
    existing = db.query(Subscriber).filter(Subscriber.email == payload.email).first()
    topics_csv = ",".join([t.upper() for t in payload.topics])
    if existing:
        existing.full_name = payload.full_name or existing.full_name
        existing.topics_csv = topics_csv
        existing.is_premium = payload.is_premium or existing.is_premium
        db.commit()
        db.refresh(existing)
        return existing

    subscriber = Subscriber(
        email=payload.email,
        full_name=payload.full_name,
        topics_csv=topics_csv,
        is_premium=payload.is_premium,
    )
    db.add(subscriber)
    db.commit()
    db.refresh(subscriber)
    return subscriber

from fastapi import APIRouter, Depends, HTTPException, Header
from sqlalchemy.orm import Session
import json
from typing import Optional

from app.db import get_db
from app.models.preference import UserPreference
from app.models.user import User
from app.schemas import UserPreferenceIn, UserPreferenceOut

router = APIRouter(prefix="/api/preferences", tags=["Preferences"])

# Placeholder auth: get user_id from a header for now, or default to 1
def get_current_user_id(x_user_id: Optional[int] = Header(None)) -> int:
    return x_user_id or 1

@router.get("/me", response_model=UserPreferenceOut)
def get_preferences(
    db: Session = Depends(get_db),
    user_id: int = Depends(get_current_user_id)
):
    pref = db.query(UserPreference).filter(UserPreference.user_id == user_id).first()
    if not pref:
        # Create a default preference if it doesn't exist
        user = db.query(User).filter(User.id == user_id).first()
        if not user:
            # Create a mock user for development
            user = User(email=f"user{user_id}@example.com", full_name="Test User")
            db.add(user)
            db.commit()
            db.refresh(user)
        
        pref = UserPreference(user_id=user.id)
        db.add(pref)
        db.commit()
        db.refresh(pref)
        
    return {
        "id": pref.id,
        "user_id": pref.user_id,
        "topics": json.loads(pref.topics_json),
        "include_keywords": json.loads(pref.include_keywords_json),
        "exclude_keywords": json.loads(pref.exclude_keywords_json),
        "preferred_sources": json.loads(pref.preferred_sources_json),
        "frequency": pref.frequency,
        "preferred_time": pref.preferred_time,
        "delivery_email_enabled": pref.delivery_email_enabled,
        "delivery_dashboard_enabled": pref.delivery_dashboard_enabled,
        "created_at": pref.created_at,
        "updated_at": pref.updated_at
    }

@router.put("/me", response_model=UserPreferenceOut)
def update_preferences(
    prefs_in: UserPreferenceIn,
    db: Session = Depends(get_db),
    user_id: int = Depends(get_current_user_id)
):
    pref = db.query(UserPreference).filter(UserPreference.user_id == user_id).first()
    if not pref:
        # Create user if missing, just for fallback
        user = db.query(User).filter(User.id == user_id).first()
        if not user:
            user = User(email=f"user{user_id}@example.com", full_name="Test User")
            db.add(user)
            db.commit()
            db.refresh(user)
        pref = UserPreference(user_id=user.id)
        db.add(pref)

    pref.topics_json = json.dumps(prefs_in.topics)
    pref.include_keywords_json = json.dumps(prefs_in.include_keywords)
    pref.exclude_keywords_json = json.dumps(prefs_in.exclude_keywords)
    pref.preferred_sources_json = json.dumps(prefs_in.preferred_sources)
    pref.frequency = prefs_in.frequency
    pref.preferred_time = prefs_in.preferred_time
    pref.delivery_email_enabled = prefs_in.delivery_email_enabled
    pref.delivery_dashboard_enabled = prefs_in.delivery_dashboard_enabled
    
    db.commit()
    db.refresh(pref)
    
    return {
        "id": pref.id,
        "user_id": pref.user_id,
        "topics": json.loads(pref.topics_json),
        "include_keywords": json.loads(pref.include_keywords_json),
        "exclude_keywords": json.loads(pref.exclude_keywords_json),
        "preferred_sources": json.loads(pref.preferred_sources_json),
        "frequency": pref.frequency,
        "preferred_time": pref.preferred_time,
        "delivery_email_enabled": pref.delivery_email_enabled,
        "delivery_dashboard_enabled": pref.delivery_dashboard_enabled,
        "created_at": pref.created_at,
        "updated_at": pref.updated_at
    }

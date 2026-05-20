from apscheduler.schedulers.background import BackgroundScheduler
from sqlalchemy.orm import Session
from app.db import SessionLocal, Base, engine
from app.services.pipeline import ingest_articles, process_articles, send_issue_to_subscribers

scheduler = BackgroundScheduler()

def run_daily_job():
    db: Session = SessionLocal()
    try:
        ingest_articles(db)
        process_articles(db)
        send_issue_to_subscribers(db, issue_type="daily", limit=12)
    finally:
        db.close()

def run_weekly_job():
    db: Session = SessionLocal()
    try:
        ingest_articles(db)
        process_articles(db)
        send_issue_to_subscribers(db, issue_type="weekly", limit=20)
    finally:
        db.close()

def start_scheduler():
    if not scheduler.running:
        scheduler.add_job(run_daily_job, "cron", hour=9, minute=0, id="daily_newsletter", replace_existing=True)
        scheduler.add_job(run_weekly_job, "cron", day_of_week="fri", hour=11, minute=0, id="weekly_newsletter", replace_existing=True)
        scheduler.start()

from fastapi import FastAPI, Depends
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import Response, RedirectResponse
from sqlalchemy.orm import Session
from urllib.parse import unquote
import base64

from app.core.config import settings
from app.db import Base, engine, get_db
from app.models.article import Article
from app.models.user import User
from app.models.preference import UserPreference
from app.models.subscriber import Subscriber
from app.models.newsletter import Newsletter, NewsletterDelivery
from app.models.stripe_subscription import StripeSubscription
from app.routes.articles import router as articles_router
from app.routes.subscribers import router as subscribers_router
from app.routes.newsletters import router as newsletters_router
from app.routes.analytics import router as analytics_router
from app.routes.stripe import router as stripe_router
from app.routes.preferences import router as preferences_router
from app.services.scheduler import start_scheduler
from app.services.pipeline import ingest_articles, process_articles, send_issue_to_subscribers
from app.services.email_service import send_email

Base.metadata.create_all(bind=engine)

app = FastAPI(title="AI Newsletter Platform", version="1.0.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=[settings.FRONTEND_BASE_URL, "http://localhost:3000", "http://127.0.0.1:3000"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(articles_router)
app.include_router(subscribers_router)
app.include_router(newsletters_router)
app.include_router(analytics_router)
app.include_router(stripe_router)
app.include_router(preferences_router)

PIXEL_BYTES = base64.b64decode(
    "iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0lEQVR42mP8/x8AAwMCAO4K3N4AAAAASUVORK5CYII="
)

@app.on_event("startup")
def _startup():
    start_scheduler()

@app.get("/")
def root():
    return {"status": "ok", "name": "AI Newsletter Platform"}

@app.get("/health")
def health():
    return {"status": "healthy"}


@app.get("/favicon.ico")
def favicon():
    return Response(status_code=204)

@app.post("/api/bootstrap")
def bootstrap(db: Session = Depends(get_db)):
    ingest = ingest_articles(db)
    processed = process_articles(db)
    return {"ingest": ingest, "processed": processed}

@app.post("/api/send-test/{subscriber_email}")
def send_test(subscriber_email: str, db: Session = Depends(get_db)):
    issue = send_issue_to_subscribers(db, issue_type="daily", limit=5)
    return issue

@app.get("/t/open/{newsletter_id}.png")
def track_open(newsletter_id: int, email: str, db: Session = Depends(get_db)):
    delivery = (
        db.query(NewsletterDelivery)
        .filter(NewsletterDelivery.newsletter_id == newsletter_id)
        .filter(NewsletterDelivery.subscriber_email == email)
        .order_by(NewsletterDelivery.id.desc())
        .first()
    )
    if delivery:
        delivery.opened = 1
        db.commit()

    return Response(content=PIXEL_BYTES, media_type="image/png", headers={"Cache-Control": "no-store"})

@app.get("/t/click")
def track_click(url: str, newsletter_id: int | None = None, email: str | None = None, db: Session = Depends(get_db)):
    decoded = unquote(url)
    if newsletter_id and email:
        delivery = (
            db.query(NewsletterDelivery)
            .filter(NewsletterDelivery.newsletter_id == newsletter_id)
            .filter(NewsletterDelivery.subscriber_email == email)
            .order_by(NewsletterDelivery.id.desc())
            .first()
        )
        if delivery:
            delivery.clicked = 1
            db.commit()
    return RedirectResponse(decoded, status_code=302)

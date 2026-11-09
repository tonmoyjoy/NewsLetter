"""Operator API. Every route except /login requires an admin session."""

from __future__ import annotations

from datetime import date, timedelta

from fastapi import APIRouter, Depends, HTTPException, Query, Request, Response
from fastapi.responses import HTMLResponse
from sqlalchemy import case, func, select
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.ratelimit import limiter
from app.core.security import ADMIN_COOKIE, create_admin_token, verify_admin_credentials
from app.db import get_db, utcnow
from app.deps import require_admin
from app.models import Article, Delivery, DeliveryStatus, IssueStatus, Newsletter, Subscriber, SubscriberStatus
from app.schemas import (
    ArticleOut,
    BuildIssueIn,
    IssueOut,
    IssueStatsOut,
    LoginIn,
    MessageOut,
    Page,
    SubscriberOut,
    TestSendIn,
)
from app.services import ingest, issues, mailer, render
from app.services.editions import EDITIONS, get_edition

auth_router = APIRouter(prefix="/api/admin", tags=["admin"])
router = APIRouter(prefix="/api/admin", tags=["admin"], dependencies=[Depends(require_admin)])


# --- Session -------------------------------------------------------------------
@auth_router.post("/login", response_model=MessageOut)
@limiter.limit(settings.RATE_LIMIT_LOGIN)
def login(request: Request, payload: LoginIn, response: Response):
    if not verify_admin_credentials(payload.email, payload.password):
        raise HTTPException(401, "Invalid email or password")
    response.set_cookie(
        ADMIN_COOKIE,
        create_admin_token(),
        max_age=settings.ADMIN_SESSION_HOURS * 3600,
        httponly=True,
        secure=settings.cookie_secure,
        samesite="lax",
        path="/",
    )
    return MessageOut(message="Logged in")


@auth_router.post("/logout", response_model=MessageOut)
def logout(response: Response):
    response.delete_cookie(ADMIN_COOKIE, path="/")
    return MessageOut(message="Logged out")


@router.get("/me")
def me(admin: dict = Depends(require_admin)):
    return {
        "email": admin["sub"],
        "integrations": {
            "gemini": settings.gemini_enabled,
            "email": settings.email_enabled,
            "billing": settings.billing_enabled,
        },
        "auto_send": settings.AUTO_SEND,
        "editions": [{"key": e.key, "label": e.label, "premium": e.premium} for e in EDITIONS.values()],
    }


# --- Content -----------------------------------------------------------------------
@router.get("/articles", response_model=Page[ArticleOut])
def list_articles(
    db: Session = Depends(get_db),
    page: int = Query(1, ge=1),
    page_size: int = Query(50, ge=1, le=200),
    category: str | None = None,
):
    q = select(Article)
    if category:
        q = q.where(Article.category == category.upper())
    total = db.execute(select(func.count()).select_from(q.subquery())).scalar_one()
    rows = (
        db.execute(
            q.order_by(Article.created_at.desc(), Article.score.desc()).offset((page - 1) * page_size).limit(page_size)
        )
        .scalars()
        .all()
    )
    return Page(items=rows, total=total, page=page, page_size=page_size)


@router.post("/pipeline/run")
def run_pipeline(db: Session = Depends(get_db)):
    return ingest.run_pipeline(db)


# --- Subscribers ----------------------------------------------------------------------
@router.get("/subscribers", response_model=Page[SubscriberOut])
def list_subscribers(
    db: Session = Depends(get_db),
    page: int = Query(1, ge=1),
    page_size: int = Query(50, ge=1, le=200),
    status: str | None = None,
    q: str | None = Query(None, max_length=100),
):
    query = select(Subscriber)
    if status:
        query = query.where(Subscriber.status == status)
    if q:
        query = query.where(Subscriber.email.contains(q.lower()))
    total = db.execute(select(func.count()).select_from(query.subquery())).scalar_one()
    rows = (
        db.execute(query.order_by(Subscriber.id.desc()).offset((page - 1) * page_size).limit(page_size)).scalars().all()
    )
    return Page(items=rows, total=total, page=page, page_size=page_size)


# --- Issues ----------------------------------------------------------------------------------
def _issue_stats(db: Session, issue_ids: list[int]) -> dict[int, dict]:
    if not issue_ids:
        return {}
    rows = db.execute(
        select(
            Delivery.newsletter_id,
            func.sum(case((Delivery.status == DeliveryStatus.SENT, 1), else_=0)),
            func.sum(case((Delivery.status == DeliveryStatus.FAILED, 1), else_=0)),
            func.sum(case((Delivery.opened_at.is_not(None), 1), else_=0)),
            func.sum(case((Delivery.clicked_at.is_not(None), 1), else_=0)),
        )
        .where(Delivery.newsletter_id.in_(issue_ids))
        .group_by(Delivery.newsletter_id)
    ).all()
    return {r[0]: {"sent": r[1] or 0, "failed": r[2] or 0, "opened": r[3] or 0, "clicked": r[4] or 0} for r in rows}


@router.get("/issues", response_model=list[IssueStatsOut])
def list_issues(db: Session = Depends(get_db), limit: int = Query(30, ge=1, le=100)):
    rows = db.execute(select(Newsletter).order_by(Newsletter.id.desc()).limit(limit)).scalars().all()
    stats = _issue_stats(db, [r.id for r in rows])
    return [IssueStatsOut.model_validate(r).model_copy(update=stats.get(r.id, {})) for r in rows]


@router.post("/issues", response_model=IssueOut, status_code=201)
def build_issue(payload: BuildIssueIn, db: Session = Depends(get_db)):
    try:
        return issues.build_issue(db, payload.edition)
    except ValueError as exc:
        raise HTTPException(400, str(exc)) from exc
    except issues.NotEnoughContent as exc:
        raise HTTPException(409, f"{exc}. Run the pipeline first.") from exc


def _get_issue(db: Session, issue_id: int) -> Newsletter:
    issue = db.get(Newsletter, issue_id)
    if not issue:
        raise HTTPException(404, "Issue not found")
    return issue


def _render_sample(db: Session, issue: Newsletter, to_name: str | None = None) -> tuple[str, str]:
    return render.render_issue(
        edition=get_edition(issue.edition),
        issue_date=issue.issue_date,
        title=issue.title,
        intro=issue.intro,
        articles=issues.articles_for(db, issue, None),
        subscriber_id=0,
        delivery_id=None,
        full_name=to_name,
    )


@router.get("/issues/{issue_id}/preview", response_class=HTMLResponse)
def preview_issue(issue_id: int, db: Session = Depends(get_db)):
    html, _ = _render_sample(db, _get_issue(db, issue_id))
    # Rendered inside a sandboxed iframe by the dashboard; forbid scripts as a second layer.
    return HTMLResponse(html, headers={"Content-Security-Policy": "script-src 'none'; frame-ancestors 'self'"})


@router.post("/issues/{issue_id}/test", response_model=MessageOut)
def test_send(issue_id: int, payload: TestSendIn, db: Session = Depends(get_db)):
    issue = _get_issue(db, issue_id)
    html, text = _render_sample(db, issue)
    try:
        mailer.send(mailer.OutgoingEmail(to=payload.email, subject=f"[TEST] {issue.subject}", html=html, text=text))
    except (mailer.RetryableSendError, mailer.PermanentSendError) as exc:
        raise HTTPException(502, f"Send failed: {exc}") from exc
    mode = "" if settings.email_enabled else " (dry-run: RESEND_API_KEY not set)"
    return MessageOut(message=f"Test sent to {payload.email}{mode}")


@router.post("/issues/{issue_id}/send", response_model=MessageOut)
def send_issue(issue_id: int, db: Session = Depends(get_db)):
    issue = _get_issue(db, issue_id)
    if issue.status == IssueStatus.SENT:
        raise HTTPException(409, "Issue already sent")
    count = issues.enqueue(db, issue)
    return MessageOut(message=f"Queued {count} emails. The worker is sending them now.")


# --- Analytics ----------------------------------------------------------------------------------
@router.get("/analytics")
def analytics(db: Session = Depends(get_db)):
    by_status = dict(db.execute(select(Subscriber.status, func.count()).group_by(Subscriber.status)).all())
    premium = db.execute(
        select(func.count()).where(Subscriber.is_premium.is_(True), Subscriber.status == SubscriberStatus.ACTIVE)
    ).scalar_one()
    since = utcnow() - timedelta(days=30)
    new_30d = db.execute(
        select(func.count()).where(Subscriber.created_at >= since, Subscriber.status == SubscriberStatus.ACTIVE)
    ).scalar_one()
    churn_30d = db.execute(select(func.count()).where(Subscriber.unsubscribed_at >= since)).scalar_one()

    sent, opened, clicked = db.execute(
        select(
            func.sum(case((Delivery.status == DeliveryStatus.SENT, 1), else_=0)),
            func.sum(case((Delivery.opened_at.is_not(None), 1), else_=0)),
            func.sum(case((Delivery.clicked_at.is_not(None), 1), else_=0)),
        ).where(Delivery.created_at >= since)
    ).one()
    sent, opened, clicked = sent or 0, opened or 0, clicked or 0
    queue = db.execute(
        select(func.count()).where(
            Delivery.status.in_((DeliveryStatus.PENDING, DeliveryStatus.RETRY, DeliveryStatus.SENDING))
        )
    ).scalar_one()
    articles_today = db.execute(
        select(func.count()).where(Article.created_at >= utcnow() - timedelta(hours=24))
    ).scalar_one()

    return {
        "subscribers": {
            "active": by_status.get(SubscriberStatus.ACTIVE, 0),
            "pending": by_status.get(SubscriberStatus.PENDING, 0),
            "unsubscribed": by_status.get(SubscriberStatus.UNSUBSCRIBED, 0),
            "premium": premium,
            "new_30d": new_30d,
            "unsubscribed_30d": churn_30d,
        },
        "revenue": {"mrr_usd": round(premium * settings.PREMIUM_PRICE_MONTHLY_USD, 2)},
        "email_30d": {
            "sent": sent,
            "open_rate": round(100 * opened / sent, 1) if sent else 0.0,
            "click_rate": round(100 * clicked / sent, 1) if sent else 0.0,
            "queue": queue,
        },
        "content": {"articles_24h": articles_today},
        "today": date.today().isoformat(),
    }

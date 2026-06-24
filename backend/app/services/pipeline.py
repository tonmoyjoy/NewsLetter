from __future__ import annotations

from datetime import datetime, timezone
from typing import List, Dict, Optional
from sqlalchemy.orm import Session

from app.models.article import Article
from app.models.newsletter import Newsletter, NewsletterDelivery
from app.models.subscriber import Subscriber
from app.models.stripe_subscription import StripeSubscription
from app.services.rss_fetcher import fetch_feed_items
from app.services.ranking import rank_article
from app.services.gemini_service import summarize_article, generate_intro, generate_subject_lines
from app.services.embedding_clustering import add_embeddings, cluster_articles
from app.services.personalization import personalize_articles
from app.services.newsletter_builder import build_newsletter_html, build_newsletter_text
from app.services.email_service import send_email
from app.utils.deduplicate import is_duplicate

from app.services.classification import classify_article

def ingest_articles(db: Session) -> dict:
    fetched = fetch_feed_items()
    existing = db.query(Article).all()
    inserted = 0

    for item in fetched:
        if is_duplicate(existing, item["title"], item["url"]):
            continue

        classification = classify_article(item["title"], item.get("content", ""), item["source_name"])

        article = Article(
            title=item["title"],
            url=item["url"],
            source_name=item["source_name"],
            source_type=item["source_type"],
            category=item["category"],
            content=item.get("content", ""),
            published_at=item.get("published_at"),
            score=rank_article(item) * classification.get("source_score", 1.0),
            detected_topics=classification["detected_topics"],
            detected_keywords=classification["detected_keywords"],
            language=classification["language"],
            source_score=classification["source_score"],
            processing_status=classification["processing_status"],
            summary_status=classification["summary_status"]
        )
        db.add(article)
        existing.append(article)
        inserted += 1

    db.commit()
    return {"fetched": len(fetched), "inserted": inserted}

def process_articles(db: Session, limit: int = 50) -> dict:
    articles = db.query(Article).filter(Article.is_processed == False).order_by(Article.score.desc()).limit(limit).all()  # noqa: E712
    processed = 0

    for article in articles:
        result = summarize_article(article.title, article.content or article.title, article.source_name, article.category)
        article.headline = result.get("headline") or article.title
        article.summary = result.get("summary") or ""
        article.insight = result.get("insight") or ""
        article.category = (result.get("category") or article.category or "GLOBAL").upper()
        try:
            article.score = float(result.get("score", article.score or 0))
        except Exception:
            pass
        article.is_processed = True
        processed += 1

    db.commit()

    ready = db.query(Article).filter(Article.summary.isnot(None)).order_by(Article.score.desc()).all()
    add_embeddings(ready)
    db.commit()
    cluster_articles(ready)
    db.commit()

    return {"processed": processed, "embeddings": len(ready)}

def build_issue(db: Session, issue_type: str = "daily", limit: int = 12, subscriber: Optional[Subscriber] = None) -> dict:
    query = db.query(Article).filter(Article.is_processed == True)  # noqa: E712

    if issue_type == "daily":
        query = query.order_by(Article.score.desc()).limit(limit)
    else:
        query = query.order_by(Article.score.desc()).limit(max(limit, 20))

    articles = query.all()

    if subscriber:
        articles = personalize_articles(articles, subscriber.topics_csv)
        premium = subscriber.is_premium
    else:
        premium = False

    selected = articles[:limit]
    intro = generate_intro(issue_type, selected)
    title = f"{issue_type.title()} Brief"
    newsletter = Newsletter(
        issue_type=issue_type,
        title=title,
        subject=generate_subject_lines(title, issue_type, [
            {"headline": a.headline or a.title, "title": a.title} for a in selected
        ])[0],
        html_content="",
        text_content="",
    )
    db.add(newsletter)
    db.commit()
    db.refresh(newsletter)

    html = build_newsletter_html(
        title=title,
        intro=intro,
        articles=selected,
        issue_type=issue_type,
        subscriber_email=subscriber.email if subscriber else "subscriber@example.com",
        newsletter_id=newsletter.id,
        subscriber_id=subscriber.id if subscriber else 0,
        premium=premium,
    )
    text = build_newsletter_text(title, intro, selected, issue_type)

    newsletter.html_content = html
    newsletter.text_content = text
    db.commit()

    return {
        "newsletter_id": newsletter.id,
        "title": title,
        "subject": newsletter.subject,
        "articles": selected,
        "html_content": html,
        "text_content": text,
        "intro": intro,
    }

def send_issue_to_subscribers(db: Session, issue_type: str = "daily", limit: int = 12) -> dict:
    subscribers = db.query(Subscriber).filter(Subscriber.is_active == True).all()  # noqa: E712
    if not subscribers:
        return {"sent": 0, "message": "No subscribers"}

    sent = 0
    newsletter_id = None

    for subscriber in subscribers:
        issue = build_issue(db, issue_type=issue_type, limit=limit, subscriber=subscriber)
        newsletter_id = issue["newsletter_id"]
        result = send_email(
            to_email=subscriber.email,
            subject=issue["subject"],
            html=issue["html_content"],
            text=issue["text_content"],
        )
        delivery = NewsletterDelivery(
            newsletter_id=newsletter_id,
            subscriber_email=subscriber.email,
            sent_status="sent" if result.get("ok") else "failed",
            sent_at=datetime.now(timezone.utc),
        )
        db.add(delivery)
        db.commit()
        sent += 1

    return {"sent": sent, "newsletter_id": newsletter_id}

def apply_stripe_subscription(db: Session, email: str, customer_id: str | None, subscription_id: str | None, status: str):
    record = db.query(StripeSubscription).filter(StripeSubscription.email == email).first()
    if record is None:
        record = StripeSubscription(email=email)
        db.add(record)

    record.stripe_customer_id = customer_id
    record.stripe_subscription_id = subscription_id
    record.status = status
    record.is_premium = status in {"active", "trialing"}
    db.commit()
    return record

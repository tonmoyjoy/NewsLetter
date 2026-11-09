"""Ingest RSS → dedupe → store; then enrich with Gemini, embed and cluster.

Work is bounded: dedup compares only against a recent window, processing handles a fixed
batch of unprocessed articles, and clustering only touches the recent window."""

from __future__ import annotations

import logging
from datetime import timedelta

from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.config import settings
from app.db import utcnow
from app.models import Article
from app.services import clustering, llm, rss
from app.services.ranking import base_score, final_score
from app.services.text import fingerprint, normalize_title, normalize_url, strip_html, title_similarity, truncate

log = logging.getLogger(__name__)

DEDUP_WINDOW = timedelta(hours=72)
CLUSTER_WINDOW = timedelta(days=7)
FUZZY_THRESHOLD = 0.86
MAX_PROCESS_ATTEMPTS = 3


def ingest(db: Session, items: list[dict] | None = None) -> dict:
    errors: dict[str, str] = {}
    if items is None:
        items, errors = rss.fetch_all()

    since = utcnow() - DEDUP_WINDOW
    recent = db.execute(
        select(Article.url_fingerprint, Article.title_fingerprint, Article.title).where(Article.created_at >= since)
    ).all()
    url_fps = {r.url_fingerprint for r in recent}
    title_fps = {r.title_fingerprint for r in recent}
    recent_titles = [normalize_title(r.title) for r in recent]

    inserted = skipped = 0
    for item in items:
        url_fp = fingerprint(normalize_url(item["url"]))
        norm_title = normalize_title(item["title"])
        title_fp = fingerprint(norm_title)
        if url_fp in url_fps or title_fp in title_fps:
            skipped += 1
            continue
        if any(title_similarity(norm_title, t) >= FUZZY_THRESHOLD for t in recent_titles):
            skipped += 1
            continue
        score = base_score(item)
        article = Article(
            title=item["title"],
            url=item["url"],
            url_fingerprint=url_fp,
            title_fingerprint=title_fp,
            source_name=item["source_name"],
            category=item["category"],
            content=item.get("content") or "",
            published_at=item.get("published_at"),
            base_score=score,
            score=score,
        )
        try:
            with db.begin_nested():  # older-than-window duplicate hits the unique index
                db.add(article)
        except IntegrityError:
            skipped += 1
            continue
        url_fps.add(url_fp)
        title_fps.add(title_fp)
        recent_titles.append(norm_title)
        inserted += 1

    db.commit()
    log.info("Ingest: fetched=%d inserted=%d skipped=%d errors=%d", len(items), inserted, skipped, len(errors))
    return {"fetched": len(items), "inserted": inserted, "skipped": skipped, "errors": errors}


def _apply_fallback(article: Article) -> None:
    article.headline = article.title
    article.summary = truncate(strip_html(article.content) or article.title, 320)
    article.insight = ""
    article.ai_generated = False
    article.score = final_score(article.base_score, None)


def process(db: Session, batch_size: int = 40) -> dict:
    pending = (
        db.execute(
            select(Article).where(Article.processed_at.is_(None)).order_by(Article.base_score.desc()).limit(batch_size)
        )
        .scalars()
        .all()
    )
    enriched = fallback = deferred = 0
    for article in pending:
        try:
            result = llm.summarize_article(
                article.title, article.content or article.title, article.source_name, article.category
            )
        except llm.LLMUnavailable as exc:
            article.process_attempts += 1
            # Not configured → fallback now. Transient failure → retry next run, up to a limit.
            if not settings.gemini_enabled or article.process_attempts >= MAX_PROCESS_ATTEMPTS:
                _apply_fallback(article)
                article.processed_at = utcnow()
                fallback += 1
            else:
                deferred += 1
                log.info("Deferring article %s: %s", article.id, exc)
            continue
        article.headline = result.headline
        article.summary = result.summary
        article.insight = result.insight
        article.category = result.category
        article.score = final_score(article.base_score, result.score)
        article.ai_generated = True
        article.processed_at = utcnow()
        enriched += 1
    db.commit()

    embedded = _embed_missing(db)
    clusters = _recluster(db)
    out = {"enriched": enriched, "fallback": fallback, "deferred": deferred, "embedded": embedded, "clusters": clusters}
    log.info("Process: %s", out)
    return out


def _embed_missing(db: Session, limit: int = 100) -> int:
    if not settings.gemini_enabled:
        return 0
    todo = (
        db.execute(
            select(Article)
            .where(Article.processed_at.is_not(None), Article.created_at >= utcnow() - CLUSTER_WINDOW)
            .where((Article.embedding_model.is_(None)) | (Article.embedding_model != settings.GEMINI_EMBEDDING_MODEL))
            .limit(limit)
        )
        .scalars()
        .all()
    )
    done = 0
    for a in todo:
        try:
            a.embedding_json = llm.embed(f"{a.headline or a.title}\n{a.summary or ''}")
            a.embedding_model = settings.GEMINI_EMBEDDING_MODEL
            done += 1
        except llm.LLMUnavailable:
            break  # circuit is probably open; try next run
    db.commit()
    return done


def _recluster(db: Session) -> int:
    window = (
        db.execute(
            select(Article)
            .where(Article.processed_at.is_not(None), Article.created_at >= utcnow() - CLUSTER_WINDOW)
            .order_by(Article.id)
        )
        .scalars()
        .all()
    )
    k = clustering.cluster(window)
    db.commit()
    return k


def run_pipeline(db: Session) -> dict:
    return {"ingest": ingest(db), "process": process(db)}

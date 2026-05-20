from __future__ import annotations
from collections import defaultdict

def parse_topics_csv(topics_csv: str):
    return [t.strip().upper() for t in (topics_csv or "").split(",") if t.strip()]

def personalize_articles(articles, topics_csv: str):
    preferred = parse_topics_csv(topics_csv)
    scored = []
    for article in articles:
        score = float(article.score or 0.0)
        if article.category.upper() in preferred:
            score += 2.0
        if article.category.upper() == "AI" and "AI" in preferred:
            score += 1.0
        scored.append((score, article))
    scored.sort(key=lambda x: x[0], reverse=True)
    return [a for _, a in scored]

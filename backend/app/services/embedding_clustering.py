from __future__ import annotations

import json
from typing import List, Dict
import numpy as np
from sklearn.cluster import KMeans

from app.services.gemini_service import embed_text

def build_embedding_text(article) -> str:
    return f"{article.title}\n{article.summary or ''}\n{article.insight or ''}\n{article.category}"

def add_embeddings(articles: List, force: bool = False):
    for article in articles:
        if article.embedding_json and not force:
            continue
        emb = embed_text(build_embedding_text(article))
        article.embedding_json = json.dumps(emb)

def cluster_articles(articles: List, max_clusters: int = 5) -> Dict[int, List]:
    vectors = []
    valid_articles = []
    for article in articles:
        if not article.embedding_json:
            continue
        try:
            vec = json.loads(article.embedding_json)
            vectors.append(vec)
            valid_articles.append(article)
        except Exception:
            continue

    if not vectors:
        return {}

    if len(vectors) == 1:
        valid_articles[0].cluster_id = 0
        return {0: [valid_articles[0]]}

    n_clusters = min(max_clusters, len(vectors))
    X = np.array(vectors, dtype=float)

    model = KMeans(n_clusters=n_clusters, random_state=42, n_init="auto")
    labels = model.fit_predict(X)

    clusters: Dict[int, List] = {}
    for article, label in zip(valid_articles, labels):
        article.cluster_id = int(label)
        clusters.setdefault(int(label), []).append(article)
    return clusters

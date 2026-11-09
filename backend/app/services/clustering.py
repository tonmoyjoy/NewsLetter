"""Group near-identical stories so an issue doesn't run five takes on the same news.

Uses Gemini embeddings when every article has one from the same model and dimension;
otherwise falls back to TF-IDF over headline + summary. Never mixes vector spaces."""

from __future__ import annotations

import logging
import math
import warnings

import numpy as np
from sklearn.cluster import KMeans
from sklearn.exceptions import ConvergenceWarning
from sklearn.feature_extraction.text import TfidfVectorizer

log = logging.getLogger(__name__)


def _text(a) -> str:
    return f"{a.headline or a.title}. {a.summary or ''}"


def _embedding_matrix(articles: list) -> np.ndarray | None:
    models = {a.embedding_model for a in articles}
    vectors = [a.embedding_json for a in articles]
    if len(models) != 1 or None in models or any(not v for v in vectors):
        return None
    if len({len(v) for v in vectors}) != 1:
        return None
    return np.asarray(vectors, dtype=float)


def cluster(articles: list, max_clusters: int = 12) -> int:
    """Assigns `cluster_id` in place. Returns the number of clusters."""
    n = len(articles)
    if n == 0:
        return 0
    if n < 3:
        for i, a in enumerate(articles):
            a.cluster_id = i
        return n

    X = _embedding_matrix(articles)
    if X is None:
        try:
            X = TfidfVectorizer(stop_words="english", min_df=1, max_features=5000).fit_transform(
                [_text(a) for a in articles]
            )
        except ValueError:  # empty vocabulary
            for i, a in enumerate(articles):
                a.cluster_id = i
            return n

    k = max(2, min(max_clusters, round(math.sqrt(n * 1.5)), n))
    with warnings.catch_warnings():
        warnings.simplefilter("ignore", ConvergenceWarning)  # duplicate stories → fewer distinct clusters
        labels = KMeans(n_clusters=k, random_state=42, n_init="auto").fit_predict(X)
    for a, label in zip(articles, labels, strict=True):
        a.cluster_id = int(label)
    return k


def diversify(articles: list, size: int, per_cluster: int = 1) -> list:
    """Take the best story per cluster first, then backfill by score."""
    picked, counts, leftovers = [], {}, []
    for a in articles:
        cid = a.cluster_id if a.cluster_id is not None else -a.id
        if counts.get(cid, 0) < per_cluster:
            picked.append(a)
            counts[cid] = counts.get(cid, 0) + 1
        else:
            leftovers.append(a)
        if len(picked) >= size:
            return picked
    return (picked + leftovers)[:size]

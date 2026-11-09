"""Two workers claiming at once must never get the same delivery (FOR UPDATE SKIP LOCKED).
Only meaningful on Postgres; CI runs the suite there via TEST_DATABASE_URL."""

import threading

import pytest

from app.db import SessionLocal, engine
from app.services import delivery, issues
from tests.conftest import make_article, make_subscriber

pytestmark = pytest.mark.skipif(engine.dialect.name != "postgresql", reason="needs Postgres row locking")


def test_parallel_workers_claim_disjoint_batches(db):
    for _ in range(5):
        make_article(db)
    for _ in range(60):
        make_subscriber(db)
    issues.enqueue(db, issues.build_issue(db, "free_weekly"))

    results: list[list[int]] = []
    barrier = threading.Barrier(3)

    def worker():
        with SessionLocal() as s:
            barrier.wait()
            results.append(delivery.claim_batch(s, limit=25))

    threads = [threading.Thread(target=worker) for _ in range(3)]
    for t in threads:
        t.start()
    for t in threads:
        t.join()

    claimed = [i for batch in results for i in batch]
    assert len(claimed) == len(set(claimed)) == 60

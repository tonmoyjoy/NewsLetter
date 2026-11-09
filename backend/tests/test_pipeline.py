from datetime import UTC, datetime, timedelta
from types import SimpleNamespace
from unittest.mock import MagicMock

import pytest

from app.db import utcnow
from app.models import Article
from app.services import clustering, ingest, llm, rss
from app.services.ranking import base_score, final_score, personalize
from app.services.text import normalize_title, normalize_url, strip_html, truncate
from tests.conftest import make_article


def _item(title, url, **kw):
    return {
        "title": title,
        "url": url,
        "source_name": "Wire",
        "category": "AI",
        "content": kw.pop("content", "Text"),
        "published_at": utcnow() - timedelta(hours=2),
        "trust": 1.0,
        **kw,
    }


# --- text helpers ---------------------------------------------------------------------
def test_normalize_url_strips_tracking_and_fragments():
    a = normalize_url("HTTPS://Example.COM/path/?utm_source=x&id=3&fbclid=y#frag")
    assert a == "https://example.com/path?id=3"
    assert normalize_url("https://a.test/x/") == normalize_url("https://a.test/x")


def test_normalize_title_drops_publisher_suffix():
    assert normalize_title("OpenAI ships GPT-6 - The Verge") == normalize_title("OpenAI ships GPT-6 | Reuters")


def test_strip_html_and_truncate():
    assert strip_html("<p>Hello&nbsp;<b>world</b> &amp; co</p>") == "Hello world & co"
    assert truncate("one two three four", 9) == "one two…"
    assert truncate("short", 50) == "short"


# --- ingest -------------------------------------------------------------------------------
def test_ingest_dedupes_exact_tracking_variant_and_fuzzy_titles(db):
    items = [
        _item("Bangladesh launches national AI policy for 2027", "https://a.test/1"),
        _item("Bangladesh launches national AI policy for 2027", "https://b.test/2"),  # same title
        _item("Something else entirely", "https://a.test/1?utm_source=rss"),  # same url
        _item("Bangladesh launches a national AI policy for 2027", "https://c.test/3"),  # fuzzy
        _item("Totally different story about chips", "https://d.test/4"),
    ]
    out = ingest.ingest(db, items)
    assert out["inserted"] == 2 and out["skipped"] == 3
    # Second run is a no-op.
    assert ingest.ingest(db, items)["inserted"] == 0


def test_ingest_handles_duplicates_older_than_window(db):
    make_article(db, url="https://old.test/x", title="Old story", created_at=utcnow() - timedelta(days=10))
    out = ingest.ingest(db, [_item("Old story but retitled entirely", "https://old.test/x")])
    assert out["inserted"] == 0 and out["skipped"] == 1


def test_ingest_fetches_feeds_when_no_items_given(db, monkeypatch):
    monkeypatch.setattr(rss, "fetch_all", lambda: ([_item("Fetched", "https://f.test/1")], {"Bad feed": "timeout"}))
    out = ingest.ingest(db)
    assert out["inserted"] == 1 and out["errors"] == {"Bad feed": "timeout"}


def test_process_without_gemini_uses_clean_fallback(db):
    ingest.ingest(db, [_item("Plain story", "https://p.test/1", content="<p>Body <b>with</b> html</p>")])
    out = ingest.process(db)
    a = db.query(Article).one()
    assert out["fallback"] == 1 and a.processed_at and not a.ai_generated
    assert a.summary == "Body with html"


def test_process_with_gemini_enriches(db, flags, monkeypatch):
    flags(gemini_enabled=True)
    monkeypatch.setattr(
        llm,
        "summarize_article",
        lambda *a: llm.ArticleSummary(
            headline="Sharp headline",
            summary="A two sentence summary here.",
            insight="It matters.",
            category="bd",
            score=9,
        ),
    )
    monkeypatch.setattr(llm, "embed", lambda text: [0.1] * 768)
    ingest.ingest(db, [_item("Raw title", "https://g.test/1"), _item("Other raw title words", "https://g.test/2")])
    out = ingest.process(db)
    assert out["enriched"] == 2 and out["embedded"] == 2
    a = db.query(Article).first()
    assert (a.headline, a.category, a.ai_generated) == ("Sharp headline", "BD", True)
    assert a.score == final_score(a.base_score, 9)


def test_process_defers_transient_failures_then_falls_back(db, flags, monkeypatch):
    flags(gemini_enabled=True)

    def down(*a):
        raise llm.LLMUnavailable("503")

    monkeypatch.setattr(llm, "summarize_article", down)
    monkeypatch.setattr(llm, "embed", down)
    ingest.ingest(db, [_item("Flaky", "https://h.test/1")])
    assert ingest.process(db)["deferred"] == 1
    assert ingest.process(db)["deferred"] == 1
    assert ingest.process(db)["fallback"] == 1
    assert db.query(Article).one().processed_at is not None


# --- ranking -------------------------------------------------------------------------------
def test_base_score_prefers_fresh_trusted_items():
    now = datetime(2026, 1, 1, tzinfo=UTC)
    fresh = base_score({"published_at": now, "trust": 2, "category": "AI", "title": "new model launch"}, now)
    stale = base_score({"published_at": now - timedelta(days=3), "trust": 1, "category": "JOBS", "title": "x"}, now)
    undated = base_score({"category": "GLOBAL", "title": "x"}, now)
    assert fresh > undated > stale


def test_personalize_boosts_preferred_topics():
    a = SimpleNamespace(score=6, category="AI")
    b = SimpleNamespace(score=5, category="BD")
    assert personalize([a, b], ["BD"])[0] is b
    assert personalize([a, b], None)[0] is a


# --- clustering ---------------------------------------------------------------------------------
def _art(i, emb=None, model=None, title=None):
    return SimpleNamespace(
        id=i,
        title=title or f"story {i}",
        headline=None,
        summary=f"summary words {i % 3}",
        embedding_json=emb,
        embedding_model=model,
        cluster_id=None,
    )


def test_cluster_mixed_embedding_dimensions_does_not_crash():
    arts = [_art(1, [0.1] * 32, "fake"), _art(2, [0.2] * 768, "gemini-embedding-001"), _art(3), _art(4)]
    k = clustering.cluster(arts)
    assert k >= 2 and all(a.cluster_id is not None for a in arts)


def test_cluster_uses_embeddings_when_consistent():
    arts = [_art(i, [float(i % 2), 1.0, 0.0], "m") for i in range(6)]
    clustering.cluster(arts)
    assert arts[0].cluster_id == arts[2].cluster_id != arts[1].cluster_id


@pytest.mark.parametrize("n", [0, 1, 2])
def test_cluster_tiny_inputs(n):
    arts = [_art(i) for i in range(n)]
    assert clustering.cluster(arts) == n


def test_cluster_empty_vocabulary_falls_back():
    arts = [_art(i, title="the a an") for i in range(4)]
    for a in arts:
        a.summary = "the"
    assert clustering.cluster(arts) == 4


def test_diversify_takes_one_per_cluster_first():
    arts = [SimpleNamespace(id=i, cluster_id=c) for i, c in enumerate([0, 0, 0, 1, 2])]
    assert [a.id for a in clustering.diversify(arts, 4)] == [0, 3, 4, 1]


# --- rss -------------------------------------------------------------------------------------------
FEED = b"""<?xml version="1.0"?><rss version="2.0"><channel><title>T</title>
<item><title>First &amp; best</title><link>https://r.test/1</link><description>&lt;p&gt;Hi&lt;/p&gt;</description>
<pubDate>Mon, 09 Nov 2026 08:00:00 GMT</pubDate></item>
<item><title>No link</title></item>
<item><title>Bad scheme</title><link>javascript:alert(1)</link></item>
</channel></rss>"""


def test_fetch_source_parses_and_filters():
    session = MagicMock()
    session.get.return_value = MagicMock(content=FEED, raise_for_status=lambda: None)
    items = rss.fetch_source({"name": "R", "feed_url": "https://r.test/feed", "category": "AI"}, session)
    assert len(items) == 1
    assert items[0]["title"] == "First & best" and items[0]["content"] == "Hi"
    assert items[0]["published_at"].tzinfo is not None
    assert session.get.call_args.kwargs["timeout"] == rss._TIMEOUT
    assert "Bot/1.0" in session.get.call_args.kwargs["headers"]["User-Agent"]


def test_fetch_all_isolates_failing_sources(monkeypatch):
    def fake(source, session):
        if source["name"] == "bad":
            raise TimeoutError("slow")
        return [{"title": "ok"}]

    monkeypatch.setattr(rss, "fetch_source", fake)
    items, errors = rss.fetch_all([{"name": "bad"}, {"name": "good"}])
    assert items == [{"title": "ok"}] and "bad" in errors

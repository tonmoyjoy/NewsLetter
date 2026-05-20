"use client";

import { useEffect, useMemo, useState } from "react";

type Article = {
  id: number;
  title: string;
  url: string;
  source_name: string;
  category: string;
  summary?: string;
  insight?: string;
  headline?: string;
  score: number;
  cluster_id?: number | null;
};

type Analytics = {
  total_subscribers: number;
  active_subscribers: number;
  premium_subscribers: number;
  delivered: number;
  opened: number;
  clicked: number;
  open_rate: number;
  click_rate: number;
  articles: number;
};

const API_BASE = process.env.NEXT_PUBLIC_API_BASE || "http://localhost:8000";

export default function Home() {
  const [articles, setArticles] = useState<Article[]>([]);
  const [analytics, setAnalytics] = useState<Analytics | null>(null);
  const [loading, setLoading] = useState(true);
  const [topic, setTopic] = useState("ALL");
  const [status, setStatus] = useState<string>("");

  async function refresh() {
    try {
      setLoading(true);
      const [articlesRes, analyticsRes] = await Promise.all([
        fetch(`${API_BASE}/api/articles`),
        fetch(`${API_BASE}/api/analytics/summary`),
      ]);
      const articlesJson = await articlesRes.json();
      const analyticsJson = await analyticsRes.json();
      setArticles(Array.isArray(articlesJson) ? articlesJson : []);
      setAnalytics(analyticsJson);
    } catch (error) {
      setStatus(`Could not load data: ${String(error)}`);
      setArticles([]);
      setAnalytics(null);
    } finally {
      setLoading(false);
    }
  }

  useEffect(() => {
    refresh();
  }, []);

  const filtered = useMemo(() => {
    if (topic === "ALL") return articles;
    return articles.filter((a) => a.category?.toUpperCase() === topic);
  }, [articles, topic]);

  async function runBootstrap() {
    setStatus("Bootstrapping pipeline...");
    const res = await fetch(`${API_BASE}/api/bootstrap`, { method: "POST" });
    const data = await res.json();
    setStatus(`Done: ${JSON.stringify(data)}`);
    await refresh();
  }

  async function createSubscriber() {
    const email = prompt("Subscriber email?");
    if (!email) return;
    const res = await fetch(`${API_BASE}/api/subscribers`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        email,
        full_name: "",
        topics: ["AI", "GLOBAL", "BD"],
        is_premium: false,
      }),
    });
    const data = await res.json();
    setStatus(`Subscriber saved: ${data.email}`);
    await refresh();
  }

  async function sendDaily() {
    setStatus("Sending daily newsletter...");
    const res = await fetch(`${API_BASE}/api/newsletters/send/daily`, { method: "POST" });
    const data = await res.json();
    setStatus(`Daily send result: ${JSON.stringify(data)}`);
    await refresh();
  }

  async function subscribePremium() {
    const email = prompt("Premium subscriber email?");
    if (!email) return;
    const res = await fetch(`${API_BASE}/api/stripe/create-checkout-session`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ email }),
    });
    const data = await res.json();
    if (data.url) {
      window.location.href = data.url;
      return;
    }
    setStatus(`Stripe not configured: ${data.error || "Unknown error"}`);
  }

  return (
    <main className="page">
      <section className="hero">
        <div className="badge">SignalStack • AI Newsletter Platform</div>
        <h1>Curate, rank, cluster, and send editorial newsletters automatically.</h1>
        <p>
          Gemini-powered summaries, topic clustering, personalization, analytics, and Stripe-ready subscriptions.
        </p>
        <div className="actions">
          <button onClick={runBootstrap}>Bootstrap pipeline</button>
          <button className="secondary" onClick={createSubscriber}>Add subscriber</button>
          <button className="secondary" onClick={sendDaily}>Send daily issue</button>
          <button className="secondary" onClick={subscribePremium}>Start premium checkout</button>
        </div>
        <div className="filters">
          {["ALL", "AI", "GLOBAL", "BD", "JOBS"].map((t) => (
            <button
              key={t}
              className={topic === t ? "filter active" : "filter"}
              onClick={() => setTopic(t)}
            >
              {t}
            </button>
          ))}
        </div>
        {status ? <div className="status">{status}</div> : null}
      </section>

      <section className="grid">
        <div className="card">
          <h3>Analytics</h3>
          {analytics ? (
            <div className="stats">
              <Stat label="Subscribers" value={analytics.total_subscribers} />
              <Stat label="Premium" value={analytics.premium_subscribers} />
              <Stat label="Delivered" value={analytics.delivered} />
              <Stat label="Open rate" value={`${analytics.open_rate}%`} />
              <Stat label="Click rate" value={`${analytics.click_rate}%`} />
              <Stat label="Articles" value={analytics.articles} />
            </div>
          ) : (
            <p>Loading analytics…</p>
          )}
        </div>

        <div className="card">
          <h3>Editorial feed</h3>
          <p className="subtle">
            Showing {filtered.length} articles • personalizable by topic
          </p>
          <div className="article-list">
            {loading ? <p>Loading articles…</p> : null}
            {!loading && filtered.map((a) => (
              <article key={a.id} className="article">
                <div className="meta">
                  <span>{a.category}</span>
                  <span>Score {a.score.toFixed(1)}</span>
                  {a.cluster_id !== null && a.cluster_id !== undefined ? <span>Cluster {a.cluster_id}</span> : null}
                </div>
                <h4>{a.headline || a.title}</h4>
                <p>{a.summary}</p>
                <p className="insight">{a.insight}</p>
                <a href={a.url} target="_blank" rel="noreferrer">Open source →</a>
              </article>
            ))}
          </div>
        </div>
      </section>
    </main>
  );
}

function Stat({ label, value }: { label: string; value: string | number }) {
  return (
    <div className="stat">
      <span>{label}</span>
      <strong>{value}</strong>
    </div>
  );
}

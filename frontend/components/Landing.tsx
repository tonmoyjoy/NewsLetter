"use client";

import { useEffect, useState } from "react";

import { CheckoutForm } from "@/components/CheckoutForm";
import { SubscribeForm } from "@/components/SubscribeForm";
import { api, type Headline, type PublicConfig } from "@/lib/api";

const FALLBACK: PublicConfig = {
  site_name: "SignalStack",
  tagline: "The AI, tech and Bangladesh news that matters, minus the noise.",
  premium_price_label: "$5 / month",
  billing_enabled: false,
  topics: ["AI", "GLOBAL", "BD", "JOBS"],
};

export function Landing() {
  const [config, setConfig] = useState<PublicConfig>(FALLBACK);
  const [latest, setLatest] = useState<Headline[] | null>(null);

  useEffect(() => {
    api<PublicConfig>("/api/public/config").then(setConfig).catch(() => undefined);
    api<Headline[]>("/api/public/latest").then(setLatest).catch(() => setLatest([]));
  }, []);

  return (
    <main>
      <section className="hero">
        <div className="wrap">
          <span className="badge">AI-curated · Human-readable</span>
          <h1>Five minutes. Everything that matters.</h1>
          <p className="lede">{config.tagline} Summarised, ranked and tuned to the topics you pick.</p>
          <SubscribeForm />
        </div>
      </section>

      <section className="wrap section">
        <h2>Today&apos;s top signals</h2>
        {latest === null ? (
          <p className="muted">Loading…</p>
        ) : latest.length === 0 ? (
          <p className="muted">The first issue is being prepared.</p>
        ) : (
          <ol className="signals">
            {latest.map((a) => (
              <li key={a.id}>
                <span className="tag">{a.category}</span>
                <span>{a.headline || a.title}</span>
                <span className="muted small">{a.source_name}</span>
              </li>
            ))}
          </ol>
        )}
      </section>

      <section className="wrap section" id="pricing">
        <h2>Pick your pace</h2>
        <div className="plans">
          <article className="plan">
            <h3>Free</h3>
            <p className="price">$0</p>
            <ul>
              <li>Weekly Digest every Friday</li>
              <li>7 top stories, summarised</li>
              <li>Personalised by topic</li>
            </ul>
            <a className="button secondary" href="#top">Subscribe free</a>
          </article>
          <article className="plan featured">
            <h3>Premium</h3>
            <p className="price">{config.premium_price_label}</p>
            <ul>
              <li>Daily Brief every morning</li>
              <li>10 stories with &ldquo;why it matters&rdquo; analysis</li>
              <li>Personalised by topic</li>
              <li>No ads, ever</li>
            </ul>
            <CheckoutForm enabled={config.billing_enabled} />
          </article>
        </div>
      </section>

      <section className="wrap section faq">
        <h2>Questions</h2>
        <details>
          <summary>Where does the news come from?</summary>
          <p>Reputable publishers and wire feeds. Every story links to its original source.</p>
        </details>
        <details>
          <summary>Can I pay from Bangladesh?</summary>
          <p>Yes. Any card enabled for international payments works, and checkout handles tax for you.</p>
        </details>
        <details>
          <summary>How do I cancel?</summary>
          <p>Every premium email has a &ldquo;Manage subscription&rdquo; link. Cancel in two clicks; you keep access until the period ends.</p>
        </details>
      </section>
    </main>
  );
}

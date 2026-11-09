"use client";

import { useState } from "react";

import { Notice } from "@/components/Notice";
import { TopicPicker } from "@/components/TopicPicker";
import { api, errorMessage } from "@/lib/api";
import { firstError, subscribeSchema } from "@/lib/forms";

export function SubscribeForm() {
  const [email, setEmail] = useState("");
  const [name, setName] = useState("");
  const [topics, setTopics] = useState<string[]>(["AI", "GLOBAL", "BD"]);
  const [website, setWebsite] = useState(""); // honeypot
  const [busy, setBusy] = useState(false);
  const [result, setResult] = useState<{ kind: "ok" | "error"; text: string } | null>(null);

  async function onSubmit(e: React.FormEvent) {
    e.preventDefault();
    const parsed = subscribeSchema.safeParse({ email, full_name: name || undefined, topics });
    if (!parsed.success) {
      setResult({ kind: "error", text: firstError(parsed) });
      return;
    }
    setBusy(true);
    setResult(null);
    try {
      const res = await api<{ message: string }>("/api/subscribe", {
        method: "POST",
        json: { ...parsed.data, website },
      });
      setResult({ kind: "ok", text: res.message });
      setEmail("");
    } catch (err) {
      setResult({ kind: "error", text: errorMessage(err) });
    } finally {
      setBusy(false);
    }
  }

  return (
    <form className="subscribe" onSubmit={onSubmit} noValidate>
      <div className="row">
        <label className="sr-only" htmlFor="sub-email">Email</label>
        <input
          id="sub-email"
          type="email"
          autoComplete="email"
          placeholder="you@email.com"
          value={email}
          onChange={(e) => setEmail(e.target.value)}
          disabled={busy}
          required
        />
        <label className="sr-only" htmlFor="sub-name">First name (optional)</label>
        <input
          id="sub-name"
          type="text"
          autoComplete="given-name"
          placeholder="First name (optional)"
          value={name}
          onChange={(e) => setName(e.target.value)}
          disabled={busy}
          className="name"
        />
        <button type="submit" disabled={busy}>{busy ? "Subscribing…" : "Subscribe free"}</button>
      </div>
      <input
        className="hp"
        tabIndex={-1}
        autoComplete="off"
        aria-hidden="true"
        name="website"
        value={website}
        onChange={(e) => setWebsite(e.target.value)}
      />
      <TopicPicker value={topics} onChange={setTopics} disabled={busy} />
      <p className="fine">Free weekly digest. Confirm by email. Unsubscribe in one click.</p>
      {result ? <Notice kind={result.kind}>{result.text}</Notice> : null}
    </form>
  );
}

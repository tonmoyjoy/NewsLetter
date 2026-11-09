"use client";

import { useEffect, useState } from "react";

import { Notice } from "@/components/Notice";
import { TopicPicker } from "@/components/TopicPicker";
import { api, errorMessage } from "@/lib/api";

type Prefs = { email: string; topics: string[]; is_premium: boolean };

export function PreferencesForm({ token }: { token: string }) {
  const [prefs, setPrefs] = useState<Prefs | null>(null);
  const [topics, setTopics] = useState<string[]>([]);
  const [busy, setBusy] = useState(false);
  const [msg, setMsg] = useState<{ kind: "ok" | "error"; text: string } | null>(null);

  useEffect(() => {
    if (!token) return;
    api<Prefs>(`/api/preferences?token=${encodeURIComponent(token)}`)
      .then((p) => {
        setPrefs(p);
        setTopics(p.topics);
      })
      .catch((e) => setMsg({ kind: "error", text: errorMessage(e) }));
  }, [token]);

  async function save(e: React.FormEvent) {
    e.preventDefault();
    if (topics.length === 0) {
      setMsg({ kind: "error", text: "Pick at least one topic" });
      return;
    }
    setBusy(true);
    setMsg(null);
    try {
      const p = await api<Prefs>("/api/preferences", { method: "PUT", json: { token, topics } });
      setTopics(p.topics);
      setMsg({ kind: "ok", text: "Saved. Your next issue will reflect these topics." });
    } catch (err) {
      setMsg({ kind: "error", text: errorMessage(err) });
    } finally {
      setBusy(false);
    }
  }

  if (!token) return <Notice kind="error">This link is incomplete.</Notice>;

  return (
    <form onSubmit={save}>
      <h1>Your topics</h1>
      {prefs ? <p className="muted">Stories are ranked for {prefs.email}. Pick what you care about most.</p> : null}
      {prefs ? <TopicPicker value={topics} onChange={setTopics} disabled={busy} /> : !msg ? <p className="muted">Loading…</p> : null}
      {prefs ? <button type="submit" disabled={busy}>{busy ? "Saving…" : "Save topics"}</button> : null}
      {msg ? <Notice kind={msg.kind}>{msg.text}</Notice> : null}
    </form>
  );
}

"use client";

import { useEffect, useState } from "react";

import { type ArticleRow, fmtDate } from "@/components/admin/types";
import { Notice } from "@/components/Notice";
import { api, errorMessage, type Page } from "@/lib/api";
import { TOPICS } from "@/lib/forms";

type PipelineResult = {
  ingest: { fetched: number; inserted: number; skipped: number; errors: Record<string, string> };
  process: { enriched: number; fallback: number; deferred: number; embedded: number; clusters: number };
};

export function ContentTab() {
  const [category, setCategory] = useState("");
  const [data, setData] = useState<Page<ArticleRow> | null>(null);
  const [busy, setBusy] = useState(false);
  const [msg, setMsg] = useState<{ kind: "ok" | "error"; text: string } | null>(null);

  const [version, setVersion] = useState(0);

  useEffect(() => {
    const params = new URLSearchParams({ page_size: "100" });
    if (category) params.set("category", category);
    api<Page<ArticleRow>>(`/api/admin/articles?${params}`)
      .then(setData)
      .catch((e) => setMsg({ kind: "error", text: errorMessage(e) }));
  }, [category, version]);

  async function runPipeline() {
    setBusy(true);
    setMsg(null);
    try {
      const r = await api<PipelineResult>("/api/admin/pipeline/run", { method: "POST" });
      const failed = Object.keys(r.ingest.errors);
      setMsg({
        kind: failed.length ? "error" : "ok",
        text:
          `Fetched ${r.ingest.fetched}, added ${r.ingest.inserted} new, summarised ${r.process.enriched} with AI` +
          (r.process.fallback ? `, ${r.process.fallback} without AI` : "") +
          (failed.length ? `. Feeds failing: ${failed.join(", ")}` : "."),
      });
      setVersion((v) => v + 1);
    } catch (e) {
      setMsg({ kind: "error", text: errorMessage(e) });
    } finally {
      setBusy(false);
    }
  }

  return (
    <section className="stack">
      <div className="toolbar">
        <button onClick={runPipeline} disabled={busy}>{busy ? "Fetching & summarising… (can take a minute)" : "Fetch latest news now"}</button>
        <select value={category} onChange={(e) => setCategory(e.target.value)} aria-label="Category">
          <option value="">All topics</option>
          {TOPICS.map((t) => <option key={t.key} value={t.key}>{t.label}</option>)}
        </select>
        {data ? <span className="muted small">{data.total} stories</span> : null}
      </div>
      {msg ? <Notice kind={msg.kind}>{msg.text}</Notice> : null}
      {data ? (
        <div className="table-wrap">
          <table>
            <thead>
              <tr><th>Story</th><th>Topic</th><th>Score</th><th>AI</th><th>Added</th></tr>
            </thead>
            <tbody>
              {data.items.map((a) => (
                <tr key={a.id}>
                  <td>
                    <a href={a.url} target="_blank" rel="noopener noreferrer">{a.headline || a.title}</a>
                    <div className="muted small">{a.source_name}{a.cluster_id !== null ? ` · cluster ${a.cluster_id}` : ""}</div>
                  </td>
                  <td>{a.category}</td>
                  <td>{a.score.toFixed(1)}</td>
                  <td>{a.ai_generated ? "✓" : "—"}</td>
                  <td className="small">{fmtDate(a.created_at)}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      ) : null}
    </section>
  );
}

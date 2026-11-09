"use client";

import { useEffect, useState } from "react";

import { fmtDate, type Issue, type Me, pct } from "@/components/admin/types";
import { Notice } from "@/components/Notice";
import { api, errorMessage } from "@/lib/api";
import { checkoutSchema } from "@/lib/forms";

type Msg = { kind: "ok" | "error"; text: string } | null;

export function IssuesTab({ editions }: { editions: Me["editions"] }) {
  const [issues, setIssues] = useState<Issue[] | null>(null);
  const [busy, setBusy] = useState<string | null>(null);
  const [msg, setMsg] = useState<Msg>(null);
  const [previewId, setPreviewId] = useState<number | null>(null);
  const [testEmail, setTestEmail] = useState("");

  const [version, setVersion] = useState(0);

  useEffect(() => {
    api<Issue[]>("/api/admin/issues")
      .then(setIssues)
      .catch((e) => setMsg({ kind: "error", text: errorMessage(e) }));
  }, [version]);

  async function run(key: string, fn: () => Promise<string>) {
    setBusy(key);
    setMsg(null);
    try {
      setMsg({ kind: "ok", text: await fn() });
      setVersion((v) => v + 1);
    } catch (e) {
      setMsg({ kind: "error", text: errorMessage(e) });
    } finally {
      setBusy(null);
    }
  }

  const build = (edition: string) =>
    run(`build-${edition}`, async () => {
      const issue = await api<Issue>("/api/admin/issues", { method: "POST", json: { edition } });
      setPreviewId(issue.id);
      return `Draft ready: “${issue.subject}”. Preview it below, send a test, then send.`;
    });

  const sendTest = (id: number) =>
    run(`test-${id}`, async () => {
      const parsed = checkoutSchema.safeParse({ email: testEmail });
      if (!parsed.success) throw new Error("Enter a valid test email address above");
      return (await api<{ message: string }>(`/api/admin/issues/${id}/test`, { method: "POST", json: parsed.data })).message;
    });

  const send = (issue: Issue) => {
    if (!window.confirm(`Send “${issue.subject}” to every eligible reader? This cannot be undone.`)) return;
    run(`send-${issue.id}`, async () => (await api<{ message: string }>(`/api/admin/issues/${issue.id}/send`, { method: "POST" })).message);
  };

  return (
    <section className="stack">
      <div className="toolbar">
        {editions.map((e) => (
          <button key={e.key} onClick={() => build(e.key)} disabled={busy !== null}>
            {busy === `build-${e.key}` ? "Building…" : `Build today's ${e.label}`}
          </button>
        ))}
        <input
          type="email"
          placeholder="Test email address"
          value={testEmail}
          onChange={(e) => setTestEmail(e.target.value)}
          aria-label="Test email address"
        />
      </div>
      {msg ? <Notice kind={msg.kind}>{msg.text}</Notice> : null}

      {issues === null ? (
        <p className="muted">Loading…</p>
      ) : issues.length === 0 ? (
        <p className="muted">No issues yet. Run the pipeline (Content tab), then build one.</p>
      ) : (
        <div className="table-wrap">
          <table>
            <thead>
              <tr>
                <th>Issue</th>
                <th>Status</th>
                <th>Recipients</th>
                <th>Open</th>
                <th>Click</th>
                <th>Actions</th>
              </tr>
            </thead>
            <tbody>
              {issues.map((i) => (
                <tr key={i.id}>
                  <td>
                    <strong>{i.subject}</strong>
                    <div className="muted small">
                      {i.title} · {i.issue_date} · sent {fmtDate(i.sent_at)}
                    </div>
                  </td>
                  <td><span className={`pill ${i.status}`}>{i.status}</span></td>
                  <td>{i.sent}/{i.recipients_count}{i.failed ? <span className="bad"> ({i.failed} failed)</span> : null}</td>
                  <td>{pct(i.opened, i.sent)}</td>
                  <td>{pct(i.clicked, i.sent)}</td>
                  <td className="actions">
                    <button className="secondary" onClick={() => setPreviewId(previewId === i.id ? null : i.id)}>
                      {previewId === i.id ? "Hide" : "Preview"}
                    </button>
                    <button className="secondary" onClick={() => sendTest(i.id)} disabled={busy !== null}>
                      {busy === `test-${i.id}` ? "Sending…" : "Test"}
                    </button>
                    {i.status !== "sent" ? (
                      <button onClick={() => send(i)} disabled={busy !== null}>
                        {busy === `send-${i.id}` ? "Queuing…" : i.status === "sending" ? "Resume" : "Send"}
                      </button>
                    ) : null}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}

      {previewId ? (
        <iframe
          className="preview"
          title="Issue preview"
          sandbox=""
          src={`/api/admin/issues/${previewId}/preview`}
        />
      ) : null}
    </section>
  );
}

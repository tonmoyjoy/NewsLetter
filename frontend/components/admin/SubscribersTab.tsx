"use client";

import { useEffect, useState } from "react";

import { fmtDate, type SubscriberRow } from "@/components/admin/types";
import { Notice } from "@/components/Notice";
import { api, errorMessage, type Page } from "@/lib/api";

const PAGE_SIZE = 50;

export function SubscribersTab() {
  const [page, setPage] = useState(1);
  const [status, setStatus] = useState("");
  const [q, setQ] = useState("");
  const [query, setQuery] = useState("");
  const [data, setData] = useState<Page<SubscriberRow> | null>(null);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    const params = new URLSearchParams({ page: String(page), page_size: String(PAGE_SIZE) });
    if (status) params.set("status", status);
    if (query) params.set("q", query);
    api<Page<SubscriberRow>>(`/api/admin/subscribers?${params}`)
      .then((d) => {
        setData(d);
        setError(null);
      })
      .catch((e) => setError(errorMessage(e)));
  }, [page, status, query]);

  const pages = data ? Math.max(1, Math.ceil(data.total / PAGE_SIZE)) : 1;

  return (
    <section className="stack">
      <form
        className="toolbar"
        onSubmit={(e) => {
          e.preventDefault();
          setPage(1);
          setQuery(q.trim());
        }}
      >
        <input placeholder="Search email" value={q} onChange={(e) => setQ(e.target.value)} aria-label="Search email" />
        <select value={status} onChange={(e) => { setPage(1); setStatus(e.target.value); }} aria-label="Status">
          <option value="">All statuses</option>
          <option value="active">Active</option>
          <option value="pending">Pending</option>
          <option value="unsubscribed">Unsubscribed</option>
        </select>
        <button type="submit" className="secondary">Search</button>
        {data ? <span className="muted small">{data.total} total</span> : null}
      </form>
      {error ? <Notice kind="error">{error}</Notice> : null}
      {data ? (
        <div className="table-wrap">
          <table>
            <thead>
              <tr><th>Email</th><th>Status</th><th>Plan</th><th>Topics</th><th>Source</th><th>Joined</th></tr>
            </thead>
            <tbody>
              {data.items.map((s) => (
                <tr key={s.id}>
                  <td>{s.email}{s.full_name ? <div className="muted small">{s.full_name}</div> : null}</td>
                  <td><span className={`pill ${s.status}`}>{s.status}</span></td>
                  <td>{s.is_premium ? <span className="pill premium">premium</span> : "free"}</td>
                  <td className="small">{s.topics.join(", ")}</td>
                  <td className="small">{s.source}</td>
                  <td className="small">{fmtDate(s.created_at)}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      ) : null}
      <div className="pager">
        <button className="secondary" disabled={page <= 1} onClick={() => setPage(page - 1)}>Previous</button>
        <span className="muted small">Page {page} of {pages}</span>
        <button className="secondary" disabled={page >= pages} onClick={() => setPage(page + 1)}>Next</button>
      </div>
    </section>
  );
}

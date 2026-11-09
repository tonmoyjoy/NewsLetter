"use client";

import { useRouter } from "next/navigation";
import { useEffect, useState } from "react";

import { ContentTab } from "@/components/admin/ContentTab";
import { IssuesTab } from "@/components/admin/IssuesTab";
import { Overview } from "@/components/admin/Overview";
import { SubscribersTab } from "@/components/admin/SubscribersTab";
import type { Me } from "@/components/admin/types";
import { Notice } from "@/components/Notice";
import { api, ApiError, errorMessage } from "@/lib/api";

const TABS = ["Overview", "Issues", "Subscribers", "Content"] as const;
type Tab = (typeof TABS)[number];

export function Dashboard() {
  const router = useRouter();
  const [me, setMe] = useState<Me | null>(null);
  const [tab, setTab] = useState<Tab>("Overview");
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    api<Me>("/api/admin/me")
      .then(setMe)
      .catch((e) => {
        if (e instanceof ApiError && e.status === 401) router.replace("/admin/login");
        else setError(errorMessage(e));
      });
  }, [router]);

  async function logout() {
    await api("/api/admin/logout", { method: "POST" }).catch(() => undefined);
    router.replace("/admin/login");
  }

  if (error) return <main className="wrap"><Notice kind="error">{error}</Notice></main>;
  if (!me) return <main className="wrap"><p className="muted">Loading…</p></main>;

  const missing = Object.entries(me.integrations).filter(([, ok]) => !ok).map(([k]) => k);

  return (
    <main className="wrap admin">
      <div className="admin-head">
        <div>
          <h1>Dashboard</h1>
          <p className="muted small">Signed in as {me.email} · auto-send {me.auto_send ? "on" : "off"}</p>
        </div>
        <button className="secondary" onClick={logout}>Sign out</button>
      </div>
      {missing.length ? (
        <Notice kind="info">
          Not configured yet: <strong>{missing.join(", ")}</strong>.
          {!me.integrations.email ? " Emails are in dry-run mode (logged, not delivered)." : ""}
        </Notice>
      ) : null}
      <nav className="tabs" role="tablist">
        {TABS.map((t) => (
          <button key={t} role="tab" aria-selected={tab === t} className={tab === t ? "tab on" : "tab"} onClick={() => setTab(t)}>
            {t}
          </button>
        ))}
      </nav>
      {tab === "Overview" && <Overview />}
      {tab === "Issues" && <IssuesTab editions={me.editions} />}
      {tab === "Subscribers" && <SubscribersTab />}
      {tab === "Content" && <ContentTab />}
    </main>
  );
}

"use client";

import { useEffect, useState } from "react";

import type { Analytics } from "@/components/admin/types";
import { Notice } from "@/components/Notice";
import { api, errorMessage } from "@/lib/api";

function Stat({ label, value, hint }: { label: string; value: string | number; hint?: string }) {
  return (
    <div className="stat">
      <span>{label}</span>
      <strong>{value}</strong>
      {hint ? <em>{hint}</em> : null}
    </div>
  );
}

export function Overview() {
  const [data, setData] = useState<Analytics | null>(null);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    api<Analytics>("/api/admin/analytics").then(setData).catch((e) => setError(errorMessage(e)));
  }, []);

  if (error) return <Notice kind="error">{error}</Notice>;
  if (!data) return <p className="muted">Loading…</p>;
  const s = data.subscribers;
  return (
    <div className="stats">
      <Stat label="MRR" value={`$${data.revenue.mrr_usd.toFixed(2)}`} hint="premium × price" />
      <Stat label="Premium readers" value={s.premium} />
      <Stat label="Active readers" value={s.active} hint={`+${s.new_30d} in 30 days`} />
      <Stat label="Pending confirmation" value={s.pending} />
      <Stat label="Unsubscribed (30d)" value={s.unsubscribed_30d} />
      <Stat label="Emails sent (30d)" value={data.email_30d.sent} hint={`${data.email_30d.queue} in queue`} />
      <Stat label="Open rate (30d)" value={`${data.email_30d.open_rate}%`} />
      <Stat label="Click rate (30d)" value={`${data.email_30d.click_rate}%`} />
      <Stat label="New stories (24h)" value={data.content.articles_24h} />
    </div>
  );
}

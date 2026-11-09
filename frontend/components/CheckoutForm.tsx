"use client";

import { useState } from "react";

import { Notice } from "@/components/Notice";
import { api, errorMessage } from "@/lib/api";
import { checkoutSchema, firstError } from "@/lib/forms";

export function CheckoutForm({ enabled }: { enabled: boolean }) {
  const [email, setEmail] = useState("");
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);

  async function onSubmit(e: React.FormEvent) {
    e.preventDefault();
    const parsed = checkoutSchema.safeParse({ email });
    if (!parsed.success) {
      setError(firstError(parsed));
      return;
    }
    setBusy(true);
    setError(null);
    try {
      const { url } = await api<{ url: string }>("/api/billing/checkout", { method: "POST", json: parsed.data });
      window.location.assign(url);
    } catch (err) {
      setError(errorMessage(err));
      setBusy(false);
    }
  }

  if (!enabled) {
    return <Notice kind="info">Premium opens soon. Subscribe free to get notified.</Notice>;
  }

  return (
    <form className="checkout" onSubmit={onSubmit} noValidate>
      <label className="sr-only" htmlFor="co-email">Email</label>
      <input
        id="co-email"
        type="email"
        autoComplete="email"
        placeholder="you@email.com"
        value={email}
        onChange={(e) => setEmail(e.target.value)}
        disabled={busy}
      />
      <button type="submit" disabled={busy}>{busy ? "Opening secure checkout…" : "Go Premium"}</button>
      <p className="fine">Secure checkout by Lemon Squeezy. Cancel anytime.</p>
      {error ? <Notice kind="error">{error}</Notice> : null}
    </form>
  );
}

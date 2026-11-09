"use client";

import Link from "next/link";
import { useState } from "react";

import { Notice } from "@/components/Notice";
import { api, errorMessage } from "@/lib/api";

export function UnsubscribeConfirm({ token }: { token: string }) {
  const [state, setState] = useState<"idle" | "busy" | "done">("idle");
  const [error, setError] = useState<string | null>(null);

  async function confirm() {
    setState("busy");
    setError(null);
    try {
      await api("/api/unsubscribe", { method: "POST", json: { token } });
      setState("done");
    } catch (e) {
      setError(errorMessage(e));
      setState("idle");
    }
  }

  if (!token) return <Notice kind="error">This unsubscribe link is incomplete.</Notice>;

  if (state === "done") {
    return (
      <>
        <h1>You&apos;re unsubscribed</h1>
        <p className="muted">You won&apos;t get any more emails from us. Changed your mind? You can resubscribe anytime.</p>
        <Link className="button secondary" href="/">Back to home</Link>
      </>
    );
  }

  return (
    <>
      <h1>Unsubscribe?</h1>
      <p className="muted">
        Getting too much? You can <Link href={`/preferences?token=${encodeURIComponent(token)}`}>change your topics</Link> instead.
      </p>
      <button onClick={confirm} disabled={state === "busy"}>
        {state === "busy" ? "Unsubscribing…" : "Yes, unsubscribe me"}
      </button>
      {error ? <Notice kind="error">{error}</Notice> : null}
    </>
  );
}

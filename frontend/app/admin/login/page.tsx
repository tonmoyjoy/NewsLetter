"use client";

import { useRouter } from "next/navigation";
import { useState } from "react";

import { Notice } from "@/components/Notice";
import { api, errorMessage } from "@/lib/api";
import { firstError, loginSchema } from "@/lib/forms";

export default function AdminLoginPage() {
  const router = useRouter();
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);

  async function onSubmit(e: React.FormEvent) {
    e.preventDefault();
    const parsed = loginSchema.safeParse({ email, password });
    if (!parsed.success) {
      setError(firstError(parsed));
      return;
    }
    setBusy(true);
    setError(null);
    try {
      await api("/api/admin/login", { method: "POST", json: parsed.data });
      router.replace("/admin");
    } catch (err) {
      setError(errorMessage(err));
      setBusy(false);
    }
  }

  return (
    <main className="wrap narrow">
      <form className="card stack" onSubmit={onSubmit} noValidate>
        <h1>Admin sign in</h1>
        <label>
          Email
          <input type="email" autoComplete="username" value={email} onChange={(e) => setEmail(e.target.value)} disabled={busy} />
        </label>
        <label>
          Password
          <input type="password" autoComplete="current-password" value={password} onChange={(e) => setPassword(e.target.value)} disabled={busy} />
        </label>
        <button type="submit" disabled={busy}>{busy ? "Signing in…" : "Sign in"}</button>
        {error ? <Notice kind="error">{error}</Notice> : null}
      </form>
    </main>
  );
}

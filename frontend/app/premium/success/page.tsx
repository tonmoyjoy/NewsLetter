import type { Metadata } from "next";
import Link from "next/link";

export const metadata: Metadata = { title: "Welcome to Premium", robots: { index: false } };

export default function PremiumSuccessPage() {
  return (
    <main className="wrap narrow">
      <div className="card center">
        <h1>Welcome to Premium 🎉</h1>
        <p className="muted">
          Payment received. Your Daily Premium Brief starts tomorrow morning. Your receipt and a link to
          manage your subscription are in your inbox.
        </p>
        <Link className="button secondary" href="/">Back to home</Link>
      </div>
    </main>
  );
}

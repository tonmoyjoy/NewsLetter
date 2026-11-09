import type { Metadata } from "next";
import Link from "next/link";

export const metadata: Metadata = { title: "Subscription confirmed", robots: { index: false } };

type Props = { searchParams: Promise<{ status?: string }> };

export default async function ConfirmedPage({ searchParams }: Props) {
  const { status } = await searchParams;
  const invalid = status === "invalid";
  return (
    <main className="wrap narrow">
      <div className="card center">
        <h1>{invalid ? "That link has expired" : "You're in!"}</h1>
        <p className="muted">
          {invalid
            ? "Confirmation links last 7 days. Sign up again and we'll send a fresh one."
            : "Your subscription is confirmed. Your first digest arrives this Friday."}
        </p>
        {invalid ? (
          <Link className="button" href="/">Sign up again</Link>
        ) : (
          <Link className="button" href="/#pricing">Want it daily? See Premium</Link>
        )}
      </div>
    </main>
  );
}

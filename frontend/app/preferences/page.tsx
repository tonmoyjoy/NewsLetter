import type { Metadata } from "next";

import { PreferencesForm } from "@/components/PreferencesForm";

export const metadata: Metadata = { title: "Your topics", robots: { index: false } };

type Props = { searchParams: Promise<{ token?: string }> };

export default async function PreferencesPage({ searchParams }: Props) {
  const { token } = await searchParams;
  return (
    <main className="wrap narrow">
      <div className="card">
        <PreferencesForm token={token ?? ""} />
      </div>
    </main>
  );
}

import type { Metadata } from "next";

import { UnsubscribeConfirm } from "@/components/UnsubscribeConfirm";

export const metadata: Metadata = { title: "Unsubscribe", robots: { index: false } };

type Props = { searchParams: Promise<{ token?: string }> };

export default async function UnsubscribePage({ searchParams }: Props) {
  const { token } = await searchParams;
  return (
    <main className="wrap narrow">
      <div className="card center">
        <UnsubscribeConfirm token={token ?? ""} />
      </div>
    </main>
  );
}

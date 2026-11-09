export type Me = {
  email: string;
  integrations: { gemini: boolean; email: boolean; billing: boolean };
  auto_send: boolean;
  editions: { key: string; label: string; premium: boolean }[];
};

export type Analytics = {
  subscribers: { active: number; pending: number; unsubscribed: number; premium: number; new_30d: number; unsubscribed_30d: number };
  revenue: { mrr_usd: number };
  email_30d: { sent: number; open_rate: number; click_rate: number; queue: number };
  content: { articles_24h: number };
};

export type Issue = {
  id: number;
  edition: string;
  issue_date: string;
  title: string;
  subject: string;
  status: "draft" | "sending" | "sent";
  recipients_count: number;
  sent: number;
  failed: number;
  opened: number;
  clicked: number;
  created_at: string;
  sent_at: string | null;
};

export type SubscriberRow = {
  id: number;
  email: string;
  full_name: string | null;
  topics: string[];
  status: string;
  is_premium: boolean;
  source: string;
  created_at: string;
};

export type ArticleRow = {
  id: number;
  title: string;
  headline: string | null;
  url: string;
  source_name: string;
  category: string;
  summary: string | null;
  score: number;
  cluster_id: number | null;
  ai_generated: boolean;
  created_at: string;
};

export const fmtDate = (iso: string | null) => (iso ? new Date(iso).toLocaleString() : "—");
export const pct = (n: number, d: number) => (d ? `${Math.round((100 * n) / d)}%` : "—");

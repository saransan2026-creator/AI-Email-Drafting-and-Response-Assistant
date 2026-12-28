export type DraftListItem = {
  id: string;
  subject: string | null;
  created_at: string;
  status: "pending" | "completed";
};

export type RecentReply = {
  id: string;
  draft_id: string;
  subject: string | null;
  provider: string;
  status: "generated" | "edited";
  created_at: string;
};

export type DashboardData = {
  total_emails: number;
  total_replies: number;
  successful_generations: number;
  failed_generations: number;
  pending_drafts: number;
  completed_drafts: number;
  today_replies: number;
  provider_usage: Record<string, number>;
  trend: { date: string; count: number }[];
  recent_drafts: DraftListItem[];
  recent_replies: RecentReply[];
  trend_from: string;
  trend_to: string;
};

export function dateLabel(value: string) {
  return new Intl.DateTimeFormat("en-US", { dateStyle: "medium", timeStyle: "short", timeZone: "UTC" }).format(new Date(value)) + " UTC";
}

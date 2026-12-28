import Link from "next/link";
import { apiRequest } from "../backend";
import type { DashboardData } from "../dashboard-types";
import { dateLabel } from "../dashboard-types";
import { Icon } from "../icons";

export default async function Dashboard({ searchParams }: {
  searchParams: Promise<{ range?: string; from?: string; to?: string }>;
}) {
  const filters = await searchParams;
  const params = new URLSearchParams();
  if (filters.from && filters.to) {
    params.set("from", filters.from);
    params.set("to", filters.to);
  } else {
    const days = filters.range === "30" ? 30 : 7;
    const today = new Date().toISOString().slice(0, 10);
    const start = new Date(Date.now() - (days - 1) * 86_400_000).toISOString().slice(0, 10);
    params.set("from", start);
    params.set("to", today);
  }

  let data: DashboardData | null = null;
  let invalidRange = false;
  try {
    const response = await apiRequest(`/dashboard?${params}`);
    if (response.ok) data = await response.json();
    else if (response.status === 422) invalidRange = true;
  } catch {
    // Render a useful retry state when the backend is unavailable.
  }
  if (!data) return <section className="card notice"><h1>{invalidRange ? "Check the date range" : "Dashboard unavailable"}</h1><p>{invalidRange ? "Choose dates in order, up to 366 days apart." : "Check the backend and database migration, then refresh this page."}</p><Link href="/dashboard" className="text-link">Show the last 7 days</Link></section>;

  const metrics = [
    { label: "Emails created", value: data.total_emails },
    { label: "Replies generated", value: data.total_replies },
    { label: "Successful", value: data.successful_generations },
    { label: "Failed", value: data.failed_generations, note: "Since failure tracking began" },
    { label: "Pending drafts", value: data.pending_drafts },
    { label: "Completed drafts", value: data.completed_drafts },
    { label: "Today’s replies", value: data.today_replies, note: "Today in UTC" },
  ];
  const maxCount = Math.max(1, ...data.trend.map((point) => point.count));
  const providers = [
    ["Ollama", data.provider_usage.ollama ?? 0],
    ["AWS Bedrock", data.provider_usage.bedrock ?? 0],
    ["Gemini", data.provider_usage.gemini ?? 0],
    ["Other / unknown", data.provider_usage.other ?? 0],
  ] as const;
  const providerTotal = Math.max(1, providers.reduce((sum, [, count]) => sum + count, 0));

  return (
    <>
      <div className="page-heading dashboard-heading">
        <div><span className="eyebrow">Overview</span><h1 className="heading-with-icon"><Icon name="dashboard" size={27} />Dashboard</h1><p>Your drafting activity, all in one place.</p></div>
        <Link href="/" className="button"><Icon name="plus" size={18} />Write a reply</Link>
      </div>
      <section className="metric-grid" aria-label="Usage summary">
        {metrics.map((metric) => <div className="card metric-card" key={metric.label}>
          <span>{metric.label}</span><strong>{metric.value.toLocaleString()}</strong>{"note" in metric && <small>{metric.note}</small>}
        </div>)}
      </section>
      <div className="analytics-grid">
        <section className="card analytics-card" aria-labelledby="trend-heading">
          <div className="section-title"><div><h2 id="trend-heading" className="heading-with-icon"><Icon name="chart" size={19} />Reply trends</h2><p>Successful replies by day · UTC</p></div>
            <div className="range-links"><Link href="/dashboard?range=7" className={!filters.from && filters.range !== "30" ? "selected" : ""}><Icon name="clock" size={15} />7 days</Link><Link href="/dashboard?range=30" className={filters.range === "30" ? "selected" : ""}><Icon name="clock" size={15} />30 days</Link></div>
          </div>
          <form className="date-filter" action="/dashboard"><label>From <input type="date" name="from" defaultValue={data.trend_from} required /></label><label>To <input type="date" name="to" defaultValue={data.trend_to} required /></label><button className="button secondary" type="submit">Apply</button></form>
          <div className={`trend-chart${data.trend.length > 14 ? " dense" : ""}`} role="img" aria-label={`Replies generated each day from ${data.trend_from} to ${data.trend_to}`}>
            {data.trend.map((point) => <div className="trend-column" key={point.date} title={`${point.date}: ${point.count} replies`}>
              <span className="trend-count">{point.count || ""}</span><span className="trend-bar" style={{ height: `${Math.max(3, point.count / maxCount * 100)}%` }} /><span className="trend-label">{new Date(`${point.date}T00:00:00Z`).toLocaleDateString("en-US", { month: "short", day: "numeric", timeZone: "UTC" })}</span>
            </div>)}
          </div>
        </section>
        <section className="card analytics-card" aria-labelledby="provider-heading">
          <div className="section-title"><div><h2 id="provider-heading" className="heading-with-icon"><Icon name="sparkles" size={19} />AI provider usage</h2><p>Saved replies · all time</p></div></div>
          <div className="provider-list">{providers.map(([label, count]) => <div className="provider-row" key={label}>
            <div><span>{label}</span><strong>{count}</strong></div><div className="provider-track"><span style={{ width: `${count / providerTotal * 100}%` }} /></div>
          </div>)}</div>
        </section>
      </div>
      <div className="activity-grid">
        <section className="card activity-card" aria-labelledby="recent-drafts-heading">
          <div className="section-title"><h2 id="recent-drafts-heading" className="heading-with-icon"><Icon name="drafts" size={19} />Recent drafts</h2><Link href="/drafts" className="text-link">View all</Link></div>
          {data.recent_drafts.length ? <div className="table-wrap"><table><thead><tr><th>Subject</th><th>Status</th><th>Created</th><th><span className="sr-only">Action</span></th></tr></thead><tbody>
            {data.recent_drafts.map((draft) => <tr key={draft.id}><td><Link href={`/drafts/${draft.id}`}>{draft.subject || "No subject"}</Link></td><td><span className={`status-pill ${draft.status}`}>{draft.status}</span></td><td>{dateLabel(draft.created_at)}</td><td><Link href={`/drafts/${draft.id}`} className="text-link">{draft.status === "pending" ? "Generate" : "Open"}</Link></td></tr>)}
          </tbody></table></div> : <p className="empty-list">No drafts yet. <Link href="/">Write your first reply</Link>.</p>}
        </section>
        <section className="card activity-card" aria-labelledby="recent-replies-heading">
          <div className="section-title"><h2 id="recent-replies-heading" className="heading-with-icon"><Icon name="reply" size={19} />Recent replies</h2></div>
          {data.recent_replies.length ? <div className="table-wrap"><table><thead><tr><th>Subject</th><th>Provider</th><th>Status</th><th>Generated</th><th><span className="sr-only">Action</span></th></tr></thead><tbody>
            {data.recent_replies.map((reply) => <tr key={reply.id}><td><Link href={`/drafts/${reply.draft_id}?generation=${reply.id}`}>{reply.subject || "No subject"}</Link></td><td className="capitalize">{reply.provider}</td><td><span className="status-pill neutral">{reply.status}</span></td><td>{dateLabel(reply.created_at)}</td><td><Link href={`/drafts/${reply.draft_id}?generation=${reply.id}`} className="text-link">Open</Link></td></tr>)}
          </tbody></table></div> : <p className="empty-list">Generated replies will appear here.</p>}
        </section>
      </div>
    </>
  );
}

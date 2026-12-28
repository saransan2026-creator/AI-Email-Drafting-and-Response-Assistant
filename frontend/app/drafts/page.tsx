import Link from "next/link";
import { apiRequest } from "../backend";
import type { DraftListItem } from "../dashboard-types";
import { dateLabel } from "../dashboard-types";
import { Icon } from "../icons";

export default async function Drafts({ searchParams }: {
  searchParams: Promise<{ status?: string; page?: string }>;
}) {
  const query = await searchParams;
  const status = query.status === "pending" || query.status === "completed" ? query.status : "all";
  const page = Math.max(1, Number.parseInt(query.page ?? "1", 10) || 1);
  const limit = 20;
  const params = new URLSearchParams({ status, limit: String(limit), offset: String((page - 1) * limit) });
  let result: { items: DraftListItem[]; total: number } | null = null;
  try {
    const response = await apiRequest(`/drafts?${params}`);
    if (response.ok) result = await response.json();
  } catch {
    // Render a retry state when the backend is unavailable.
  }
  if (!result) return <section className="card notice"><h1>Drafts unavailable</h1><p>Check the backend and refresh this page.</p></section>;
  const pageLink = (next: number) => `/drafts?status=${status}&page=${next}`;

  return <>
    <div className="page-heading dashboard-heading"><div><span className="eyebrow">Library</span><h1 className="heading-with-icon"><Icon name="drafts" size={27} />Drafts</h1><p>Open a saved email or finish a pending reply.</p></div><Link href="/" className="button"><Icon name="plus" size={18} />New draft</Link></div>
    <section className="card drafts-card">
      <div className="list-toolbar"><div className="range-links" aria-label="Filter drafts">
        {(["all", "pending", "completed"] as const).map((option) => <Link key={option} href={`/drafts?status=${option}`} className={status === option ? "selected" : ""} aria-current={status === option ? "page" : undefined}><Icon name={option === "all" ? "list" : option === "pending" ? "clock" : "check"} size={15} />{option === "all" ? "All" : option === "pending" ? "Pending" : "Completed"}</Link>)}
      </div><span>{result.total.toLocaleString()} drafts</span></div>
      {result.items.length ? <div className="table-wrap"><table><thead><tr><th>Subject</th><th>Status</th><th>Created</th><th><span className="sr-only">Action</span></th></tr></thead><tbody>
        {result.items.map((draft) => <tr key={draft.id}><td><Link href={`/drafts/${draft.id}`}>{draft.subject || "No subject"}</Link></td><td><span className={`status-pill ${draft.status}`}>{draft.status}</span></td><td>{dateLabel(draft.created_at)}</td><td><Link href={`/drafts/${draft.id}`} className="text-link">{draft.status === "pending" ? "Generate" : "Open"}</Link></td></tr>)}
      </tbody></table></div> : <p className="empty-list">No {status === "all" ? "" : `${status} `}drafts yet.</p>}
      {result.total > limit && <nav className="pagination" aria-label="Draft pages"><span>Page {page} of {Math.ceil(result.total / limit)}</span><div>{page > 1 && <Link href={pageLink(page - 1)} className="button secondary">Previous</Link>}{page * limit < result.total && <Link href={pageLink(page + 1)} className="button secondary">Next</Link>}</div></nav>}
    </section>
  </>;
}

import Link from "next/link";
import { notFound } from "next/navigation";
import { draftRequest } from "../../backend";
import type { Draft } from "../../draft-fields";

const uuid = /^[\da-f]{8}-[\da-f]{4}-[\da-f]{4}-[\da-f]{4}-[\da-f]{12}$/i;

export default async function SavedDraft({ params }: { params: Promise<{ draftId: string }> }) {
  const { draftId } = await params;
  if (!uuid.test(draftId)) notFound();

  let draft: Draft | null = null;
  let response: Response | undefined;
  try {
    response = await draftRequest(`/${draftId}`);
    if (response.ok) draft = await response.json();
  } catch {
    // Keep the saved URL available so the user can retry a failed read.
  }

  if (response?.status === 404) notFound();
  if (!draft) {
    return (
      <section className="card notice">
        <h1>Draft unavailable</h1>
        <p>We couldn’t load this draft. Refresh the page to try again.</p>
        <Link href="/" className="text-link">Back to new draft</Link>
      </section>
    );
  }

  return (
    <>
      <div className="page-heading saved-heading">
        <div><h1>Saved draft</h1><p>You can return to this draft using its address.</p></div>
        <Link href="/" className="button secondary">New draft</Link>
      </div>
      <article className="card saved-draft">
        <section className="form-section" aria-labelledby="incoming-email">
          <h2 id="incoming-email">Incoming email</h2>
          <dl>
            <dt>Subject</dt><dd>{draft.subject || "No subject"}</dd>
            <dt>Email body</dt><dd className="saved-text">{draft.email_body}</dd>
          </dl>
        </section>
        <section className="form-section" aria-labelledby="reply-preferences">
          <h2 id="reply-preferences">Reply preferences</h2>
          <dl>
            <dt>Reply instructions</dt><dd className="saved-text">{draft.instructions}</dd>
          </dl>
          <dl className="field-grid">
            <div><dt>Tone</dt><dd className="capitalize">{draft.tone}</dd></div>
            <div><dt>Response length</dt><dd className="capitalize">{draft.length}</dd></div>
          </dl>
        </section>
      </article>
    </>
  );
}

"use client";

import Link from "next/link";
import { useRef, useState } from "react";
import { createDraft, updateDraft } from "./actions";
import { fieldLimits, lengths, tones } from "./draft-fields";
import type { Draft, DraftInput, Generation } from "./draft-fields";
import { generateDraft } from "./drafts/[draftId]/generation-action";
import { ReplyEditor } from "./drafts/[draftId]/reply-editor";
import { Icon } from "./icons";

export function DraftForm({ initialDraft = null, initialGeneration = null, historyError = false }: {
  initialDraft?: Draft | null;
  initialGeneration?: Generation | null;
  historyError?: boolean;
}) {
  const [draft, setDraft] = useState<Draft | null>(initialDraft);
  const [generation, setGeneration] = useState<Generation | null>(initialGeneration);
  const [editing, setEditing] = useState(false);
  const [fields, setFields] = useState({
    subject: initialDraft?.subject ?? "",
    email_body: initialDraft?.email_body ?? "",
    instructions: initialDraft?.instructions ?? "",
    tone: initialDraft?.tone ?? "professional",
    length: initialDraft?.length ?? "medium",
  });
  const [busy, setBusy] = useState<"saving" | "generating" | null>(null);
  const [message, setMessage] = useState("");
  const [error, setError] = useState("");
  const requestInFlight = useRef(false);

  function update(field: keyof typeof fields, value: string) {
    setFields((previous) => ({ ...previous, [field]: value }));
  }

  async function ensureDraft(): Promise<Draft | null> {
    if (draft) return draft;
    setBusy("saving");
    const result = await createDraft(fields as DraftInput);
    if (result.error || !result.draft) {
      setError(result.error ?? "We couldn’t save your draft.");
      setBusy(null);
      return null;
    }
    setDraft(result.draft);
    window.history.replaceState(null, "", `/drafts/${result.draft.id}`);
    return result.draft;
  }

  async function saveOnly() {
    if (requestInFlight.current) return;
    requestInFlight.current = true;
    setError("");
    setMessage("");
    try {
      const saved = await ensureDraft();
      if (saved) setMessage("Draft saved. You can return using this page’s link.");
    } catch {
      setError("We couldn’t save your draft. Please try again.");
    } finally {
      requestInFlight.current = false;
      setBusy(null);
    }
  }

  async function saveChanges() {
    if (!draft || requestInFlight.current) return;
    requestInFlight.current = true;
    setBusy("saving");
    setError("");
    setMessage("");
    try {
      const result = await updateDraft(draft.id, fields as DraftInput);
      if (result.error || !result.draft) {
        setError(result.error ?? "We couldn’t update your draft.");
        return;
      }
      setDraft(result.draft);
      setFields(draftFields(result.draft));
      setEditing(false);
      setMessage(generation ? "Draft updated. Regenerate to use your changes in a new reply." : "Draft updated.");
    } catch {
      setError("We couldn’t update your draft. Please try again.");
    } finally {
      requestInFlight.current = false;
      setBusy(null);
    }
  }

  function cancelEdit() {
    if (!draft || requestInFlight.current) return;
    setFields(draftFields(draft));
    setEditing(false);
    setError("");
    setMessage("");
  }

  async function generate() {
    if (editing || requestInFlight.current) return;
    requestInFlight.current = true;
    setError("");
    setMessage("");
    try {
      const saved = await ensureDraft();
      if (!saved) return;
      setBusy("generating");
      const result = await generateDraft(saved.id);
      if (result.error) setError(result.error);
      else if (result.generation) {
        setGeneration(result.generation);
        window.history.replaceState(null, "", `/drafts/${saved.id}`);
        setMessage("Reply ready. Review it before sending.");
      }
    } catch {
      setError("The reply could not be generated. Please try again.");
    } finally {
      requestInFlight.current = false;
      setBusy(null);
    }
  }

  return <>
    <div className="page-heading composer-heading">
      <h1 className="heading-with-icon"><Icon name={draft ? "drafts" : "mail"} size={27} />{draft ? "Saved draft" : "Write a reply"}</h1>
      <div className="composer-top-actions">
        {draft ? <>
          <span className="status-pill neutral">{editing ? "Editing" : "Saved"}</span>
          {editing ? <>
            <button className="button secondary" type="button" disabled={!!busy} onClick={cancelEdit}>Cancel</button>
            <button className="button" type="button" disabled={!!busy} onClick={() => void saveChanges()}><Icon name="save" size={17} />{busy === "saving" ? "Saving…" : "Save changes"}</button>
          </> : <>
            <button className="button secondary" type="button" disabled={!!busy} onClick={() => { setEditing(true); setError(""); setMessage(""); }}><Icon name="edit" size={17} />Edit draft</button>
            <Link href="/" className="button secondary"><Icon name="plus" size={17} />New draft</Link>
          </>}
        </>
          : <button className="button secondary" type="button" disabled={!!busy} onClick={() => void saveOnly()}><Icon name="save" size={17} />{busy === "saving" ? "Saving…" : "Save draft"}</button>}
      </div>
    </div>
    <form className="reply-workspace" onSubmit={(event) => { event.preventDefault(); if (editing) void saveChanges(); else void generate(); }}>
      <div className="composer-subject">
        <label htmlFor="subject">Subject <span className="optional">Optional</span></label>
        <input id="subject" name="subject" placeholder="Meeting request" maxLength={fieldLimits.subject}
          value={fields.subject} readOnly={!!draft && !editing} onChange={(event) => update("subject", event.target.value)} />
      </div>
      <div className="composer-columns">
        <section className="source-pane" aria-labelledby="incoming-heading">
          <h2 id="incoming-heading">Incoming email</h2>
          <label htmlFor="email_body" className="sr-only">Email body</label>
          <textarea id="email_body" name="email_body" placeholder="Paste the email you’re replying to…" rows={8}
            required maxLength={fieldLimits.email_body} value={fields.email_body} readOnly={!!draft && !editing}
            onChange={(event) => update("email_body", event.target.value)} />
          <div className="instructions-area">
            <label htmlFor="instructions">Reply instructions</label>
            <textarea id="instructions" name="instructions" placeholder="What should your reply say?" rows={3}
              required maxLength={fieldLimits.instructions} value={fields.instructions} readOnly={!!draft && !editing}
              onChange={(event) => update("instructions", event.target.value)} />
          </div>
          <div className="preferences-toolbar">
            <div className="preference-control tone-control"><label htmlFor="tone">Tone</label><span className="select-wrap">
              <select id="tone" name="tone" value={fields.tone} disabled={!!draft && !editing}
                onChange={(event) => update("tone", event.target.value)}>
                {tones.map((tone) => <option key={tone} value={tone}>{titleCase(tone)}</option>)}
              </select><Icon name="chevron-down" size={16} /></span></div>
            <div className="preference-control length-control"><label htmlFor="length">Length</label><span className="select-wrap">
              <select id="length" name="length" aria-label="Response length" value={fields.length} disabled={!!draft && !editing}
                onChange={(event) => update("length", event.target.value)}>
                {lengths.map((length) => <option key={length} value={length}>{titleCase(length)}</option>)}
              </select><Icon name="chevron-down" size={16} /></span></div>
            <button className="button generate-button" type="submit" disabled={!!busy || editing}>
              <Icon name="sparkles" size={17} />
              {busy === "saving" ? "Saving…" : busy === "generating" ? "Generating…" : error ? "Try again" : generation ? "Regenerate" : "Generate reply"}
            </button>
          </div>
        </section>
        <section className="reply-pane" aria-labelledby="reply-heading">
          <h2 id="reply-heading">Your reply</h2>
          <div className="reply-pane-content">
            {historyError && !generation && <p className="feedback error-message" role="alert">Saved replies couldn’t load. Refresh to try again.</p>}
            {error && <p className="feedback error-message" role="alert">{error}</p>}
            {message && <p className="feedback success-message" role="status">{message}</p>}
            {busy ? <ReplySkeleton phase={busy} /> : generation ? <>
              {generation.warnings.length > 0 && <div className="reply-warnings" role="status">
                <strong>Check before sending</strong>
                <ul>{generation.warnings.map((warning, index) => <li key={index}>{warning}</li>)}</ul>
              </div>}
              <ReplyEditor key={generation.id} draftId={draft!.id} generation={generation} />
            </> : error ? <div className="empty-reply"><Icon name="reply" size={24} /><h3>Reply not generated</h3><p>Review the error, then try again.</p></div>
              : <div className="empty-reply"><Icon name="mail" size={24} /><h3>Ready to generate</h3><p>Your reply will appear here.</p></div>}
          </div>
        </section>
      </div>
    </form>
  </>;
}

function ReplySkeleton({ phase }: { phase: "saving" | "generating" }) {
  return <div className="reply-loading" role="status" aria-live="polite">
    <div className="loading-intro">
      <span className="loading-icon"><Icon name="sparkles" size={21} /></span>
      <div><h3>{phase === "saving" ? "Saving your draft..." : "Generating your reply..."}</h3>
        <p>{phase === "saving" ? "Getting your email ready." : "This may take a moment. Your reply will appear here."}</p></div>
    </div>
    <div className="loading-preview" aria-hidden="true">
      <span className="skeleton-line short" />
      <span className="skeleton-line" />
      <span className="skeleton-line" />
      <span className="skeleton-line medium" />
      <span className="skeleton-line short" />
    </div>
  </div>;
}

function titleCase(value: string) {
  return value.charAt(0).toUpperCase() + value.slice(1);
}

function draftFields(draft: Draft) {
  return {
    subject: draft.subject ?? "",
    email_body: draft.email_body,
    instructions: draft.instructions,
    tone: draft.tone,
    length: draft.length,
  };
}

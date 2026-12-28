"use client";

import { useActionState, useState } from "react";
import { saveDraft } from "./actions";
import { fieldLimits, lengths, tones } from "./draft-fields";

export function DraftForm() {
  const [state, action, pending] = useActionState(saveDraft, null);
  const [fields, setFields] = useState({
    subject: "", email_body: "", instructions: "", tone: "professional", length: "medium",
  });

  function update(field: keyof typeof fields, value: string) {
    setFields((previous) => ({ ...previous, [field]: value }));
  }

  return (
    <form action={action} className="card draft-form">
      <section className="form-section" aria-labelledby="email-heading">
        <h2 id="email-heading">Incoming email</h2>
        <label htmlFor="subject">Subject <span className="optional">Optional</span></label>
        <input id="subject" name="subject" placeholder="e.g. Meeting request" maxLength={fieldLimits.subject}
          value={fields.subject} onChange={(event) => update("subject", event.target.value)} />
        <label htmlFor="email_body">Email body</label>
        <textarea id="email_body" name="email_body" placeholder="Paste the email you’re replying to…"
          rows={7} required maxLength={fieldLimits.email_body} value={fields.email_body}
          onChange={(event) => update("email_body", event.target.value)} />
      </section>
      <section className="form-section" aria-labelledby="reply-heading">
        <h2 id="reply-heading">Reply preferences</h2>
        <label htmlFor="instructions">Reply instructions</label>
        <textarea id="instructions" name="instructions" placeholder="e.g. Politely decline and suggest another time."
          rows={3} required maxLength={fieldLimits.instructions} value={fields.instructions}
          onChange={(event) => update("instructions", event.target.value)} />
        <div className="field-grid">
          <div>
            <label htmlFor="tone">Tone</label>
            <select id="tone" name="tone" value={fields.tone} onChange={(event) => update("tone", event.target.value)}>
              {tones.map((tone) => <option key={tone} value={tone}>{titleCase(tone)}</option>)}
            </select>
          </div>
          <div>
            <label htmlFor="length">Response length</label>
            <select id="length" name="length" value={fields.length} onChange={(event) => update("length", event.target.value)}>
              {lengths.map((length) => <option key={length} value={length}>{titleCase(length)}</option>)}
            </select>
          </div>
        </div>
      </section>
      <div className="form-footer">
        {state?.error && <p className="error-message" role="alert">{state.error}</p>}
        <button className="button" disabled={pending}>{pending ? "Saving…" : "Save draft"}</button>
      </div>
    </form>
  );
}

function titleCase(value: string) {
  return value.charAt(0).toUpperCase() + value.slice(1);
}

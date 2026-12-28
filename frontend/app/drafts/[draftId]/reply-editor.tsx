"use client";

import { useRouter } from "next/navigation";
import { useState, useTransition } from "react";
import type { Generation } from "../../draft-fields";
import { saveReply } from "./generation-action";
import { Icon } from "../../icons";

export function ReplyEditor({ draftId, generation }: { draftId: string; generation: Generation }) {
  const router = useRouter();
  const [subject, setSubject] = useState(generation.edited_subject ?? generation.subject ?? "");
  const [body, setBody] = useState(generation.edited_body ?? generation.body);
  const [pending, startTransition] = useTransition();
  const [message, setMessage] = useState("");

  function save() {
    setMessage("");
    startTransition(async () => {
      const result = await saveReply(draftId, generation.id, subject, body);
      setMessage(result.error ?? "Changes saved.");
      if (!result.error) router.refresh();
    });
  }

  async function copy() {
    try {
      await navigator.clipboard.writeText(body);
      setMessage("Reply copied.");
    } catch {
      setMessage("Couldn’t copy the reply. Select the text and copy it manually.");
    }
  }

  return (
    <div className="reply-editor">
      <div className="reply-subject-row"><label htmlFor="reply-subject">Subject</label>
        <input id="reply-subject" aria-label="Reply subject" value={subject} maxLength={255} onChange={(event) => setSubject(event.target.value)} />
      </div>
      <label htmlFor="reply-body" className="sr-only">Reply body</label>
      <textarea id="reply-body" rows={8} value={body} maxLength={10_000} onChange={(event) => setBody(event.target.value)} />
      <div className="editor-actions">
        <button className="button secondary" type="button" onClick={() => void copy()}><Icon name="copy" size={17} />Copy reply</button>
        <button className="button" type="button" disabled={pending} onClick={save}><Icon name="save" size={17} />{pending ? "Saving…" : "Save changes"}</button>
      </div>
      {message && <p role={message.startsWith("Couldn’t") ? "alert" : "status"} className={message.startsWith("Couldn’t") ? "error-message" : "success-message"}>{message}</p>}
    </div>
  );
}

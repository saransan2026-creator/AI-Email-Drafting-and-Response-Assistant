"use server";

import { redirect } from "next/navigation";
import { draftRequest } from "./backend";
import type { Draft } from "./draft-fields";

type FormState = { error: string } | null;

export async function saveDraft(_previous: FormState, data: FormData): Promise<FormState> {
  const subject = String(data.get("subject") ?? "").trim();
  const emailBody = String(data.get("email_body") ?? "").trim();
  const instructions = String(data.get("instructions") ?? "").trim();

  if (!emailBody || !instructions) {
    return { error: "Enter the incoming email and your reply instructions." };
  }

  let draft: Draft;
  try {
    const response = await draftRequest("", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        subject: subject || null,
        email_body: emailBody,
        instructions,
        tone: data.get("tone"),
        length: data.get("length"),
      }),
    });
    if (response.status === 422) {
      return { error: "Check the email text, instructions, tone, and length, then try again." };
    }
    if (!response.ok) throw new Error("Draft creation failed");
    draft = await response.json();
  } catch {
    return { error: "We couldn’t save your draft. Try again in a moment." };
  }

  redirect(`/drafts/${draft.id}`);
}

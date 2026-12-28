"use server";

import { draftRequest } from "./backend";
import type { Draft, DraftInput } from "./draft-fields";

export async function createDraft(input: DraftInput): Promise<{ draft?: Draft; error?: string }> {
  const emailBody = input.email_body.trim();
  const instructions = input.instructions.trim();
  if (!emailBody || !instructions) {
    return { error: "Enter the incoming email and your reply instructions." };
  }
  try {
    const response = await draftRequest("", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ ...input, subject: input.subject?.trim() || null, email_body: emailBody, instructions }),
    });
    if (response.status === 422) return { error: "Check the email text, instructions, tone, and length, then try again." };
    if (!response.ok) throw new Error("Draft creation failed");
    return { draft: await response.json() };
  } catch {
    return { error: "We couldn’t save your draft. Try again in a moment." };
  }
}

export async function updateDraft(id: string, input: DraftInput): Promise<{ draft?: Draft; error?: string }> {
  const emailBody = input.email_body.trim();
  const instructions = input.instructions.trim();
  if (!emailBody || !instructions) {
    return { error: "Enter the incoming email and your reply instructions." };
  }
  try {
    const response = await draftRequest(`/${id}`, {
      method: "PUT",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ ...input, subject: input.subject?.trim() || null, email_body: emailBody, instructions }),
    });
    if (response.status === 422) return { error: "Check the email text, instructions, tone, and length, then try again." };
    if (response.status === 404) return { error: "This draft could not be found. Refresh the page and try again." };
    if (!response.ok) throw new Error("Draft update failed");
    return { draft: await response.json() };
  } catch {
    return { error: "We couldn’t update your draft. Try again in a moment." };
  }
}

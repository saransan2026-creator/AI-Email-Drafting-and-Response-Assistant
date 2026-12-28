"use server";

import { draftRequest } from "../../backend";
import type { Generation } from "../../draft-fields";

export async function generateDraft(draftId: string): Promise<{ error?: string; generation?: Generation }> {
  try {
    const response = await draftRequest(`/${draftId}/generate`, { method: "POST", signal: AbortSignal.timeout(150_000) });
    if (response.ok) return { generation: await response.json() };
    if ([429, 502, 503, 504].includes(response.status)) {
      const result = await response.json().catch(() => null);
      return { error: result?.detail || "The reply could not be generated. Please try again." };
    }
    return { error: "Couldn’t generate a reply right now." };
  } catch {
    return { error: "Couldn’t reach the backend. Please try again." };
  }
}

export async function saveReply(draftId: string, generationId: string, subject: string, body: string): Promise<{ error?: string }> {
  if (!body.trim()) return { error: "Enter a reply before saving." };
  try {
    const response = await draftRequest(`/${draftId}/generations/${generationId}`, {
      method: "PATCH",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ subject: subject.trim() || null, body: body.trim() }),
    });
    if (response.ok) return {};
    return { error: "Couldn’t save your changes. Please try again." };
  } catch {
    return { error: "Couldn’t reach the backend. Please try again." };
  }
}

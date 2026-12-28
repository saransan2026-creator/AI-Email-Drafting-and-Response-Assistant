export const tones = ["professional", "friendly", "formal", "concise", "empathetic", "assertive", "apologetic"] as const;
export const lengths = ["short", "medium", "long"] as const;

export const fieldLimits = { subject: 255, email_body: 20_000, instructions: 4_000 } as const;

export type DraftInput = {
  subject: string | null;
  email_body: string;
  instructions: string;
  tone: (typeof tones)[number];
  length: (typeof lengths)[number];
};

export type Draft = DraftInput & { id: string; created_at: string };

export type Generation = {
  id: string;
  draft_id: string;
  subject: string | null;
  body: string;
  edited_subject: string | null;
  edited_body: string | null;
  warnings: string[];
  model_name: string;
  provider: string | null;
  created_at: string;
};

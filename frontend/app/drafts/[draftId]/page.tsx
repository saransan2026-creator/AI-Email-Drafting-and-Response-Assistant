import Link from "next/link";
import { notFound } from "next/navigation";
import { draftRequest } from "../../backend";
import { DraftForm } from "../../draft-form";
import type { Draft, Generation } from "../../draft-fields";

const uuid = /^[\da-f]{8}-[\da-f]{4}-[\da-f]{4}-[\da-f]{4}-[\da-f]{12}$/i;

export default async function SavedDraft({ params, searchParams }: {
  params: Promise<{ draftId: string }>;
  searchParams: Promise<{ generation?: string }>;
}) {
  const { draftId } = await params;
  const { generation: selectedGenerationId } = await searchParams;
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

  let generations: Generation[] = [];
  let historyError = false;
  try {
    const generationResponse = await draftRequest(`/${draftId}/generations`);
    if (generationResponse.ok) generations = await generationResponse.json();
    else historyError = true;
  } catch {
    historyError = true;
  }

  return <DraftForm initialDraft={draft} initialGeneration={generations.find((item) => item.id === selectedGenerationId) ?? generations[0] ?? null} historyError={historyError} />;
}

export function draftRequest(path = "", options?: RequestInit) {
  const base = (process.env.BACKEND_URL || "http://127.0.0.1:8000").replace(/\/+$/, "");
  return fetch(`${base}/api/v1/drafts${path}`, {
    ...options,
    cache: "no-store",
    signal: AbortSignal.timeout(10_000),
  });
}

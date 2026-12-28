export function apiRequest(path: string, options?: RequestInit) {
  const base = (process.env.BACKEND_URL || "http://127.0.0.1:8000").replace(/\/+$/, "");
  return fetch(`${base}/api/v1${path}`, {
    ...options,
    cache: "no-store",
    signal: options?.signal ?? AbortSignal.timeout(10_000),
  });
}

export function draftRequest(path = "", options?: RequestInit) {
  return apiRequest(`/drafts${path}`, options);
}

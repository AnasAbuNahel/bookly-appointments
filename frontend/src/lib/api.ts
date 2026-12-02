/**
 * API client. Sessions live in httpOnly cookies set by Flask-JWT-Extended; unsafe
 * requests echo the readable CSRF cookie in X-CSRF-TOKEN (double-submit pattern).
 */
const BASE = import.meta.env.VITE_API_URL ?? "/api";

export class ApiError extends Error {
  constructor(
    public status: number,
    message: string,
  ) {
    super(message);
  }
}

export function getCookie(name: string): string | null {
  const m = document.cookie.match(new RegExp(`(?:^|; )${name}=([^;]*)`));
  return m ? decodeURIComponent(m[1]) : null;
}

export function csrfHeaders(kind: "access" | "refresh" = "access"): Record<string, string> {
  const token = getCookie(`csrf_${kind}_token`);
  return token ? { "X-CSRF-TOKEN": token } : {};
}

let refreshing: Promise<boolean> | null = null;
export function refreshSession(): Promise<boolean> {
  refreshing ??= fetch(`${BASE}/auth/refresh`, { method: "POST", credentials: "include", headers: csrfHeaders("refresh") })
    .then((r) => r.ok)
    .catch(() => false)
    .finally(() => setTimeout(() => (refreshing = null), 0));
  return refreshing;
}

type Options = { method?: string; body?: unknown; form?: FormData; retried?: boolean };

export async function api<T>(path: string, opts: Options = {}): Promise<T> {
  const method = opts.method ?? "GET";
  const headers: Record<string, string> = { Accept: "application/json", ...(method === "GET" ? {} : csrfHeaders()) };
  if (opts.body !== undefined) headers["Content-Type"] = "application/json";
  const res = await fetch(`${BASE}${path}`, {
    method,
    headers,
    credentials: "include",
    body: opts.form ?? (opts.body !== undefined ? JSON.stringify(opts.body) : undefined),
  });
  if (res.status === 401 && !opts.retried && !path.startsWith("/auth/")) {
    if (await refreshSession()) return api<T>(path, { ...opts, retried: true });
  }
  if (res.status === 204) return undefined as T;
  const data = await res.json().catch(() => ({}));
  if (!res.ok) throw new ApiError(res.status, data.error ?? `Request failed (${res.status})`);
  return data as T;
}

export const apiBase = BASE;

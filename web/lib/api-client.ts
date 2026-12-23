import type { ApiErrorBody } from "@/types/domain";

const API_BASE = process.env.NEXT_PUBLIC_API_BASE ?? "/api/backend";

export class ApiError extends Error {
  status: number;

  constructor(status: number, message: string) {
    super(message);
    this.name = "ApiError";
    this.status = status;
  }
}

const SERVER_ERROR_MESSAGE = "AccountIQ could not complete this request. Please try again in a moment.";
const CONNECTION_ERROR_MESSAGE = "AccountIQ could not reach the service. Check your connection and try again.";

function inputErrorMessage(detail: unknown): string | null {
  if (typeof detail === "string") return detail;
  if (!Array.isArray(detail)) return null;
  const messages = detail.slice(0, 3).flatMap((entry: unknown) => {
    if (!entry || typeof entry !== "object") return [];
    const issue = entry as { loc?: unknown; type?: unknown };
    const field = Array.isArray(issue.loc)
      ? [...issue.loc].reverse().find((part) => typeof part === "string"
        && !["body", "query", "path", "header"].includes(part) && /^[a-zA-Z][a-zA-Z0-9_]{0,60}$/.test(part))
      : undefined;
    const label = typeof field === "string" ? field.replace(/_pct$/, " (%)").replace(/_/g, " ") : "Input";
    const reason = issue.type === "missing" ? "is required"
      : typeof issue.type === "string" && /^(float|int|decimal)_/.test(issue.type) ? "must be a valid number"
        : issue.type === "date_from_datetime_parsing" || issue.type === "date_parsing" || issue.type === "date_type"
          ? "must be a valid date" : "needs a valid value";
    return [`${label.charAt(0).toUpperCase()}${label.slice(1)} ${reason}.`];
  });
  if (!messages.length) return null;
  return messages.join(" ") + (detail.length > 3 ? " Check the remaining fields too." : "");
}

async function apiResponse(path: string, init: RequestInit = {}): Promise<Response> {
  let response: Response;
  try {
    response = await fetch(`${API_BASE}${path}`, {
      ...init,
      // Authenticated financial data and report status must always be read
      // fresh. In particular, status polling must not reuse an earlier GET.
      cache: "no-store",
      credentials: "include",
    });
  } catch {
    throw new ApiError(503, CONNECTION_ERROR_MESSAGE);
  }

  if (!response.ok) {
    if (response.status >= 500) {
      throw new ApiError(response.status, SERVER_ERROR_MESSAGE);
    }
    let message = response.status === 422 ? "Check the entered information and try again." : `${response.status} ${response.statusText}`;
    try {
      const body = (await response.clone().json()) as ApiErrorBody | null;
      message = inputErrorMessage(body?.detail) ?? message;
    } catch {
      if (response.headers.get("Content-Type")?.toLowerCase().startsWith("text/plain")) {
        const text = await response.text();
        if (text && text.length <= 300) message = text;
      }
    }
    throw new ApiError(response.status, message);
  }

  return response;
}

export async function apiFetch<T>(path: string, init: RequestInit = {}): Promise<T> {
  const response = await apiResponse(path, init);
  if (response.status === 204) return undefined as T;
  return (await response.json()) as T;
}

export function postForm<T>(path: string, body: FormData, signal?: AbortSignal): Promise<T> {
  return apiFetch<T>(path, { method: "POST", body, signal });
}

export function postJson<T>(path: string, body: unknown): Promise<T> {
  return apiFetch<T>(path, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(body),
  });
}

export async function postDownload(path: string, body: unknown): Promise<Blob> {
  const response = await apiResponse(path, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(body),
  });
  return response.blob();
}

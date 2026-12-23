import { headers } from "next/headers";

const FASTAPI_ORIGIN = process.env.FASTAPI_ORIGIN ?? "http://127.0.0.1:8765";

export class ServerApiError extends Error {
  constructor(public status: number) {
    super(`FastAPI request failed: ${status}`);
    this.name = "ServerApiError";
  }
}

export async function serverApiFetch<T>(path: string): Promise<T> {
  const incoming = await headers();
  const cookie = incoming.get("cookie") ?? "";

  const response = await fetch(`${FASTAPI_ORIGIN}${path}`, {
    headers: { cookie },
    cache: "no-store",
    signal: AbortSignal.timeout(10_000),
  });

  if (!response.ok) {
    throw new ServerApiError(response.status);
  }

  return (await response.json()) as T;
}

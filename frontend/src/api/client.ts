import type { ApiErrorBody, ValidationError } from "@/types/api";

export class ApiError extends Error {
  constructor(
    public readonly status: number,
    message: string,
  ) {
    super(message);
  }
}

function extractDetail(body: ApiErrorBody): string {
  if (typeof body.detail === "string") return body.detail;
  return (body.detail as ValidationError[]).map((e) => e.msg).join("; ");
}

export async function apiRequest<T>(path: string, init?: RequestInit): Promise<T> {
  const res = await fetch(path, {
    headers: { "Content-Type": "application/json", ...init?.headers },
    ...init,
  });
  if (!res.ok) {
    const body: ApiErrorBody = await res.json().catch(() => ({ detail: res.statusText }));
    throw new ApiError(res.status, extractDetail(body));
  }
  return res.json() as Promise<T>;
}

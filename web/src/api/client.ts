/** The only place the app talks HTTP. */

const UNAUTHORIZED = 401;

export class ApiError extends Error {
  constructor(
    message: string,
    readonly status?: number,
  ) {
    super(message);
  }
}

export type Query = Record<string, string | number | undefined>;

interface RequestOptions {
  method?: "GET" | "POST" | "PUT" | "PATCH" | "DELETE";
  body?: unknown;
  query?: Query;
}

let token: string | null = null;
let onSessionExpired: () => void = () => {};

export function setToken(value: string | null): void {
  token = value;
}

export function setSessionExpiredHandler(handler: () => void): void {
  onSessionExpired = handler;
}

export async function request<T>(path: string, options: RequestOptions = {}): Promise<T> {
  const { method = "GET", body, query } = options;
  const headers: Record<string, string> = {};
  if (token) headers.Authorization = `Bearer ${token}`;
  if (body !== undefined) headers["Content-Type"] = "application/json";

  let response: Response;
  try {
    response = await fetch(path + queryString(query), {
      method,
      headers,
      body: body === undefined ? undefined : JSON.stringify(body),
    });
  } catch {
    throw new ApiError("Cannot reach the server.");
  }

  const data: unknown = await response.json().catch(() => null);
  if (response.ok) return data as T;
  if (response.status === UNAUTHORIZED && token) onSessionExpired();
  throw new ApiError(errorMessage(data, response.status), response.status);
}

function queryString(query: Query = {}): string {
  const params = new URLSearchParams();
  for (const [name, value] of Object.entries(query)) {
    if (value !== undefined && value !== "") params.set(name, String(value));
  }
  const text = params.toString();
  return text && `?${text}`;
}

function errorMessage(data: unknown, status: number): string {
  if (data && typeof data === "object" && "error" in data) return String(data.error);
  return `Server error (HTTP ${status}).`;
}

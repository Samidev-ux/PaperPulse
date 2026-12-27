import { vi } from "vitest";

export interface FakeReply {
  status?: number;
  body: unknown;
}

/** Stands in for the server: replies by "METHOD /path" and records what was asked. */
export function fakeServer(replies: Record<string, FakeReply>) {
  const requests: { key: string; url: string; body: unknown }[] = [];
  vi.stubGlobal("fetch", async (url: string, init: RequestInit = {}) => {
    const key = `${init.method ?? "GET"} ${url.split("?")[0]}`;
    requests.push({ key, url, body: init.body ? JSON.parse(String(init.body)) : undefined });
    const reply = replies[key] ?? { status: 404, body: { error: `No fake for ${key}` } };
    return new Response(JSON.stringify(reply.body), { status: reply.status ?? 200 });
  });
  return requests;
}

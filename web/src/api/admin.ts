import { request } from "./client";
import type { Category, FetchLog, Message, Page, Source, SourceChanges } from "./types";

export function listSources(): Promise<Page<Source>> {
  return request("/api/admin/sources");
}

export function updateSource(sourceId: number, changes: SourceChanges): Promise<Source> {
  return request(`/api/admin/sources/${sourceId}`, { method: "PUT", body: changes });
}

export function addCategory(
  name: string,
  sourceCodes: string[],
  keywords: string[],
): Promise<Category> {
  return request("/api/admin/categories", {
    method: "POST",
    body: { name, sourceCodes, keywords },
  });
}

export function startFetch(): Promise<Message> {
  return request("/api/admin/fetch", { method: "POST" });
}

export function listFetchLogs(page: number): Promise<Page<FetchLog>> {
  return request("/api/admin/fetch-logs", { query: { page } });
}

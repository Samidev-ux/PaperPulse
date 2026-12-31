import { request } from "./client";
import type { Message, Page, ReadingItem, ReadingStatus } from "./types";

export function listReadingList(status: string, page: number): Promise<Page<ReadingItem>> {
  return request("/api/reading-list", { query: { status, page } });
}

export function savePaper(paperId: number): Promise<Message> {
  return request("/api/reading-list", { method: "POST", body: { paperId } });
}

export function changeStatus(paperId: number, status: ReadingStatus): Promise<Message> {
  return request(`/api/reading-list/${paperId}`, { method: "PATCH", body: { status } });
}

export function removeSaved(paperId: number): Promise<Message> {
  return request(`/api/reading-list/${paperId}`, { method: "DELETE" });
}

import { request } from "./client";
import type { Message, Page, Paper, PaperDetail, PaperSort, ReactionKind } from "./types";

export const PAPERS_PER_PAGE = 10;

export interface PaperQuery {
  q?: string;
  from?: string;
  to?: string;
  addedOn?: string;
  categoryId?: string;
  sort: PaperSort;
  page: number;
}

export function searchPapers(query: PaperQuery): Promise<Page<Paper>> {
  return request("/api/papers", { query: { ...query, pageSize: PAPERS_PER_PAGE } });
}

export function getPaper(paperId: number): Promise<PaperDetail> {
  return request(`/api/papers/${paperId}`);
}

export function ratePaper(paperId: number, stars: number, review: string): Promise<Message> {
  return request(`/api/papers/${paperId}/rating`, { method: "PUT", body: { stars, review } });
}

export function reactToPaper(paperId: number, kind: ReactionKind): Promise<Message> {
  return request(`/api/papers/${paperId}/reaction`, { method: "PUT", body: { kind } });
}

export function removeRating(paperId: number): Promise<Message> {
  return request(`/api/papers/${paperId}/rating`, { method: "DELETE" });
}

export function removeReaction(paperId: number): Promise<Message> {
  return request(`/api/papers/${paperId}/reaction`, { method: "DELETE" });
}

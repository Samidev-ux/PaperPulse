import { request } from "./client";
import type { Page, Paper, PaperDetail, PaperSort } from "./types";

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

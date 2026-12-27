import { request } from "./client";
import type { Category, Page } from "./types";

const ALL_ON_ONE_PAGE = 100;

export async function listCategories(): Promise<Category[]> {
  const page = await request<Page<Category>>("/api/categories", {
    query: { pageSize: ALL_ON_ONE_PAGE },
  });
  return page.items;
}

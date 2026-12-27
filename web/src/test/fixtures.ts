import type { PaperDetail } from "../api/types";

export const PAPER: PaperDetail = {
  paperId: 7,
  title: "Language agents",
  category: "NLP",
  publishedAt: "2026-12-24T10:00:00+00:00",
  citationCount: 3,
  averageStars: null,
  ratingCount: 0,
  likes: 0,
  dislikes: 0,
  authors: ["A. Author"],
  abstract: "An abstract.",
  summary: "A summary.",
  paperUrl: "https://arxiv.org/abs/1",
  myStars: null,
  myReview: null,
  myReaction: null,
  readingStatus: null,
};

export function pageOf<T>(items: T[], total = items.length) {
  return { items, total, page: 1, pageSize: 10 };
}

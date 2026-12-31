/** Shapes of the server's JSON. They mirror server/api/schemas and server/domain/enums. */

export type Role = "ADMIN" | "USER";

export interface Session {
  token: string;
  role: Role;
  username: string;
}

export interface Message {
  message: string;
}

export interface Page<T> {
  items: T[];
  total: number;
  page: number;
  pageSize: number;
}

export interface Category {
  categoryId: number;
  name: string;
  sourceCodes: string[];
  keywords: string[];
}

export type PaperSort = "relevant" | "top_rated" | "most_cited" | "newest";
export type ReactionKind = "LIKE" | "DISLIKE";
export type ReadingStatus = "UNREAD" | "READING" | "DONE";

export interface Paper {
  paperId: number;
  title: string;
  category: string;
  publishedAt: string;
  citationCount: number;
  averageStars: number | null;
  ratingCount: number;
  likes: number;
  dislikes: number;
}

export interface PaperDetail extends Paper {
  authors: string[];
  abstract: string;
  summary: string;
  paperUrl: string;
  myStars: number | null;
  myReview: string | null;
  myReaction: ReactionKind | null;
  readingStatus: ReadingStatus | null;
}

export interface ReadingItem {
  paperId: number;
  title: string;
  status: ReadingStatus;
  savedAt: string;
}

export interface Alert {
  notificationId: number;
  paperId: number | null;
  message: string;
  createdAt: string;
  isRead: boolean;
}

export interface Preferences {
  categoryIds: number[];
  keywords: string[];
  emailEnabled: boolean;
}

export interface SavedPreferences extends Preferences {
  emailVerified: boolean;
}

export interface Source {
  sourceId: number;
  name: string;
  kind: "PAPERS" | "CITATIONS";
  baseUrl: string;
  apiKey: string;
  isActive: boolean;
  lastStatus: "NEVER_RUN" | "OK" | "FAILED" | "AUTH_FAILED";
  lastAccessedAt: string | null;
  pausedUntil: string | null;
}

export interface SourceChanges {
  apiKey?: string;
  baseUrl?: string;
  isActive?: boolean;
}

export interface FetchLog {
  fetchLogId: number;
  sourceId: number;
  trigger: "ADMIN" | "SCHEDULER" | "STARTUP";
  status: "RUNNING" | "SUCCEEDED" | "FAILED" | "INTERRUPTED";
  startedAt: string;
  finishedAt: string | null;
  papersAdded: number;
  papersSkipped: number;
  errorMessage: string | null;
}

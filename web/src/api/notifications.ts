import { request } from "./client";
import type { Alert, Message, Page, Preferences, SavedPreferences } from "./types";

export function listAlerts(page: number): Promise<Page<Alert>> {
  return request("/api/notifications", { query: { page } });
}

export function markRead(notificationIds: number[]): Promise<Message> {
  return request("/api/notifications/read", { method: "POST", body: { notificationIds } });
}

export function getPreferences(): Promise<SavedPreferences> {
  return request("/api/notifications/preferences");
}

export function savePreferences(preferences: Preferences): Promise<unknown> {
  return request("/api/notifications/preferences", { method: "PUT", body: preferences });
}

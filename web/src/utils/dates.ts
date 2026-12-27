/** How values from the server are shown. Dates are UTC, like the server's. */

export function formatDate(timestamp: string): string {
  return timestamp.slice(0, 10);
}

export function formatDateTime(timestamp: string | null): string {
  return timestamp ? timestamp.slice(0, 16).replace("T", " ") : "never";
}

export function todayUtc(): string {
  return new Date().toISOString().slice(0, 10);
}

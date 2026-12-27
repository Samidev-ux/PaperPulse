import type { ReadingStatus } from "../api/types";

export const STATUS_LABELS: Record<ReadingStatus, string> = {
  UNREAD: "Unread",
  READING: "Reading",
  DONE: "Done",
};

/** The one change allowed from each status; mirrors server/domain/reading_rules.py. */
export const NEXT_STEP: Record<ReadingStatus, { status: ReadingStatus; label: string }> = {
  UNREAD: { status: "READING", label: "Start reading" },
  READING: { status: "DONE", label: "Mark as done" },
  DONE: { status: "READING", label: "Read again" },
};

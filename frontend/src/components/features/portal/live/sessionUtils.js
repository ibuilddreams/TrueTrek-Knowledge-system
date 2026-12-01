// Shared formatting for session cards. The backend already decides a
// session's UPCOMING/LIVE/ENDED state (live_sessions/services.py::live_state)
// — these helpers only present it, so the client never re-derives a state the
// server is authoritative on.

import { formatTime, formatWeekdayDate } from "@/lib/datetime";

export const LIVE_STATE_TONE = {
  LIVE: "bg-cn-p-bad-bg text-cn-p-bad border-transparent",
  UPCOMING: "bg-cn-p-warn-bg text-cn-p-warn border-transparent",
  ENDED: "bg-cn-p-neutral-bg text-cn-p-ink-2 border-transparent",
  CANCELLED: "bg-cn-p-neutral-bg text-cn-p-ink-2 border-transparent",
};

// Solid fill for the small square/dot that marks a session on the calendar
// grid, where a tinted badge would be too faint to read at 6px.
export const LIVE_STATE_DOT = {
  LIVE: "bg-cn-p-bad",
  UPCOMING: "bg-cn-p-warn",
  ENDED: "bg-cn-p-muted/70",
  CANCELLED: "bg-cn-p-muted/50",
};

export const LIVE_STATE_LABEL = {
  LIVE: "Live now",
  UPCOMING: "Upcoming",
  ENDED: "Ended",
  CANCELLED: "Cancelled",
};

// Both read the programme's clock rather than the viewer's (`lib/datetime.js`),
// so one drop-in session reads as the same date and the same hour to every
// student looking at it, wherever they are.
export function formatSessionDate(isoString) {
  return formatWeekdayDate(isoString);
}

export function formatSessionTime(isoString) {
  return formatTime(isoString);
}

/** "in 3 days" / "in 2 hours" / "in 12 min" — null once the moment has passed. */
export function formatCountdown(isoString) {
  if (!isoString) return null;
  const target = new Date(isoString).getTime();
  if (Number.isNaN(target)) return null;

  const diffMs = target - Date.now();
  if (diffMs <= 0) return null;

  const minutes = Math.round(diffMs / 60000);
  if (minutes < 60) return `in ${minutes} min`;

  const hours = Math.round(minutes / 60);
  if (hours < 24) return `in ${hours} hour${hours === 1 ? "" : "s"}`;

  const days = Math.round(hours / 24);
  return `in ${days} day${days === 1 ? "" : "s"}`;
}

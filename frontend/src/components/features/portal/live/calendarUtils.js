// Month-grid maths for the War Room Live calendar.
//
// Every day here is a day on the **programme's** calendar (`lib/datetime.js`
// — US Eastern), not the viewer's. The server only ever speaks UTC, and a
// drop-in session advertised for 9 PM ET has to sit in the same square for
// every student looking at it; read on each viewer's own clock it would hop
// a day for anybody far enough east, which is exactly the audience this
// calendar is for.
//
// Two kinds of value meet in this file and the distinction is load-bearing:
//
//   * an **instant** — a session's `scheduled_at`, an ISO string naming a
//     moment, which has to be asked which Eastern day it falls on; and
//   * a **day marker** — a `Date` at local midnight standing for one square
//     of the grid, whose year/month/day digits *are* the Eastern day and
//     whose instant means nothing.
//
// `dayMarker()` turns the first into the second, and everything the grid
// holds (the month cursor, the selection, "today", the focus date) is a
// marker. That is what lets the arithmetic below stay plain `Date`
// day-rollover maths — no date library is in the frontend's dependencies and
// this is the only screen that needs a calendar.

import { toZonedParts } from "@/lib/datetime";

export const WEEKDAY_LABELS = ["Sun", "Mon", "Tue", "Wed", "Thu", "Fri", "Sat"];

// A US calendar reads Sunday first, which is already what this grid does.

/** Formats a day marker by its own digits, with no timezone able to move it. */
function markerFormatter(options) {
  return new Intl.DateTimeFormat("en-US", { timeZone: "UTC", ...options });
}

/** A marker as the UTC-anchored date a `markerFormatter` can read safely. */
function markerAsUtc(marker) {
  return new Date(
    Date.UTC(marker.getFullYear(), marker.getMonth(), marker.getDate()),
  );
}

/**
 * The Eastern-time day an instant falls on, as a grid marker.
 *
 * Pass it anything: an ISO string, a `Date`, or a marker (which comes back
 * unchanged, because its digits already are the day).
 */
export function dayMarker(value) {
  const parts = toZonedParts(value);
  if (!parts) return null;
  return new Date(parts.year, parts.month - 1, parts.day);
}

/** Today, on the programme's calendar, as a grid marker. */
export function todayMarker() {
  return dayMarker(new Date());
}

/**
 * Milliseconds for a date-ish value, or null when there isn't one.
 *
 * The falsy guard is load-bearing: `new Date(null)` is not an invalid date, it
 * is the epoch — without it a session missing a `scheduled_at` would quietly
 * be filed under 1 January 1970 rather than dropped.
 */
function toTimestamp(value) {
  if (!value) return null;
  const time = value instanceof Date ? value.getTime() : new Date(value).getTime();
  return Number.isNaN(time) ? null : time;
}

/**
 * "2026-11-03" — the key both the grid and the groupings use.
 *
 * Takes a **day marker** and reads its digits straight off. An instant has to
 * be put through `dayMarker()` first, which is what decides the Eastern day;
 * doing it here as well would convert a marker a second time and slide the
 * whole grid by a day for anybody west of the programme's clock.
 */
export function toDayKey(marker) {
  if (!marker) return null;
  const date = marker instanceof Date ? marker : dayMarker(marker);
  if (!date || Number.isNaN(date.getTime())) return null;
  const month = String(date.getMonth() + 1).padStart(2, "0");
  const day = String(date.getDate()).padStart(2, "0");
  return `${date.getFullYear()}-${month}-${day}`;
}

export function startOfMonth(date) {
  return new Date(date.getFullYear(), date.getMonth(), 1);
}

export function addMonths(date, delta) {
  return new Date(date.getFullYear(), date.getMonth() + delta, 1);
}

export function isSameMonth(a, b) {
  return a.getFullYear() === b.getFullYear() && a.getMonth() === b.getMonth();
}

export function formatMonthLabel(marker) {
  return markerFormatter({ month: "long", year: "numeric" }).format(
    markerAsUtc(marker),
  );
}

export function formatDayHeading(marker) {
  return markerFormatter({
    weekday: "long",
    month: "long",
    day: "numeric",
  }).format(markerAsUtc(marker));
}

/**
 * Weeks of seven days covering `monthDate`, padded out with the neighbouring
 * months' days so every row is full. Only as many rows as the month actually
 * needs (4-6), so February doesn't leave an empty band under the grid.
 */
export function buildMonthWeeks(monthDate) {
  const first = startOfMonth(monthDate);
  const leading = first.getDay();
  const daysInMonth = new Date(first.getFullYear(), first.getMonth() + 1, 0).getDate();
  const weekCount = Math.ceil((leading + daysInMonth) / 7);

  const weeks = [];
  for (let week = 0; week < weekCount; week += 1) {
    const days = [];
    for (let weekday = 0; weekday < 7; weekday += 1) {
      days.push(
        // Day-of-month arithmetic rolls over month and year boundaries on its
        // own, so the leading/trailing cells need no special casing.
        new Date(first.getFullYear(), first.getMonth(), 1 - leading + week * 7 + weekday),
      );
    }
    weeks.push(days);
  }
  return weeks;
}

/**
 * `Map` of day key -> that day's sessions, earliest start first.
 *
 * The upcoming and past querysets are disjoint server-side, but they arrive as
 * two lists and are concatenated by the caller, so ids are de-duplicated here
 * rather than trusting that to stay true.
 */
export function groupSessionsByDay(sessions) {
  const byDay = new Map();
  const seen = new Set();

  (sessions || []).forEach((session) => {
    if (!session || seen.has(session.id)) return;
    // An instant, so it goes through `dayMarker` to be asked which Eastern
    // day it belongs to — the one thing the grid squares are keyed on.
    const key = toDayKey(dayMarker(session.scheduled_at));
    if (!key) return;
    seen.add(session.id);

    const bucket = byDay.get(key);
    if (bucket) bucket.push(session);
    else byDay.set(key, [session]);
  });

  byDay.forEach((bucket) => {
    bucket.sort((a, b) => toTimestamp(a.scheduled_at) - toTimestamp(b.scheduled_at));
  });

  return byDay;
}

/**
 * The day the calendar should open on: the next session that hasn't started
 * yet, falling back to the most recent one and then to today. Opening on an
 * empty current month would hide the very thing the calendar is here to show.
 */
export function findFocusDate(sessions) {
  const now = Date.now();
  let next = null;
  let latestPast = null;

  (sessions || []).forEach((session) => {
    const startedAt = toTimestamp(session?.scheduled_at);
    if (startedAt === null) return;

    if (startedAt >= now) {
      if (next === null || startedAt < next) next = startedAt;
    } else if (latestPast === null || startedAt > latestPast) {
      latestPast = startedAt;
    }
  });

  const chosen = next ?? latestPast;
  // Returned as a day marker, not the instant itself: it goes straight into
  // the grid's selection and month cursor, which hold days rather than times.
  return chosen === null ? null : dayMarker(new Date(chosen));
}

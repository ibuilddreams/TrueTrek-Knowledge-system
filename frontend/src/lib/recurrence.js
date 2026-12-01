/**
 * The repeat rule a scheduling form builds, and the dates it would produce.
 *
 * This is the browser's half of `backend/class_sessions/recurrence.py` and
 * must stay in step with it: the same weekday numbering, the same ceilings,
 * the same wall-clock stepping. **The server is authoritative** — it rebuilds
 * the list itself and the classes it writes are the answer. What this is for
 * is the preview under the form, which is the difference between a teacher
 * pressing "Schedule" on twelve classes they can see and pressing it on a
 * sentence they are hoping about.
 *
 * Dates are stepped on the programme's own clock (`lib/datetime.js`), never
 * by adding 24 hours to an instant: "every Monday at 5:00 PM ET" is a promise
 * about a clock on a wall, and the week the clocks change the two differ.
 */

import {
  daysInMonth,
  formatDateLong,
  fromZonedParts,
  toZonedParts,
} from "./datetime";

export const FREQUENCY = { NONE: "NONE", DAILY: "DAILY", WEEKLY: "WEEKLY" };
export const END_MODE = { COUNT: "COUNT", UNTIL: "UNTIL" };

/** Monday = 0 … Sunday = 6 — Python's `date.weekday()`, which is what the
 *  server reads. The calendar grid rotates them for display; the wire does not. */
export const WEEKDAYS = [
  { value: 0, short: "Mon", initial: "M" },
  { value: 1, short: "Tue", initial: "T" },
  { value: 2, short: "Wed", initial: "W" },
  { value: 3, short: "Thu", initial: "T" },
  { value: 4, short: "Fri", initial: "F" },
  { value: 5, short: "Sat", initial: "S" },
  { value: 6, short: "Sun", initial: "S" },
];

/** US calendars read Sunday first; the values underneath are unchanged. */
export const WEEKDAYS_SUNDAY_FIRST = [WEEKDAYS[6], ...WEEKDAYS.slice(0, 6)];

// Mirrors `recurrence.MAX_OCCURRENCES` / `MAX_HORIZON_DAYS` / `MAX_INTERVAL`.
export const MAX_OCCURRENCES = 100;
export const MAX_HORIZON_DAYS = 366;
export const MAX_INTERVAL = 12;

export const EMPTY_RECURRENCE = {
  frequency: FREQUENCY.NONE,
  interval: 1,
  weekdays: [],
  endMode: END_MODE.COUNT,
  count: 8,
  until: "",
};

export function repeats(rule) {
  return Boolean(rule) && rule.frequency !== FREQUENCY.NONE;
}

/** The form's state as the API's `recurrence` object, or null for a one-off. */
export function toPayload(rule) {
  if (!repeats(rule)) return null;
  const payload = {
    frequency: rule.frequency,
    interval: Number(rule.interval) || 1,
    end_mode: rule.endMode,
  };
  if (rule.frequency === FREQUENCY.WEEKLY) payload.weekdays = [...rule.weekdays].sort();
  if (rule.endMode === END_MODE.COUNT) payload.count = Number(rule.count) || 1;
  else payload.until = rule.until;
  return payload;
}

/**
 * Whatever is wrong with the rule, in one sentence — or null.
 *
 * The same refusals the server makes, so the form never offers a Schedule
 * button the API is going to reject. The server still checks: this is the
 * message, not the rule.
 */
export function validate(rule, startValue) {
  if (!repeats(rule)) return null;
  const start = parseDayParts(startValue);
  if (!start) return "Pick a start date and time before setting a repeat.";

  const interval = Number(rule.interval);
  if (!Number.isInteger(interval) || interval < 1) {
    return "Repeat every has to be a whole number of at least 1.";
  }
  if (interval > MAX_INTERVAL) return `Repeat at most every ${MAX_INTERVAL}.`;

  if (rule.endMode === END_MODE.COUNT) {
    const count = Number(rule.count);
    if (!Number.isInteger(count) || count < 1) {
      return "Number of classes has to be a whole number of at least 1.";
    }
    if (count > MAX_OCCURRENCES) {
      return `A repeating class can run for at most ${MAX_OCCURRENCES} sessions at a time.`;
    }
  } else {
    const until = parseDayParts(rule.until);
    if (!until) return "Pick the date the repeat ends on.";
    if (dayNumber(until) < dayNumber(start)) {
      return "The repeat has to end on or after the first class.";
    }
    if (daysBetween(start, until) > MAX_HORIZON_DAYS) {
      return "A repeating class can be scheduled up to a year ahead.";
    }
  }
  return null;
}

/**
 * Every start in the series, the first included, as `Date`s.
 *
 * `startValue` is the picker's `YYYY-MM-DDTHH:mm`, read as Eastern time.
 * Returns an empty list when the rule cannot produce anything yet, which is
 * what the form checks before drawing a preview.
 */
export function buildOccurrences(startValue, rule) {
  const start = parseDayParts(startValue);
  if (!start) return [];
  const firstInstant = fromZonedParts(start);
  if (!firstInstant) return [];
  if (!repeats(rule) || validate(rule, startValue)) return [firstInstant];

  const interval = Math.max(1, Number(rule.interval) || 1);
  const limit = horizon(start, rule);
  const cap =
    rule.endMode === END_MODE.COUNT
      ? Math.min(Math.max(1, Number(rule.count) || 1), MAX_OCCURRENCES)
      : MAX_OCCURRENCES;

  const days =
    rule.frequency === FREQUENCY.DAILY
      ? dailyDays(start, interval, cap, limit)
      : weeklyDays(start, rule, interval, cap, limit);

  const chosen = days.length ? days : [start];
  return chosen
    .map((day) => fromZonedParts({ ...day, hour: start.hour, minute: start.minute }))
    .filter(Boolean);
}

function dailyDays(start, interval, cap, limit) {
  const days = [];
  let day = start;
  while (days.length < cap) {
    if (limit && dayNumber(day) > dayNumber(limit)) break;
    days.push(day);
    day = addDays(day, interval);
  }
  return days;
}

function weeklyDays(start, rule, interval, cap, limit) {
  const chosen = [...new Set(rule.weekdays?.length ? rule.weekdays : [weekdayOf(start)])].sort(
    (a, b) => a - b,
  );
  // Weeks are anchored on the Monday of the first class's own week, so "every
  // other Tue and Thu" keeps both inside the same fortnight rather than
  // drifting apart. Same anchor as the server's `_weekly_dates`.
  const weekStart = addDays(start, -weekdayOf(start));
  const days = [];
  const maxWeeks = Math.floor(MAX_HORIZON_DAYS / 7) + 2;

  for (let week = 0; week <= maxWeeks && days.length < cap; week += 1) {
    const base = addDays(weekStart, week * interval * 7);
    for (const weekday of chosen) {
      const day = addDays(base, weekday);
      if (dayNumber(day) < dayNumber(start)) continue;
      if (limit && dayNumber(day) > dayNumber(limit)) return days;
      if (days.length >= cap) return days;
      days.push(day);
    }
    if (limit && dayNumber(addDays(base, 6)) > dayNumber(limit)) break;
  }
  return days;
}

function horizon(start, rule) {
  const hardLimit = addDays(start, MAX_HORIZON_DAYS);
  if (rule.endMode !== END_MODE.UNTIL) return hardLimit;
  const until = parseDayParts(rule.until);
  if (!until) return hardLimit;
  return dayNumber(until) < dayNumber(hardLimit) ? until : hardLimit;
}

/** "Weekly on Mon, Wed, Fri · 12 classes through Feb 20, 2027" — the same
 *  sentence `recurrence.describe` stores on the server. */
export function describe(rule, occurrences) {
  if (!repeats(rule) || occurrences.length <= 1) return "";
  const interval = Math.max(1, Number(rule.interval) || 1);
  let cadence;
  if (rule.frequency === FREQUENCY.DAILY) {
    cadence = interval === 1 ? "Daily" : `Every ${interval} days`;
  } else {
    const names = [...new Set(rule.weekdays)]
      .sort((a, b) => a - b)
      .map((day) => WEEKDAYS[day].short)
      .join(", ");
    cadence = `${interval === 1 ? "Weekly" : `Every ${interval} weeks`} on ${names}`;
  }
  const last = formatDateLong(occurrences[occurrences.length - 1]);
  return `${cadence} · ${occurrences.length} classes through ${last}`;
}

// --- plain calendar arithmetic on `{ year, month, day, hour, minute }` ------
//
// Done on the parts rather than on `Date` objects so no step ever touches a
// timezone. Only the final `fromZonedParts` does, once per occurrence.

function parseDayParts(value) {
  const match = String(value || "").match(
    /^(\d{4})-(\d{2})-(\d{2})(?:[T ](\d{2}):(\d{2}))?/,
  );
  if (!match) return null;
  const [, year, month, day, hour, minute] = match;
  return {
    year: Number(year),
    month: Number(month),
    day: Number(day),
    hour: Number(hour || 0),
    minute: Number(minute || 0),
  };
}

const dayNumber = ({ year, month, day }) => year * 10000 + month * 100 + day;

function addDays(parts, amount) {
  let { year, month, day } = parts;
  day += amount;
  while (day < 1) {
    month -= 1;
    if (month < 1) {
      month = 12;
      year -= 1;
    }
    day += daysInMonth(year, month);
  }
  let span = daysInMonth(year, month);
  while (day > span) {
    day -= span;
    month += 1;
    if (month > 12) {
      month = 1;
      year += 1;
    }
    span = daysInMonth(year, month);
  }
  return { ...parts, year, month, day };
}

/** Monday = 0 … Sunday = 6, for a `{ year, month, day }`. */
function weekdayOf({ year, month, day }) {
  return (new Date(Date.UTC(year, month - 1, day)).getUTCDay() + 6) % 7;
}

function daysBetween(from, to) {
  const a = Date.UTC(from.year, from.month - 1, from.day);
  const b = Date.UTC(to.year, to.month - 1, to.day);
  return Math.round((b - a) / 86400000);
}

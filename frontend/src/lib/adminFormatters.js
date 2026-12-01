import {
  formatDate as usDate,
  formatDateTimeShort as usDateTimeShort,
} from "@/lib/datetime";

export function formatActivityType(activityType) {
  if (!activityType) return "Activity";
  return activityType
    .split("_")
    .map((word) => word.charAt(0) + word.slice(1).toLowerCase())
    .join(" ");
}

// Both of these used to build their digits from `new Date(...)`'s local-time
// getters, which read whatever timezone the *browser* is in: an admin in
// Karachi and one in Atlanta saw two different days against the same
// enrolment. They now go through the app's single clock (`lib/datetime.js`),
// which is also where the US ordering they were written for now lives.
//
// They stay as named wrappers because the admin tables import them by these
// names in dozens of places, and `—` for a missing value is this layer's
// convention rather than the date module's.
export function formatDate(isoString) {
  if (!isoString) return "—";
  return usDate(isoString) || "—";
}

export function formatDateTime(isoString) {
  if (!isoString) return "";
  return usDateTimeShort(isoString);
}

// For a plain "YYYY-MM-DD" date (no time/timezone component — e.g. a
// scheduled session's calendar day), never round-trip through `new Date()`:
// a bare date string is parsed as UTC midnight, and formatting it back out
// via local-time getters (as formatDate/formatDateTime do, correctly, for
// real datetime instants) can shift it a day in timezones behind UTC. This
// formats the string's own digits directly instead.
export function formatPlainDate(isoDate) {
  if (!isoDate) return "—";
  const match = /^(\d{4})-(\d{2})-(\d{2})/.exec(isoDate);
  if (!match) return "—";
  const [, year, month, day] = match;
  return `${month}/${day}/${year}`;
}

// For a plain "HH:MM[:SS]" time (no date/timezone component).
export function formatPlainTime(isoTime) {
  if (!isoTime) return "";
  const match = /^(\d{2}):(\d{2})/.exec(isoTime);
  if (!match) return "";
  const hours = Number(match[1]);
  const minutes = match[2];
  const hour12 = hours % 12 || 12;
  const meridiem = hours >= 12 ? "PM" : "AM";
  return `${hour12}:${minutes} ${meridiem}`;
}

export function formatAmount(amount) {
  const value = Number(amount);
  if (!Number.isFinite(value)) return "—";
  if (value === 0) return "Free";
  return `$${value.toFixed(2)}`;
}

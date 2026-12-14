import {
  formatTime,
  formatWeekdayDate,
  toZonedParts,
} from "@/lib/datetime";

/**
 * Formatting and labels shared by both sides of an advisor meeting.
 *
 * Every time here is rendered on the **programme's** clock (`lib/datetime.js`
 * — US Eastern, labelled), from the ISO instant the server sends. It used to
 * be the viewer's own, which meant an advisor and the student they were
 * meeting could read two different times for the same slot. The server knows
 * only UTC, so it deliberately quotes no timestamp in its own refusals (see
 * `advisor/meetings.py::_assert_room_open`) — formatting belongs here.
 */

export function formatMeetingDay(iso) {
  return formatWeekdayDate(iso);
}

export function formatMeetingTime(iso) {
  return formatTime(iso);
}

export function formatMeetingWhen(iso) {
  if (!iso) return "";
  const day = formatMeetingDay(iso);
  const time = formatMeetingTime(iso);
  return day && time ? `${day} · ${time}` : day || time;
}

/** Slots grouped into the days they fall on, on the programme's clock. */
export function groupSlotsByDay(slots = []) {
  const days = new Map();
  slots.forEach((iso) => {
    // Keyed on the Eastern-time calendar day rather than `toDateString()`,
    // which is the browser's: a 9 PM ET slot and a 10 PM ET one belong to the
    // same heading for everybody, not only for viewers west of the Atlantic.
    const parts = toZonedParts(iso);
    if (!parts) return;
    const key = `${parts.year}-${parts.month}-${parts.day}`;
    if (!days.has(key)) days.set(key, { key, label: formatMeetingDay(iso), slots: [] });
    days.get(key).slots.push(iso);
  });
  return [...days.values()];
}

/**
 * How a meeting's state reads, and how loudly.
 *
 * `state` is the server's derived value (`advisor/meetings.py::live_state`),
 * never recomputed here — the server owns the clock the room door is
 * measured against.
 */
export const MEETING_STATE = {
  REQUESTED: { label: "Awaiting confirmation", tone: "warn" },
  UPCOMING: { label: "Confirmed", tone: "ok" },
  LIVE: { label: "Happening now", tone: "ok" },
  ENDED: { label: "Finished", tone: "neutral" },
  DECLINED: { label: "Declined", tone: "bad" },
  CANCELLED: { label: "Cancelled", tone: "bad" },
};

export function meetingStateLabel(state) {
  return MEETING_STATE[state] || { label: state || "—", tone: "neutral" };
}

/** A meeting still ahead of the viewer, as opposed to history. */
export function isOpenMeeting(meeting) {
  return ["REQUESTED", "UPCOMING", "LIVE"].includes(meeting?.state);
}

export const WEEKDAYS = [
  { value: 0, label: "Monday", short: "Mon" },
  { value: 1, label: "Tuesday", short: "Tue" },
  { value: 2, label: "Wednesday", short: "Wed" },
  { value: 3, label: "Thursday", short: "Thu" },
  { value: 4, label: "Friday", short: "Fri" },
  { value: 5, label: "Saturday", short: "Sat" },
  { value: 6, label: "Sunday", short: "Sun" },
];

export function weekdayLabel(value) {
  return WEEKDAYS.find((day) => day.value === value)?.label || "";
}

/** "09:00:00" from the API, or "09:00" from an input — both render as 09:00. */
export function trimTime(value) {
  return typeof value === "string" ? value.slice(0, 5) : "";
}

/**
 * "9:00 AM" from an availability window's "09:00" or "09:00:00".
 *
 * An availability window is a **wall-clock** time on the programme's clock
 * (`advisor.models.AdvisorAvailability`), not an instant, so it deliberately
 * does not go through `formatTime` — there is no date to convert, and parsing
 * one out of thin air is how a window lands a day or an hour out. The digits
 * are simply restated in the 12-hour style the rest of the product writes
 * (`lib/datetime.js`), with the zone added by the caller so one label is
 * printed per row rather than once per field.
 */
export function formatClockTime(value) {
  const [rawHour, rawMinute] = trimTime(value).split(":");
  const hour = Number(rawHour);
  if (!Number.isInteger(hour) || !rawMinute) return trimTime(value);
  const suffix = hour >= 12 ? "PM" : "AM";
  const hour12 = hour % 12 === 0 ? 12 : hour % 12;
  return `${hour12}:${rawMinute} ${suffix}`;
}

/** "9:00 AM – 11:00 AM ET" — one window, with the clock named once. */
export function formatWindowRange(start, end, zoneLabel) {
  const from = formatClockTime(start);
  const until = formatClockTime(end);
  if (!from || !until) return "";
  return `${from} – ${until}${zoneLabel ? ` ${zoneLabel}` : ""}`;
}

/**
 * The specialities worth printing: the ones the headline has not already said.
 *
 * An instructor profile's headline is frequently built from the same
 * pathways as its skills ("Teaches The Entrepreneur Pathway and The Coaching
 * Pathway", skills: the very same), and a seeded council member's headline
 * carries their category verbatim ("Cool Nerdz advisor · Money", skills:
 * ["Money"]) — so showing both put the identical phrase on screen twice in
 * two type styles. Filtering leaves the chips carrying only what is new.
 *
 * Shared because three screens draw an advisor's card now: the student's
 * picker, and the admin's roster and detail.
 */
export function advisorSpecialities(advisor) {
  const headline = (advisor?.headline || "").toLowerCase();
  return (advisor?.skills || []).filter(
    (skill) => !headline.includes(String(skill).toLowerCase()),
  );
}

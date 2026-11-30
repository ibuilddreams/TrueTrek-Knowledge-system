/**
 * Formatting and labels shared by both sides of an advisor meeting.
 *
 * Every time here is rendered in the **viewer's own** timezone, from the ISO
 * instant the server sends. The server knows only UTC, so it deliberately
 * quotes no timestamp in its own refusals (see
 * `advisor/meetings.py::_assert_room_open`) — the same mistake
 * `live_sessions` already made and documented. Formatting belongs here.
 */

const DAY_FORMAT = { weekday: "short", day: "numeric", month: "short" };
const TIME_FORMAT = { hour: "numeric", minute: "2-digit" };

export function formatMeetingDay(iso) {
  if (!iso) return "";
  const date = new Date(iso);
  if (Number.isNaN(date.getTime())) return "";
  return date.toLocaleDateString(undefined, DAY_FORMAT);
}

export function formatMeetingTime(iso) {
  if (!iso) return "";
  const date = new Date(iso);
  if (Number.isNaN(date.getTime())) return "";
  return date.toLocaleTimeString(undefined, TIME_FORMAT);
}

export function formatMeetingWhen(iso) {
  if (!iso) return "";
  const day = formatMeetingDay(iso);
  const time = formatMeetingTime(iso);
  return day && time ? `${day} · ${time}` : day || time;
}

/** Slots grouped into the days they fall on, in the viewer's timezone. */
export function groupSlotsByDay(slots = []) {
  const days = new Map();
  slots.forEach((iso) => {
    const date = new Date(iso);
    if (Number.isNaN(date.getTime())) return;
    const key = date.toDateString();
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

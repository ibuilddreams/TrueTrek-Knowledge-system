/**
 * The one clock and the one date format the whole app speaks.
 *
 * Everything the API sends is UTC; everything a person reads here is written
 * in a single United States timezone and in US notation — month/day/year, a
 * 12-hour clock, and the zone spelled out beside every time.
 *
 * That is a product decision, not a localisation shortcut. This is a US
 * programme whose live classes, drop-in sessions and deadlines are advertised
 * to everybody at one time, so a student in Karachi and a teacher in Atlanta
 * have to be reading the same "5:00 PM ET". Left on the viewer's own clock,
 * "today's class" means two different days to two people looking at the same
 * card — and a teacher scheduling from abroad would set a class for an hour
 * nobody on the course expects.
 *
 * `backend/common/dates.py` is the server's half of exactly this contract
 * (same zone, same wording), so the two must change together. Nothing in the
 * app should call `toLocaleDateString` / `toLocaleTimeString` directly: a
 * bare call reads the *browser's* locale and timezone, which is the behaviour
 * this module exists to replace.
 */

/** The programme's clock. Mirrors `settings.APP_DISPLAY_TIME_ZONE`. */
export const APP_TIME_ZONE = "America/New_York";

/**
 * What every time is labelled with.
 *
 * "ET" rather than EST or EDT: the abbreviation changes twice a year while
 * the promise ("Eastern time") does not, and a card that said EST all summer
 * would be wrong in a way nobody would notice. Where an exact abbreviation is
 * genuinely wanted — a PDF, an email — `zoneAbbreviation()` reads the real
 * one off the moment itself.
 */
export const APP_TIME_ZONE_LABEL = "ET";

const BASE = { timeZone: APP_TIME_ZONE };

/** A cache of `Intl.DateTimeFormat`s. Constructing one is the expensive part,
 *  and a timetable formats the same three shapes a few hundred times. */
const formatterCache = new Map();

function formatter(options) {
  const key = JSON.stringify(options);
  let instance = formatterCache.get(key);
  if (!instance) {
    instance = new Intl.DateTimeFormat("en-US", { ...BASE, ...options });
    formatterCache.set(key, instance);
  }
  return instance;
}

/**
 * Anything the API or a form might hand us, as a `Date` — or null.
 *
 * Null rather than an "Invalid Date" so every formatter below can return an
 * empty string from one check: a card with a blank date is a small flaw, and
 * one reading "Invalid Date" is the kind that gets screenshotted.
 */
export function toDate(value) {
  if (value == null || value === "") return null;
  const date = value instanceof Date ? value : new Date(value);
  return Number.isNaN(date.getTime()) ? null : date;
}

/** "EST" or "EDT" — the real abbreviation in force at that moment. */
export function zoneAbbreviation(value) {
  const date = toDate(value) || new Date();
  const part = formatter({ timeZoneName: "short" })
    .formatToParts(date)
    .find((item) => item.type === "timeZoneName");
  return part?.value || APP_TIME_ZONE_LABEL;
}

// ---------------------------------------------------------------------------
// Reading a moment
// ---------------------------------------------------------------------------

/** 11/30/2026 — the numeric US date, for a table cell or a dense row. */
export function formatDate(value) {
  const date = toDate(value);
  if (!date) return "";
  return formatter({ month: "2-digit", day: "2-digit", year: "numeric" }).format(date);
}

/** Nov 30, 2026 — the US date in words, for prose and headings. */
export function formatDateLong(value) {
  const date = toDate(value);
  if (!date) return "";
  return formatter({ month: "short", day: "numeric", year: "numeric" }).format(date);
}

/** November 30, 2026 — spelled out, for a certificate or a letter. */
export function formatDateFull(value) {
  const date = toDate(value);
  if (!date) return "";
  return formatter({ month: "long", day: "numeric", year: "numeric" }).format(date);
}

/** Mon, Nov 30 — a weekday and a date, with no year. For a card in a
 *  timetable, where the year is noise and the day of the week is the point. */
export function formatWeekdayDate(value, { year = false } = {}) {
  const date = toDate(value);
  if (!date) return "";
  return formatter({
    weekday: "short",
    month: "short",
    day: "numeric",
    ...(year ? { year: "numeric" } : {}),
  }).format(date);
}

/** Monday, November 30 — the long form over a dashboard or a top bar, where
 *  the year is implied by the fact that it is today. */
export function formatWeekdayDateFull(value, { year = false } = {}) {
  const date = toDate(value);
  if (!date) return "";
  return formatter({
    weekday: "long",
    month: "long",
    day: "numeric",
    ...(year ? { year: "numeric" } : {}),
  }).format(date);
}

/** Nov 30 — a date with no year, for an axis label or a compact chip. */
export function formatDayMonth(value) {
  const date = toDate(value);
  if (!date) return "";
  return formatter({ month: "short", day: "numeric" }).format(date);
}

/** November 2026 — the heading over a calendar grid. */
export function formatMonthYear(value) {
  const date = toDate(value);
  if (!date) return "";
  return formatter({ month: "long", year: "numeric" }).format(date);
}

/**
 * 5:47 PM ET — a 12-hour time.
 *
 * The zone travels with it by default and should almost always be left on: a
 * bare "5:47 PM" shown to somebody who is not in Eastern time is a wrong
 * answer dressed as a right one. Pass `{ zone: false }` only where the label
 * is already on the line (a range, "5:00 – 6:00 PM ET").
 */
export function formatTime(value, { zone = true } = {}) {
  const date = toDate(value);
  if (!date) return "";
  const text = formatter({ hour: "numeric", minute: "2-digit", hour12: true }).format(date);
  return zone ? `${text} ${APP_TIME_ZONE_LABEL}` : text;
}

/** Nov 30, 2026 at 5:47 PM ET — the whole moment, as a person reads it. */
export function formatDateTime(value, { numericDate = false, zone = true } = {}) {
  const date = toDate(value);
  if (!date) return "";
  const datePart = numericDate ? formatDate(date) : formatDateLong(date);
  return `${datePart} at ${formatTime(date, { zone })}`;
}

/** 11/30/2026, 5:47 PM ET — the compact form, for a table that has to fit. */
export function formatDateTimeShort(value) {
  const date = toDate(value);
  if (!date) return "";
  return `${formatDate(date)}, ${formatTime(date)}`;
}

/** 5:00 – 6:00 PM ET — a class's slot, with the zone said once. */
export function formatTimeRange(start, end) {
  const from = toDate(start);
  const to = toDate(end);
  if (!from) return "";
  if (!to) return formatTime(from);
  return `${formatTime(from, { zone: false })} – ${formatTime(to)}`;
}

// ---------------------------------------------------------------------------
// Wall-clock arithmetic on the programme's calendar
//
// Everything below works in *parts* — a year, a month, a day and a time of
// day as Eastern time has them — because that is what a date picker and a
// repeat rule are actually about. "Every Monday at 5:00 PM" is a promise
// about a clock on a wall, and the week the clocks change it is not the same
// as "every 168 hours".
// ---------------------------------------------------------------------------

const PART_FORMAT = {
  year: "numeric",
  month: "2-digit",
  day: "2-digit",
  hour: "2-digit",
  minute: "2-digit",
  second: "2-digit",
  hourCycle: "h23",
};

/** How far ahead of UTC the programme's clock was at that instant, in ms. */
function zoneOffsetMs(date) {
  const parts = {};
  for (const part of formatter(PART_FORMAT).formatToParts(date)) {
    if (part.type !== "literal") parts[part.type] = Number(part.value);
  }
  const asIfUtc = Date.UTC(
    parts.year,
    parts.month - 1,
    parts.day,
    // `h23` gives 00–23, but a stray engine returning 24 for midnight would
    // otherwise shift a whole day.
    parts.hour % 24,
    parts.minute,
    parts.second,
  );
  // The source instant is compared at whole-second resolution because the
  // formatted parts have no milliseconds in them.
  return asIfUtc - Math.floor(date.getTime() / 1000) * 1000;
}

/**
 * A moment, broken into the numbers Eastern time shows for it.
 *
 * `weekday` is Monday = 0 … Sunday = 6 — Python's convention, which is what
 * the repeat rule uses on both sides of the wire, so neither has to translate.
 */
export function toZonedParts(value) {
  const date = toDate(value);
  if (!date) return null;
  const parts = {};
  for (const part of formatter(PART_FORMAT).formatToParts(date)) {
    if (part.type !== "literal") parts[part.type] = Number(part.value);
  }
  const hour = parts.hour % 24;
  // Read off a UTC date built from the same numbers: `getUTCDay` on it is the
  // weekday Eastern time is showing, whatever the browser's own zone is.
  const mirror = new Date(Date.UTC(parts.year, parts.month - 1, parts.day));
  return {
    year: parts.year,
    month: parts.month,
    day: parts.day,
    hour,
    minute: parts.minute,
    // Sunday is 0 in `getUTCDay`; rotate so Monday is 0.
    weekday: (mirror.getUTCDay() + 6) % 7,
  };
}

/**
 * The reverse: a wall-clock date and time in Eastern, as a real `Date`.
 *
 * Two passes, which is what makes it right at a daylight-saving boundary. The
 * first guesses the instant using the offset in force *around* that wall
 * clock; if the instant that produces falls on the other side of a
 * transition, its own offset is different, so the second pass re-applies it.
 * A single pass puts the March class an hour out for the one week a year it
 * matters most.
 */
export function fromZonedParts({ year, month, day, hour = 0, minute = 0 }) {
  if (![year, month, day].every((part) => Number.isFinite(part))) return null;
  const wallClockMs = Date.UTC(year, month - 1, day, hour, minute, 0, 0);
  const firstGuess = new Date(wallClockMs - zoneOffsetMs(new Date(wallClockMs)));
  const settled = new Date(wallClockMs - zoneOffsetMs(firstGuess));
  return Number.isNaN(settled.getTime()) ? null : settled;
}

/** Right now, as Eastern time has it. */
export function nowZonedParts() {
  return toZonedParts(new Date());
}

/** Days in a month, by the calendar rather than by `Date` rollover. */
export function daysInMonth(year, month) {
  return new Date(Date.UTC(year, month, 0)).getUTCDate();
}

/** Monday = 0 … Sunday = 6, for the 1st of the given month. */
export function firstWeekdayOfMonth(year, month) {
  return (new Date(Date.UTC(year, month - 1, 1)).getUTCDay() + 6) % 7;
}

/** Whether two moments land on the same Eastern-time calendar day. */
export function isSameZonedDay(a, b) {
  const left = toZonedParts(a);
  const right = toZonedParts(b);
  if (!left || !right) return false;
  return (
    left.year === right.year && left.month === right.month && left.day === right.day
  );
}

/** Today in Eastern time, as `{ year, month, day }`. */
export function todayZoned() {
  const { year, month, day } = nowZonedParts();
  return { year, month, day };
}

// ---------------------------------------------------------------------------
// Form values
// ---------------------------------------------------------------------------

/**
 * The `YYYY-MM-DD` a date-only field (and the repeat's "ends on") carries.
 *
 * ISO because it is a machine value that both sides parse, never a value
 * anybody is shown — what the picker *displays* over it is MM/DD/YYYY.
 */
export function toDateInputValue(value) {
  const parts = toZonedParts(value);
  if (!parts) return "";
  return `${parts.year}-${pad(parts.month)}-${pad(parts.day)}`;
}

/** The `YYYY-MM-DDTHH:mm` a datetime field carries, on Eastern's clock. */
export function toDateTimeInputValue(value) {
  const parts = toZonedParts(value);
  if (!parts) return "";
  return (
    `${parts.year}-${pad(parts.month)}-${pad(parts.day)}` +
    `T${pad(parts.hour)}:${pad(parts.minute)}`
  );
}

/**
 * A form's `YYYY-MM-DDTHH:mm` back into a real instant.
 *
 * Deliberately **not** `new Date(value)`: that reads the string on the
 * browser's own clock, which is how a teacher abroad ends up scheduling a
 * class for an hour nobody on the course expects. The string means Eastern
 * time, because that is what the picker beside it said.
 */
export function fromDateTimeInputValue(value) {
  if (!value) return null;
  const match = String(value).match(
    /^(\d{4})-(\d{2})-(\d{2})(?:[T ](\d{2}):(\d{2}))?/,
  );
  if (!match) return null;
  const [, year, month, day, hour, minute] = match;
  return fromZonedParts({
    year: Number(year),
    month: Number(month),
    day: Number(day),
    hour: Number(hour || 0),
    minute: Number(minute || 0),
  });
}

/** The same, as the ISO string an API payload carries. */
export function dateTimeInputValueToIso(value) {
  const date = fromDateTimeInputValue(value);
  return date ? date.toISOString() : null;
}

function pad(number) {
  return String(number).padStart(2, "0");
}

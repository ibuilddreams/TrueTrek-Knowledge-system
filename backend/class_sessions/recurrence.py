"""Turning "every Monday, Wednesday and Friday at 5 PM" into a list of classes.

A repeating class is **not** a row with a rule on it. Every occurrence is a
real `ClassSession`, because everything a class carries is per-occasion: its
own Agora channel, its own recording, its own write-up, its own register and
its own cancellation. One row expanded on read would have each Friday
overwrite the Wednesday before it. The rule only ever exists here, long enough
to produce the dates — what is stored afterwards is a `series_id` the
occurrences share and a sentence saying what the teacher asked for.

Every date is stepped **on the wall clock of the display timezone**
(`common.dates`), never by adding days to a UTC instant. "Every Monday at 5:00
PM ET" is a promise about a clock on a wall, and the week the clocks change
the two differ by an hour: UTC arithmetic would silently move a class, and the
students told 5:00 PM would arrive to an empty room.
"""

from dataclasses import dataclass, field
from datetime import timedelta

from common.dates import combine_in_display_tz, format_date_long, to_display

# Weekday numbers are Python's own (`date.weekday()`): Monday is 0, Sunday 6.
# The browser sends the same numbers, so neither side has to translate.
MONDAY, SUNDAY = 0, 6
WEEKDAY_NAMES = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"]
WEEKDAY_FULL_NAMES = [
    "Monday",
    "Tuesday",
    "Wednesday",
    "Thursday",
    "Friday",
    "Saturday",
    "Sunday",
]

NONE = "NONE"
DAILY = "DAILY"
WEEKLY = "WEEKLY"
FREQUENCIES = (NONE, DAILY, WEEKLY)

COUNT = "COUNT"
UNTIL = "UNTIL"
END_MODES = (COUNT, UNTIL)

# A ceiling on one request, not on how often a class may repeat. Each
# occurrence is a real row that notifies nobody individually but does hold a
# channel, a register and a place in the teacher's timetable, and a slip of
# the finger on "repeat daily until 2030" should be refused rather than
# absorbed. A term of twice-weekly classes is about 30; a daily class for a
# term is about 90.
MAX_OCCURRENCES = 100

# How far ahead a series may run at all, whatever its end mode. A year is more
# than any course here lasts, and it is what stops "until" being pointed at a
# date typed with the wrong year.
MAX_HORIZON_DAYS = 366

# Every N days / weeks. 1 is "every", 2 is "every other".
MAX_INTERVAL = 12


class RecurrenceError(ValueError):
    """A rule that cannot produce a sensible list of dates."""


@dataclass(frozen=True)
class Recurrence:
    """A validated repeat rule. Never stored — see the module docstring."""

    frequency: str = NONE
    interval: int = 1
    # WEEKLY only. Empty means "the weekday the first class falls on".
    weekdays: tuple = field(default_factory=tuple)
    end_mode: str = COUNT
    count: int = 1
    # A `datetime.date` on the display clock, inclusive. UNTIL only.
    until: object = None

    @property
    def repeats(self):
        return self.frequency != NONE


def parse(payload, *, first_start):
    """Validate a browser's repeat rule against the class it belongs to.

    `first_start` is the aware start of the first occurrence; it is needed
    here because an empty weekday list means "the day this class already falls
    on", and because an `until` date has to be checked against it.
    """
    if not payload:
        return Recurrence()

    if not isinstance(payload, dict):
        raise RecurrenceError("Tell us how this class repeats.")

    frequency = str(payload.get("frequency") or NONE).upper()
    if frequency not in FREQUENCIES:
        raise RecurrenceError("A class can repeat daily or weekly.")
    if frequency == NONE:
        return Recurrence()

    interval = _positive_int(payload.get("interval", 1), "Repeat every")
    if interval > MAX_INTERVAL:
        raise RecurrenceError(f"Repeat at most every {MAX_INTERVAL}.")

    weekdays = ()
    if frequency == WEEKLY:
        weekdays = _clean_weekdays(payload.get("weekdays"))
        if not weekdays:
            # The teacher picked "weekly" and no days: the day the first class
            # already falls on is the only answer that cannot surprise them.
            weekdays = (to_display(first_start).weekday(),)

    end_mode = str(payload.get("end_mode") or COUNT).upper()
    if end_mode not in END_MODES:
        raise RecurrenceError("Say when the repeat ends.")

    count = 1
    until = None
    if end_mode == COUNT:
        count = _positive_int(payload.get("count", 1), "Number of classes")
        if count > MAX_OCCURRENCES:
            raise RecurrenceError(
                f"A repeating class can run for at most {MAX_OCCURRENCES} sessions at a time."
            )
    else:
        until = _as_date(payload.get("until"))
        if until is None:
            raise RecurrenceError("Pick the date the repeat ends on.")
        first_date = to_display(first_start).date()
        if until < first_date:
            raise RecurrenceError("The repeat has to end on or after the first class.")
        if (until - first_date).days > MAX_HORIZON_DAYS:
            raise RecurrenceError("A repeating class can be scheduled up to a year ahead.")

    return Recurrence(
        frequency=frequency,
        interval=interval,
        weekdays=weekdays,
        end_mode=end_mode,
        count=count,
        until=until,
    )


def build_occurrences(first_start, rule):
    """Every start time in the series, the first one included, in order.

    Returns a list of aware UTC datetimes. A non-repeating rule gives exactly
    the start it was handed, so callers never branch on whether a class
    repeats — they always schedule a list.
    """
    if not rule.repeats:
        return [first_start]

    local_start = to_display(first_start)
    wall_time = local_start.timetz().replace(tzinfo=None)
    first_date = local_start.date()

    dates = (
        _daily_dates(first_date, rule)
        if rule.frequency == DAILY
        else _weekly_dates(first_date, rule)
    )
    if not dates:
        # Can only happen from a weekly rule whose chosen days all fall before
        # the first class inside a single interval — guarded rather than
        # returning an empty series the caller would have to notice.
        dates = [first_date]

    return [combine_in_display_tz(day, wall_time) for day in dates]


def _daily_dates(first_date, rule):
    limit = _horizon(first_date, rule)
    dates = []
    day = first_date
    while len(dates) < _cap(rule):
        if limit is not None and day > limit:
            break
        dates.append(day)
        day = day + timedelta(days=rule.interval)
    return dates


def _weekly_dates(first_date, rule):
    """Each chosen weekday, week by week, skipping `interval - 1` weeks.

    Weeks are anchored on the Monday of the first class's own week, so "every
    other Tuesday and Thursday" keeps both days inside the same fortnight
    instead of drifting apart.
    """
    limit = _horizon(first_date, rule)
    cap = _cap(rule)
    week_start = first_date - timedelta(days=first_date.weekday())
    chosen = sorted(set(rule.weekdays))

    dates = []
    weeks = 0
    # The horizon and the cap both terminate this; the week ceiling is a
    # backstop so a rule that somehow matches nothing cannot spin.
    max_weeks = (MAX_HORIZON_DAYS // 7) + 2
    while len(dates) < cap and weeks <= max_weeks:
        base = week_start + timedelta(weeks=weeks * rule.interval)
        for weekday in chosen:
            day = base + timedelta(days=weekday)
            if day < first_date:
                continue
            if limit is not None and day > limit:
                return dates
            if len(dates) >= cap:
                return dates
            dates.append(day)
        if limit is not None and base + timedelta(days=SUNDAY) > limit:
            break
        weeks += 1
    return dates


def _horizon(first_date, rule):
    """The last date the series may reach, or None when a count ends it."""
    hard_limit = first_date + timedelta(days=MAX_HORIZON_DAYS)
    if rule.end_mode == UNTIL:
        return min(rule.until, hard_limit)
    return hard_limit


def _cap(rule):
    return min(rule.count, MAX_OCCURRENCES) if rule.end_mode == COUNT else MAX_OCCURRENCES


def describe(rule, occurrences):
    """The sentence stored on every class in the series and shown on its card.

    Written from the rule *and* the dates it actually produced, so it can
    never promise a count the series does not have.
    """
    if not rule.repeats or len(occurrences) <= 1:
        return ""

    total = len(occurrences)
    if rule.frequency == DAILY:
        cadence = "Daily" if rule.interval == 1 else f"Every {rule.interval} days"
    else:
        days = ", ".join(WEEKDAY_NAMES[day] for day in sorted(set(rule.weekdays)))
        every = "Weekly" if rule.interval == 1 else f"Every {rule.interval} weeks"
        cadence = f"{every} on {days}"

    last = format_date_long(occurrences[-1])
    return f"{cadence} · {total} classes through {last}"


def _positive_int(value, label):
    try:
        number = int(value)
    except (TypeError, ValueError):
        raise RecurrenceError(f"{label} has to be a whole number.") from None
    if number < 1:
        raise RecurrenceError(f"{label} has to be at least 1.")
    return number


def _clean_weekdays(value):
    if value in (None, ""):
        return ()
    if not isinstance(value, (list, tuple, set)):
        raise RecurrenceError("Pick the days of the week this class runs on.")
    days = set()
    for item in value:
        try:
            day = int(item)
        except (TypeError, ValueError):
            raise RecurrenceError("Pick the days of the week this class runs on.") from None
        if day < MONDAY or day > SUNDAY:
            raise RecurrenceError("Pick the days of the week this class runs on.")
        days.add(day)
    return tuple(sorted(days))


def _as_date(value):
    """A date, from a `date`, a `datetime` or a YYYY-MM-DD string."""
    if value in (None, ""):
        return None
    if hasattr(value, "date") and callable(value.date):
        return to_display(value).date() if hasattr(value, "tzinfo") else value.date()
    if hasattr(value, "year") and hasattr(value, "day"):
        return value
    try:
        from datetime import date as date_cls

        parts = str(value).strip()[:10].split("-")
        return date_cls(int(parts[0]), int(parts[1]), int(parts[2]))
    except Exception:  # noqa: BLE001 - any malformed date is the same message
        raise RecurrenceError("Pick the date the repeat ends on.") from None

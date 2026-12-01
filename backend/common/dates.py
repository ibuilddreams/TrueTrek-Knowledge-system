"""The one clock and the one date format the whole platform speaks.

Everything is *stored* in UTC (`settings.TIME_ZONE` is UTC and `USE_TZ` is on,
which is what keeps arithmetic across daylight saving honest) and *shown* in a
single United States timezone, `settings.APP_DISPLAY_TIME_ZONE`. That is a
deliberate product decision rather than a localisation shortcut: this is a US
programme whose live classes, drop-in sessions and deadlines are advertised to
everybody at one time, so a student in Karachi and a teacher in Atlanta have to
be reading the same "5:00 PM ET" rather than two numbers that happen to mean
the same instant. A viewer-local clock would make "today's class" ambiguous in
exactly the places it matters.

Every date a human reads is written US-style — month/day/year, a 12-hour clock
and an am/pm — and every time carries its zone abbreviation, because a bare
"5:00 PM" shown to somebody who is not in Eastern time is a wrong answer
dressed as a right one. `frontend/src/lib/datetime.js` is the browser's half of
exactly this contract; the two must agree, so change them together.
"""

from datetime import datetime, timezone as dt_timezone

from django.conf import settings
from django.utils import timezone

try:  # pragma: no cover - the stdlib path is the only one exercised in CI
    from zoneinfo import ZoneInfo
except ImportError:  # pragma: no cover - Python < 3.9
    ZoneInfo = None


DEFAULT_DISPLAY_TIME_ZONE = "America/New_York"

# What a time is *labelled* with. "ET" rather than EST or EDT: the
# abbreviation changes twice a year while the promise ("Eastern time") does
# not, and an email that said EST all summer would be wrong in a way nobody
# would notice. `zone_abbreviation` still reads the real one off the moment
# where an exact answer is wanted. A zone with no stable short name falls back
# to that abbreviation, which is never wrong, only noisier.
#
# `frontend/src/lib/datetime.js::APP_TIME_ZONE_LABEL` is the same decision, so
# a notification and the card it links to print the same three characters.
ZONE_LABELS = {
    "America/New_York": "ET",
    "America/Chicago": "CT",
    "America/Denver": "MT",
    "America/Phoenix": "MST",
    "America/Los_Angeles": "PT",
    "America/Anchorage": "AKT",
    "Pacific/Honolulu": "HST",
}


def display_timezone():
    """The timezone every date on this platform is written in.

    Resolved per call rather than at import so a deployment can move the
    programme's clock with a setting, and so a machine missing the IANA
    database degrades to UTC with the zone still spelled out beside the time
    rather than raising inside a notification nobody can send.
    """
    name = getattr(settings, "APP_DISPLAY_TIME_ZONE", DEFAULT_DISPLAY_TIME_ZONE)
    if ZoneInfo is None:
        return dt_timezone.utc
    try:
        return ZoneInfo(name)
    except Exception:  # noqa: BLE001 - a missing tz database must not break a send
        return dt_timezone.utc


def to_display(value):
    """An aware datetime moved onto the display clock.

    A naive datetime is read as UTC, which is what it is everywhere in this
    codebase: `USE_TZ` is on, so the only naive datetimes that reach here come
    from a test or from `datetime.utcnow()`, and both mean UTC.
    """
    if value is None:
        return None
    if timezone.is_naive(value):
        value = value.replace(tzinfo=dt_timezone.utc)
    return value.astimezone(display_timezone())


def zone_abbreviation(value=None):
    """"EST" or "EDT" — whichever was in force at that moment.

    Taken from the moment rather than from the zone, because half the year's
    classes are in one and half in the other and a label fixed at import would
    be wrong for six months of them.
    """
    moment = to_display(value or timezone.now())
    return moment.strftime("%Z") or "UTC"


def zone_label(value=None):
    """"ET" — the stable name a person reads beside a time."""
    name = getattr(settings, "APP_DISPLAY_TIME_ZONE", DEFAULT_DISPLAY_TIME_ZONE)
    return ZONE_LABELS.get(name) or zone_abbreviation(value)


def _strip_leading_zero(text):
    """"05:47 PM" -> "5:47 PM". `%-I` is not portable to every platform."""
    return text[1:] if text.startswith("0") else text


def format_date(value):
    """11/30/2026 — the numeric US date, for a table cell or a form field."""
    moment = to_display(value)
    return moment.strftime("%m/%d/%Y") if moment else ""


def format_date_long(value):
    """Nov 30, 2026 — the US date in words, for prose and headings.

    The day is built rather than `%d`-formatted: `%-d` is not portable and a
    zero-padded "Nov 05" would not match what the browser's `Intl` writes for
    the same moment (`frontend/src/lib/datetime.js`). The two halves of this
    contract have to print the same string.
    """
    moment = to_display(value)
    if not moment:
        return ""
    return f"{moment.strftime('%b')} {moment.day}, {moment.year}"


def format_time(value, *, with_zone=True):
    """5:47 PM ET — a 12-hour time, always carrying its zone."""
    moment = to_display(value)
    if not moment:
        return ""
    text = _strip_leading_zero(moment.strftime("%I:%M %p"))
    return f"{text} {zone_label(value)}" if with_zone else text


def format_datetime(value, *, long_date=True, with_zone=True):
    """Nov 30, 2026 at 5:47 PM ET — the full moment, as a person reads it."""
    moment = to_display(value)
    if not moment:
        return ""
    date_part = format_date_long(moment) if long_date else format_date(moment)
    return f"{date_part} at {format_time(moment, with_zone=with_zone)}"


def combine_in_display_tz(date_part, time_part):
    """A wall-clock date and time on the display clock, as an aware UTC moment.

    This is the direction that matters for scheduling: "every Monday at 5:00
    PM" is a *wall-clock* promise, so each occurrence is built from its own
    date in the display zone and only then converted. Adding seven days to a
    UTC instant instead would quietly move a class by an hour the week the
    clocks change.
    """
    local = datetime.combine(date_part, time_part, tzinfo=display_timezone())
    return local.astimezone(dt_timezone.utc)

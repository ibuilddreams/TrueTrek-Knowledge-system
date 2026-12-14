"""The weekly calendar an advisor starts with.

An advisor is bookable only while `meetings.available_slots` can cut a slot
out of their `AdvisorAvailability` windows — so an advisor who has never
opened their calendar shows as "Questions only" in the student portal and
`request_meeting` refuses every instant they are offered. That is correct for
somebody who has deliberately closed their diary, and wrong for the roster as
it arrives: the Cool Nerdz advisory council is seeded as accounts rather than
invited one by one, so without this nobody on it could ever be booked and the
whole meeting feature sat behind a step no seeded advisor was going to take.

These windows are therefore **real rows**, created once, not a fallback
computed when the table is empty. The difference is what keeps "I take no
meetings" sayable: `meetings.set_availability` replaces an advisor's whole
pattern, so an advisor who clears their windows ends with no rows — exactly
what a fallback would read as "never configured" and silently overrule. Rows
instead appear in the advisor's own availability editor, where they can be
narrowed, widened or deleted, and a deletion stays deleted.

**The times are written on the programme's clock, US Eastern** — the clock
every time in this product is shown on (`common.dates`), and the one
`available_slots` now reads an availability window against. So the numbers
below are simply the working day they say: 9am–5pm ET, all year, on both
sides of a daylight-saving change.

They used to be `14:00`–`22:00`, deliberately, and that is worth knowing
because a database seeded before Dec 2026 still holds those rows. Windows
were being made aware against `settings.TIME_ZONE`, which is UTC, so a
default meant to read as nine-to-five had to be *written* in UTC to come out
that way on a student's screen. Fixing `available_slots` to read them on the
programme's clock — the bug an advisor who typed 9:00 AM and was offered to
students at 4:00 AM ET was hitting — turns those old rows into 2pm–10pm ET,
so `advisor/migrations/0004` shifts an untouched seeded calendar back onto
the hours it was always meant to mean. See that migration for why it only
ever touches a calendar nobody has edited.
"""

from datetime import time

from .models import AdvisorAvailability

#: An ordinary working day on the programme's clock — 9am to 5pm Eastern.
DEFAULT_START = time(9, 0)
DEFAULT_END = time(17, 0)

#: Monday to Friday. Weekends are left closed on purpose — an advisor who
#: wants them adds them, and a default that offers Sunday slots nobody intends
#: to attend produces requests that get declined.
DEFAULT_WINDOWS = [
    (AdvisorAvailability.Weekday.MONDAY, DEFAULT_START, DEFAULT_END),
    (AdvisorAvailability.Weekday.TUESDAY, DEFAULT_START, DEFAULT_END),
    (AdvisorAvailability.Weekday.WEDNESDAY, DEFAULT_START, DEFAULT_END),
    (AdvisorAvailability.Weekday.THURSDAY, DEFAULT_START, DEFAULT_END),
    (AdvisorAvailability.Weekday.FRIDAY, DEFAULT_START, DEFAULT_END),
]


def has_availability(advisor):
    """Whether this advisor's calendar has ever been set up at all."""
    return AdvisorAvailability.objects.filter(advisor=advisor).exists()


def ensure_default_availability(advisor):
    """Open the default week for one advisor who has no calendar yet.

    Does nothing at all once the advisor has any row of their own, which is
    what makes this safe to run repeatedly and what keeps an advisor's edits —
    including narrowing the week down to one afternoon — from being undone.

    Returns the number of windows created (0 when there was already a
    calendar).
    """
    if has_availability(advisor):
        return 0

    return len(
        AdvisorAvailability.objects.bulk_create(
            [
                AdvisorAvailability(
                    advisor=advisor,
                    weekday=weekday,
                    start_time=start,
                    end_time=end,
                    is_active=True,
                )
                for weekday, start, end in DEFAULT_WINDOWS
            ]
        )
    )


def ensure_default_availability_for_all():
    """The same, across the whole advisor roster.

    Returns (advisors_opened, windows_created).
    """
    from .meetings import human_advisors

    advisors = 0
    windows = 0
    for advisor in human_advisors():
        created = ensure_default_availability(advisor)
        if created:
            advisors += 1
            windows += created
    return advisors, windows

"""Moves an untouched seeded advisor calendar onto the programme's clock.

`AdvisorAvailability` stores a weekday and a naive wall-clock time, and until
Dec 2026 `meetings.available_slots` made those times aware against
`settings.TIME_ZONE` — which is UTC — while every time this product *shows*
is US Eastern. So an advisor who typed 9:00 AM into their availability editor
was offered to students at 4:00 AM ET: five hours early, every window, all
year, with nothing on either screen saying so.

Fixing that reading is the whole repair for a window an advisor typed
themselves — they meant Eastern, and now it is read as Eastern. It is the
opposite for the **seeded** calendar, because `availability_defaults` was
written to compensate: its `14:00`–`22:00` was UTC chosen so it would land on
a nine-to-five Eastern working day. Read on the programme's clock those same
rows now mean 2pm–10pm ET, so the defaults were rewritten to a plain
`09:00`–`17:00` and this moves the rows already in the database to match.

**It only ever touches a calendar nobody has edited**, identified exactly:
five rows, Monday to Friday, all active, every one of them 14:00-22:00, and
nothing else belonging to that advisor. That is not a heuristic — it is the
only shape `ensure_default_availability` can produce, and the only shape that
survives, because `meetings.set_availability` replaces an advisor's whole
pattern in one transaction rather than merging into it. An advisor who had
narrowed their week, widened it, moved a day or deleted one no longer matches
and is left alone, which matters because for them the fix above has already
made their hours mean what they intended. An advisor who deliberately built
that identical five-day 2pm-10pm week would be moved to 9am-5pm, which is why
the match is this exact; they can change it back in their own editor in the
time it takes to read this sentence, and the alternative is leaving the whole
seeded council advertising evening hours nobody chose.

Reversible by the same fingerprint in the other direction, so
`migrate advisor 0003` puts a seeded calendar back where it was. The reverse
is the weaker of the two: once this has run, a seeded week and a week an
advisor deliberately set to a plain Monday-to-Friday 9-to-5 are the same five
rows, so going back moves both. That is the right trade for an escape hatch —
it is reachable only by someone deliberately rolling the whole fix back, and
the alternative is a migration that cannot be undone at all.
"""

from datetime import time

from django.db import migrations

# What the seed used to write, and what it writes now.
OLD_START = time(14, 0)
OLD_END = time(22, 0)
NEW_START = time(9, 0)
NEW_END = time(17, 0)

WEEKDAYS = {0, 1, 2, 3, 4}  # Monday to Friday


def _untouched_calendars(AdvisorAvailability, start, end):
    """Advisor ids whose whole calendar is exactly the seeded default."""
    by_advisor = {}
    for row in AdvisorAvailability.objects.all().only(
        "advisor_id", "weekday", "start_time", "end_time", "is_active"
    ):
        by_advisor.setdefault(row.advisor_id, []).append(row)

    return [
        advisor_id
        for advisor_id, rows in by_advisor.items()
        if len(rows) == len(WEEKDAYS)
        and {row.weekday for row in rows} == WEEKDAYS
        and all(
            row.is_active and row.start_time == start and row.end_time == end
            for row in rows
        )
    ]


def _shift(apps, start_from, end_from, start_to, end_to):
    AdvisorAvailability = apps.get_model("advisor", "AdvisorAvailability")
    advisor_ids = _untouched_calendars(AdvisorAvailability, start_from, end_from)
    if not advisor_ids:
        return
    AdvisorAvailability.objects.filter(
        advisor_id__in=advisor_ids, start_time=start_from, end_time=end_from
    ).update(start_time=start_to, end_time=end_to)


def onto_the_programme_clock(apps, schema_editor):
    _shift(apps, OLD_START, OLD_END, NEW_START, NEW_END)


def back_onto_utc(apps, schema_editor):
    _shift(apps, NEW_START, NEW_END, OLD_START, OLD_END)


class Migration(migrations.Migration):

    dependencies = [
        ("advisor", "0003_advisorinquiry_kind_advisorinquiry_preferred_at_and_more"),
    ]

    operations = [
        migrations.RunPython(onto_the_programme_clock, back_onto_utc),
    ]

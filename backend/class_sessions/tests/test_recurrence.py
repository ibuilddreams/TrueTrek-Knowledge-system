"""Repeating classes, and the one clock everything is written on.

Three things are pinned here and each has a failure mode that only shows up
long after the edit that caused it:

* a repeat produces **real classes**, one per date, sharing a series id;
* the dates are stepped on the **wall clock** of the display timezone, so a
  weekly class keeps its advertised hour across a daylight-saving change; and
* a series is told to its students **once**, not once per occurrence.
"""

from datetime import date, datetime, time, timedelta, timezone as dt_timezone

from django.test import TestCase, override_settings
from django.urls import reverse
from django.utils import timezone
from rest_framework import status
from rest_framework.test import APITestCase

from common.dates import (
    combine_in_display_tz,
    format_date,
    format_date_long,
    format_datetime,
    format_time,
    to_display,
)
from notifications.models import Notification

from .. import recurrence
from ..exceptions import SessionScheduleError
from ..models import ClassSession, ClassSessionAttendance
from ..services import (
    _assert_series_does_not_clash_with_itself,
    cancel_series,
    schedule_classes,
    series_from,
    teacher_sessions,
    update_series,
)
from .factories import assign_teacher, enrol, make_course, make_user


class DisplayClockTests(TestCase):
    """`common/dates.py` — the format and the zone everything else inherits."""

    def setUp(self):
        # 10:47 PM UTC on 30 Nov 2026 is 5:47 PM in New York, in winter.
        self.winter = datetime(2026, 11, 30, 22, 47, tzinfo=dt_timezone.utc)
        # 9:47 PM UTC on 5 Jul 2026 is 5:47 PM in New York, in summer.
        self.summer = datetime(2026, 7, 5, 21, 47, tzinfo=dt_timezone.utc)

    def test_dates_are_written_month_day_year(self):
        self.assertEqual(format_date(self.winter), "11/30/2026")

    def test_a_long_date_has_no_leading_zero_on_the_day(self):
        # The browser's `Intl` writes "Dec 5, 2026"; a `%d` here would write
        # "Dec 05" and the two halves of one contract would disagree.
        self.assertEqual(
            format_date_long(datetime(2026, 12, 5, 22, 0, tzinfo=dt_timezone.utc)),
            "Dec 5, 2026",
        )

    def test_times_are_twelve_hour_and_carry_the_zone(self):
        self.assertEqual(format_time(self.winter), "5:47 PM ET")
        self.assertEqual(format_datetime(self.winter), "Nov 30, 2026 at 5:47 PM ET")

    def test_the_same_wall_clock_is_shown_either_side_of_daylight_saving(self):
        self.assertEqual(format_time(self.winter), format_time(self.summer))

    def test_a_naive_datetime_is_read_as_utc(self):
        self.assertEqual(format_date(datetime(2026, 11, 30, 22, 47)), "11/30/2026")

    def test_an_empty_value_formats_to_an_empty_string(self):
        self.assertEqual(format_date(None), "")
        self.assertEqual(format_datetime(None), "")

    @override_settings(APP_DISPLAY_TIME_ZONE="America/Los_Angeles")
    def test_the_clock_is_a_setting(self):
        self.assertEqual(format_time(self.winter), "2:47 PM PT")

    @override_settings(APP_DISPLAY_TIME_ZONE="Not/AZone")
    def test_a_missing_timezone_database_degrades_rather_than_raising(self):
        # A notification must still send on a machine with no tz data.
        self.assertEqual(format_date(self.winter), "11/30/2026")


class RecurrenceRuleTests(TestCase):
    """The rule in isolation — no database, no classes, just dates."""

    def setUp(self):
        # Monday 30 Nov 2026, 5:00 PM Eastern.
        self.monday_5pm = combine_in_display_tz(date(2026, 11, 30), time(17, 0))

    def parse(self, **payload):
        return recurrence.parse(payload, first_start=self.monday_5pm)

    def occurrences(self, **payload):
        rule = self.parse(**payload)
        return recurrence.build_occurrences(self.monday_5pm, rule)

    def labels(self, starts):
        return [to_display(start).strftime("%a %m/%d %I:%M %p") for start in starts]

    def test_no_rule_gives_the_one_class_it_was_handed(self):
        rule = recurrence.parse(None, first_start=self.monday_5pm)
        self.assertFalse(rule.repeats)
        self.assertEqual(recurrence.build_occurrences(self.monday_5pm, rule), [self.monday_5pm])

    def test_weekly_on_chosen_days(self):
        self.assertEqual(
            self.labels(
                self.occurrences(
                    frequency="WEEKLY", weekdays=[0, 2, 4], end_mode="COUNT", count=7
                )
            ),
            [
                "Mon 11/30 05:00 PM",
                "Wed 12/02 05:00 PM",
                "Fri 12/04 05:00 PM",
                "Mon 12/07 05:00 PM",
                "Wed 12/09 05:00 PM",
                "Fri 12/11 05:00 PM",
                "Mon 12/14 05:00 PM",
            ],
        )

    def test_weekly_with_no_days_chosen_uses_the_first_class_s_own_day(self):
        starts = self.occurrences(frequency="WEEKLY", end_mode="COUNT", count=3)
        self.assertEqual(
            self.labels(starts),
            ["Mon 11/30 05:00 PM", "Mon 12/07 05:00 PM", "Mon 12/14 05:00 PM"],
        )

    def test_every_other_week_keeps_both_days_inside_one_fortnight(self):
        # Anchored on the Monday of the first class's week, so Tue and Thu
        # stay together rather than drifting a week apart.
        self.assertEqual(
            self.labels(
                self.occurrences(
                    frequency="WEEKLY",
                    weekdays=[1, 3],
                    interval=2,
                    end_mode="COUNT",
                    count=4,
                )
            ),
            [
                "Tue 12/01 05:00 PM",
                "Thu 12/03 05:00 PM",
                "Tue 12/15 05:00 PM",
                "Thu 12/17 05:00 PM",
            ],
        )

    def test_daily_until_a_date_is_inclusive(self):
        starts = self.occurrences(frequency="DAILY", end_mode="UNTIL", until="2026-12-05")
        self.assertEqual(len(starts), 6)
        self.assertEqual(to_display(starts[-1]).date(), date(2026, 12, 5))

    def test_daily_rolls_over_a_year_boundary(self):
        start = combine_in_display_tz(date(2026, 12, 28), time(9, 0))
        rule = recurrence.parse(
            {"frequency": "DAILY", "end_mode": "COUNT", "count": 8}, first_start=start
        )
        dates = [format_date(moment) for moment in recurrence.build_occurrences(start, rule)]
        self.assertEqual(dates[0], "12/28/2026")
        self.assertEqual(dates[-1], "01/04/2027")

    def test_a_weekly_class_keeps_its_hour_across_the_spring_change(self):
        """The reason dates are stepped on the wall clock and not in UTC.

        8 March 2026 is the US spring-forward. Adding seven days to the UTC
        instant would move the second and third classes to 6:00 PM for every
        student who was told 5:00.
        """
        start = combine_in_display_tz(date(2026, 3, 2), time(17, 0))
        rule = recurrence.parse(
            {"frequency": "WEEKLY", "weekdays": [0], "end_mode": "COUNT", "count": 3},
            first_start=start,
        )
        starts = recurrence.build_occurrences(start, rule)

        self.assertEqual([format_time(moment) for moment in starts], ["5:00 PM ET"] * 3)
        # And the instants really are different offsets from UTC.
        self.assertEqual(starts[0].hour, 22)
        self.assertEqual(starts[1].hour, 21)

    def test_describe_says_what_was_asked_for_and_what_it_produced(self):
        rule = self.parse(frequency="WEEKLY", weekdays=[0, 2, 4], end_mode="COUNT", count=7)
        starts = recurrence.build_occurrences(self.monday_5pm, rule)
        self.assertEqual(
            recurrence.describe(rule, starts),
            "Weekly on Mon, Wed, Fri · 7 classes through Dec 14, 2026",
        )

    def test_a_rule_that_produces_one_date_describes_itself_as_nothing(self):
        rule = self.parse(frequency="DAILY", end_mode="COUNT", count=1)
        starts = recurrence.build_occurrences(self.monday_5pm, rule)
        self.assertEqual(recurrence.describe(rule, starts), "")

    def test_refusals(self):
        for payload, fragment in (
            ({"frequency": "MONTHLY"}, "daily or weekly"),
            ({"frequency": "DAILY", "interval": 0}, "at least 1"),
            ({"frequency": "DAILY", "interval": 99}, "at most every"),
            ({"frequency": "DAILY", "end_mode": "COUNT", "count": 500}, "at most"),
            ({"frequency": "DAILY", "end_mode": "UNTIL"}, "ends on"),
            (
                {"frequency": "DAILY", "end_mode": "UNTIL", "until": "2026-11-01"},
                "on or after",
            ),
            (
                {"frequency": "DAILY", "end_mode": "UNTIL", "until": "2030-01-01"},
                "up to a year",
            ),
            ({"frequency": "WEEKLY", "weekdays": [9]}, "days of the week"),
        ):
            with self.subTest(payload=payload):
                with self.assertRaises(recurrence.RecurrenceError) as caught:
                    recurrence.parse(payload, first_start=self.monday_5pm)
                self.assertIn(fragment, str(caught.exception))


class SchedulingASeriesTests(TestCase):
    def setUp(self):
        self.teacher = make_user("coach", "TEACHER")
        self.student = make_user("athlete", "STUDENT")
        self.course = make_course()
        assign_teacher(self.course, self.teacher)
        enrol(self.course, self.student)
        # Three days out, at 5 PM on the programme's own clock.
        self.start = combine_in_display_tz(
            to_display(timezone.now() + timedelta(days=3)).date(), time(17, 0)
        )

    def schedule(self, **payload):
        rule = recurrence.parse(payload, first_start=self.start) if payload else None
        return schedule_classes(
            teacher=self.teacher,
            course=self.course,
            title="Film Review",
            scheduled_at=self.start,
            duration_minutes=60,
            recurrence=rule,
        )

    def test_every_occurrence_is_a_real_class_sharing_one_series_id(self):
        sessions = self.schedule(
            frequency="WEEKLY", weekdays=[0, 2, 4], end_mode="COUNT", count=6
        )

        self.assertEqual(len(sessions), 6)
        self.assertEqual(ClassSession.objects.count(), 6)
        self.assertEqual(len({session.series_id for session in sessions}), 1)
        self.assertIsNotNone(sessions[0].series_id)
        # Each one is a whole class, with its own channel to be joined on.
        self.assertEqual(len({session.channel_name for session in sessions}), 6)

    def test_a_one_off_class_carries_no_series(self):
        sessions = self.schedule()
        self.assertEqual(len(sessions), 1)
        self.assertIsNone(sessions[0].series_id)
        self.assertEqual(sessions[0].recurrence_summary, "")

    def test_the_students_are_told_once_about_the_whole_series(self):
        Notification.objects.all().delete()
        sessions = self.schedule(frequency="DAILY", end_mode="COUNT", count=5)

        notices = Notification.objects.filter(verb="class_scheduled")
        self.assertEqual(notices.count(), 1)
        self.assertIn("5 classes", notices.first().message)
        self.assertEqual(notices.first().related_object_id, sessions[0].pk)

    def test_a_clash_anywhere_in_the_series_leaves_nothing_behind(self):
        """Atomic, so the teacher is not handed rows they were told failed."""
        blocker_start = self.start + timedelta(days=2)
        schedule_classes(
            teacher=self.teacher,
            course=self.course,
            title="Already booked",
            scheduled_at=blocker_start,
            duration_minutes=60,
        )
        before = ClassSession.objects.count()

        with self.assertRaises(SessionScheduleError):
            self.schedule(frequency="DAILY", end_mode="COUNT", count=5)

        self.assertEqual(ClassSession.objects.count(), before)

    def test_the_longest_class_the_form_allows_can_still_repeat_daily(self):
        """Eight hours a day, every day, is not a self-overlap — and must not
        be read as one. The guard below is the floor under that arithmetic,
        not a rule the form can currently trip."""
        sessions = schedule_classes(
            teacher=self.teacher,
            course=self.course,
            title="Intensive",
            scheduled_at=self.start,
            duration_minutes=480,
            recurrence=recurrence.parse(
                {"frequency": "DAILY", "end_mode": "COUNT", "count": 3},
                first_start=self.start,
            ),
        )
        self.assertEqual(len(sessions), 3)

    def test_occurrences_closer_together_than_the_class_is_long_are_refused(self):
        """The guard itself, called directly.

        Unreachable through the form today (the shortest gap a rule produces
        is a day and a class runs at most eight hours), so it is pinned here
        rather than through a payload — a longer maximum duration or an
        hourly interval would otherwise land as rows nobody asked for.
        """
        starts = [self.start + timedelta(hours=index) for index in range(3)]
        with self.assertRaises(SessionScheduleError) as caught:
            _assert_series_does_not_clash_with_itself(starts, 90)
        self.assertIn("overlap each other", str(caught.exception))

    def test_series_from_is_this_class_and_the_ones_after_it(self):
        sessions = self.schedule(frequency="DAILY", end_mode="COUNT", count=5)
        following = list(series_from(sessions[2]))
        self.assertEqual([item.pk for item in following], [s.pk for s in sessions[2:]])

    def test_series_from_a_one_off_class_is_only_that_class(self):
        sessions = self.schedule()
        self.assertEqual([item.pk for item in series_from(sessions[0])], [sessions[0].pk])


class EditingAndCancellingASeriesTests(TestCase):
    def setUp(self):
        self.teacher = make_user("coach", "TEACHER")
        self.student = make_user("athlete", "STUDENT")
        self.course = make_course()
        assign_teacher(self.course, self.teacher)
        enrol(self.course, self.student)
        start = combine_in_display_tz(
            to_display(timezone.now() + timedelta(days=3)).date(), time(17, 0)
        )
        self.sessions = schedule_classes(
            teacher=self.teacher,
            course=self.course,
            title="Film Review",
            scheduled_at=start,
            duration_minutes=60,
            recurrence=recurrence.parse(
                {"frequency": "DAILY", "end_mode": "COUNT", "count": 5},
                first_start=start,
            ),
        )

    def test_a_shared_field_carries_across_the_rest_of_the_series(self):
        update_series(self.sessions[1], title="Film Review (revised)")

        titles = list(
            ClassSession.objects.order_by("scheduled_at").values_list("title", flat=True)
        )
        self.assertEqual(
            titles,
            ["Film Review"] + ["Film Review (revised)"] * 4,
        )

    def test_a_new_time_moves_the_later_classes_to_that_time_of_day(self):
        moved = to_display(self.sessions[1].scheduled_at).replace(hour=19, minute=30)
        update_series(self.sessions[1], scheduled_at=moved)

        later = ClassSession.objects.order_by("scheduled_at")
        times = [format_time(item.scheduled_at) for item in later]
        # The first class keeps its own slot; this one and the rest move.
        self.assertEqual(times[0], "5:00 PM ET")
        self.assertEqual(times[1:], ["7:30 PM ET"] * 4)
        # Each later class keeps its own *date*.
        self.assertEqual(
            [format_date(item.scheduled_at) for item in later],
            [format_date(item.scheduled_at) for item in self.sessions],
        )

    def test_moving_a_series_tells_the_students_once(self):
        Notification.objects.filter(verb="class_rescheduled").delete()
        moved = to_display(self.sessions[1].scheduled_at).replace(hour=19, minute=30)
        update_series(self.sessions[1], scheduled_at=moved)

        self.assertEqual(Notification.objects.filter(verb="class_rescheduled").count(), 1)

    def test_cancelling_the_rest_leaves_the_earlier_classes_alone(self):
        cancelled = cancel_series(self.sessions[2], "The coach is away.")

        self.assertEqual(len(cancelled), 3)
        statuses = list(
            ClassSession.objects.order_by("scheduled_at").values_list("status", flat=True)
        )
        self.assertEqual(
            statuses,
            ["SCHEDULED", "SCHEDULED", "CANCELLED", "CANCELLED", "CANCELLED"],
        )

    def test_cancelling_a_series_tells_the_students_once(self):
        Notification.objects.filter(verb="class_cancelled").delete()
        cancel_series(self.sessions[0], "Called off.")

        notices = Notification.objects.filter(verb="class_cancelled")
        self.assertEqual(notices.count(), 1)
        self.assertIn("5 classes", notices.first().message)


class SeriesApiTests(APITestCase):
    """The scope the browser asks for, over the wire."""

    def setUp(self):
        self.teacher = make_user("apicoach", "TEACHER")
        self.student = make_user("apiathlete", "STUDENT")
        self.course = make_course()
        assign_teacher(self.course, self.teacher)
        enrol(self.course, self.student)
        self.client.force_authenticate(user=self.teacher)
        self.start = combine_in_display_tz(
            to_display(timezone.now() + timedelta(days=4)).date(), time(17, 0)
        )

    def create(self, **payload):
        body = {
            "course": self.course.pk,
            "title": "Film Review",
            "scheduled_at": self.start.isoformat(),
            "duration_minutes": 60,
        }
        body.update(payload)
        return self.client.post(reverse("class-sessions-teacher-list"), body, format="json")

    def test_creating_a_repeat_returns_the_first_class_and_what_the_series_is(self):
        response = self.create(
            recurrence={
                "frequency": "WEEKLY",
                "weekdays": [0, 2],
                "end_mode": "COUNT",
                "count": 4,
            }
        )

        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        data = response.json()["data"]
        self.assertEqual(data["series"]["count"], 4)
        self.assertIsNotNone(data["series"]["series_id"])
        self.assertIn("Weekly on Mon, Wed", data["series"]["summary"])
        self.assertEqual(data["series_size"], 4)
        self.assertIn("4 classes scheduled", response.json()["message"])
        self.assertEqual(ClassSession.objects.count(), 4)

    def test_a_malformed_rule_is_a_field_error_rather_than_a_500(self):
        response = self.create(recurrence={"frequency": "FORTNIGHTLY"})
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("recurrence", response.json()["message"].lower() + str(response.json()))

    def test_a_one_off_class_reports_no_series(self):
        data = self.create().json()["data"]
        self.assertEqual(data["series"]["count"], 1)
        self.assertIsNone(data["series_id"])
        self.assertEqual(data["series_size"], 0)

    def test_patching_with_scope_series_changes_the_following_classes(self):
        self.create(recurrence={"frequency": "DAILY", "end_mode": "COUNT", "count": 4})
        second = ClassSession.objects.order_by("scheduled_at")[1]

        response = self.client.patch(
            reverse("class-sessions-teacher-detail", args=[second.pk]) + "?scope=series",
            {"title": "Film Review II"},
            format="json",
        )

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertIn("the 2 after it", response.json()["message"])
        self.assertEqual(ClassSession.objects.filter(title="Film Review II").count(), 3)

    def test_patching_without_a_scope_changes_only_that_class(self):
        self.create(recurrence={"frequency": "DAILY", "end_mode": "COUNT", "count": 4})
        second = ClassSession.objects.order_by("scheduled_at")[1]

        self.client.patch(
            reverse("class-sessions-teacher-detail", args=[second.pk]),
            {"title": "Only this one"},
            format="json",
        )

        self.assertEqual(ClassSession.objects.filter(title="Only this one").count(), 1)

    def test_deleting_with_scope_series_removes_the_rest_of_it(self):
        self.create(recurrence={"frequency": "DAILY", "end_mode": "COUNT", "count": 5})
        third = ClassSession.objects.order_by("scheduled_at")[2]

        response = self.client.delete(
            reverse("class-sessions-teacher-detail", args=[third.pk]) + "?scope=series",
            format="json",
        )

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.json()["data"]["cancelled"], 3)
        # Nobody had joined any of them, so they are gone rather than kept.
        self.assertEqual(ClassSession.objects.count(), 2)

    def test_a_series_class_somebody_joined_is_kept_with_the_reason(self):
        self.create(recurrence={"frequency": "DAILY", "end_mode": "COUNT", "count": 4})
        sessions = list(ClassSession.objects.order_by("scheduled_at"))
        joined_at = timezone.now()
        ClassSessionAttendance.objects.create(
            session=sessions[1],
            user=self.student,
            first_joined_at=joined_at,
            last_joined_at=joined_at,
        )

        response = self.client.delete(
            reverse("class-sessions-teacher-detail", args=[sessions[0].pk]) + "?scope=series",
            {"cancellation_reason": "Coach is away."},
            format="json",
        )

        self.assertEqual(response.json()["data"]["kept"], 1)
        remaining = list(ClassSession.objects.all())
        self.assertEqual([item.pk for item in remaining], [sessions[1].pk])
        self.assertEqual(remaining[0].status, ClassSession.SessionStatus.CANCELLED)
        self.assertEqual(remaining[0].cancellation_reason, "Coach is away.")

    def test_scope_series_on_a_one_off_class_falls_back_to_the_single_rule(self):
        created = self.create().json()["data"]
        response = self.client.delete(
            reverse("class-sessions-teacher-detail", args=[created["id"]]) + "?scope=series",
            format="json",
        )
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(ClassSession.objects.count(), 0)

    def test_the_series_count_is_annotated_onto_the_listing(self):
        """Not counted per card.

        A timetable renders twenty of these, so the count rides along on the
        listing's own query (`services._annotated`). The serializer keeps a
        fallback for the handful of places that serialize a plain instance —
        this pins that the listing never needs it.
        """
        self.create(recurrence={"frequency": "DAILY", "end_mode": "COUNT", "count": 4})

        rows = list(teacher_sessions(self.teacher).order_by("scheduled_at"))
        self.assertEqual([row.series_remaining for row in rows], [4, 3, 2, 1])

        response = self.client.get(reverse("class-sessions-teacher-list") + "?scope=upcoming")
        self.assertEqual(
            [row["series_size"] for row in response.json()["data"]["results"]],
            [4, 3, 2, 1],
        )

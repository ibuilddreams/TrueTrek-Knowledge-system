"""The advisor meeting subsystem: availability, booking, and the room door.

The cases that matter here are the ones where getting it wrong is expensive:
a slot double-booked by two students at once, a room that opens for somebody
who is not a party to the meeting, and a decline with no reason attached.
"""

from datetime import time, timedelta, timezone as dt_timezone

from django.contrib.auth import get_user_model
from django.db import IntegrityError, transaction
from django.test import TestCase, override_settings
from django.urls import reverse
from django.utils import timezone
from rest_framework.test import APIClient

from common.dates import combine_in_display_tz, to_display
from notifications.models import Notification

from .. import meetings as svc
from ..exceptions import (
    MeetingAccessDeniedError,
    MeetingNotBookableError,
    MeetingNotJoinableError,
    MeetingTransitionError,
)
from ..models import AdvisorAvailability, AdvisorMeeting

UserModel = get_user_model()

# A valid-looking Agora pair, so token signing is exercised for real rather
# than mocked. These are not credentials for anything.
FAKE_APP_ID = "a" * 32
FAKE_APP_CERTIFICATE = "b" * 32


def make_user(username, role, **extra):
    return UserModel.objects.create_user(
        username=username,
        email=f"{username}@example.com",
        password="StrongPass123!",
        name=username.title(),
        role=role,
        **extra,
    )


def next_weekday_at(weekday, hour, *, weeks_ahead=1):
    """An aware datetime on the next occurrence of `weekday` at `hour`:00,
    **on the programme's clock**.

    Always at least a week out, so it can never collide with
    `MIN_LEAD_MINUTES` or with today's clock.

    Built with `combine_in_display_tz` rather than against the server's
    timezone, because that is what an availability window means: the advisor
    typed a wall-clock hour and it is read on US Eastern, not on UTC. A
    helper that disagreed would make these tests pass against the bug rather
    than against the promise.
    """
    today = to_display(timezone.now()).date()
    ahead = (weekday - today.weekday()) % 7
    day = today + timedelta(days=ahead + 7 * weeks_ahead)
    return combine_in_display_tz(day, time(hour, 0))


class AdvisorTestCase(TestCase):
    def setUp(self):
        self.student = make_user("student", UserModel.Roles.STUDENT)
        self.other_student = make_user("student2", UserModel.Roles.STUDENT)
        self.advisor = make_user("advisor", UserModel.Roles.TEACHER, is_advisor=True)
        self.plain_teacher = make_user("teacher", UserModel.Roles.TEACHER)

        # Monday and Wednesday, 09:00–11:00 → four 30-minute slots a day.
        for weekday in (AdvisorAvailability.Weekday.MONDAY, AdvisorAvailability.Weekday.WEDNESDAY):
            AdvisorAvailability.objects.create(
                advisor=self.advisor,
                weekday=weekday,
                start_time=time(9, 0),
                end_time=time(11, 0),
            )

    def api(self, user):
        client = APIClient()
        client.force_authenticate(user=user)
        return client


# ---------------------------------------------------------------------------
# Who is an advisor
# ---------------------------------------------------------------------------


class RosterTests(AdvisorTestCase):
    def test_roster_is_only_flagged_active_teachers(self):
        names = set(svc.human_advisors().values_list("username", flat=True))
        self.assertEqual(names, {"advisor"})

    def test_suspended_advisor_leaves_the_roster(self):
        self.advisor.account_status = UserModel.AccountStatus.SUSPENDED
        self.advisor.save(update_fields=["account_status"])
        self.assertFalse(svc.human_advisors().exists())
        self.assertIsNone(svc.get_advisor(self.advisor.pk))

    def test_roster_matches_messaging_definition(self):
        """The picker and auto-assignment must never disagree."""
        from messaging.services import advisor_queryset

        self.assertEqual(
            set(svc.human_advisors().values_list("pk", flat=True)),
            set(advisor_queryset().values_list("pk", flat=True)),
        )


# ---------------------------------------------------------------------------
# Availability and slots
# ---------------------------------------------------------------------------


class AvailabilityTests(AdvisorTestCase):
    def test_slots_are_cut_from_the_window(self):
        monday = next_weekday_at(0, 9)
        slots = svc.available_slots(self.advisor, days=14)
        on_that_monday = [
            s for s in slots if to_display(s).date() == to_display(monday).date()
        ]
        self.assertEqual(len(on_that_monday), 4)  # 09:00, 09:30, 10:00, 10:30
        self.assertEqual(to_display(on_that_monday[0]).hour, 9)

    def test_a_window_is_read_on_the_programmes_clock_not_the_servers(self):
        """The 9 AM an advisor types is the 9 AM ET a student is offered.

        `settings.TIME_ZONE` is UTC while every time this product shows is
        Eastern, so reading these naive windows against the *server's* clock
        handed students a 9:00 window as a 4:00 AM ET slot — five hours early,
        every window, all year, with nothing on either screen saying so. This
        is that bug pinned from both ends: the hour a student reads, and the
        instant the row actually holds.
        """
        monday = next_weekday_at(0, 9)
        slots = svc.available_slots(self.advisor, days=14)
        first = next(
            s for s in slots if to_display(s).date() == to_display(monday).date()
        )

        # What the student's screen prints, which is the whole point.
        self.assertEqual(to_display(first).hour, 9)
        self.assertEqual(to_display(first).minute, 0)
        # And the stored instant is the one that wall-clock hour really means.
        self.assertEqual(first, monday)
        # Written out in full for the day this was found: 9 AM ET in December
        # is 14:00 UTC, not 09:00.
        self.assertNotEqual(first.astimezone(dt_timezone.utc).hour, 9)

    def test_no_slots_on_a_day_with_no_window(self):
        tuesday = to_display(next_weekday_at(1, 9)).date()
        slots = svc.available_slots(self.advisor, days=14)
        self.assertFalse([s for s in slots if to_display(s).date() == tuesday])

    def test_the_clock_is_named_for_the_screens_that_print_these_times(self):
        """Both the advisor's editor and the student's picker print a zone
        label, and both take it from here rather than hard-coding one."""
        zone = svc.availability_timezone()
        self.assertEqual(zone["name"], "America/New_York")
        self.assertEqual(zone["label"], "ET")

    def test_inactive_window_offers_nothing(self):
        AdvisorAvailability.objects.update(is_active=False)
        self.assertEqual(svc.available_slots(self.advisor), [])

    def test_advisor_with_no_windows_offers_nothing(self):
        AdvisorAvailability.objects.all().delete()
        self.assertEqual(svc.available_slots(self.advisor), [])

    def test_slots_inside_the_lead_time_are_withheld(self):
        """A slot an hour away is not bookable; the same slot a week later is."""
        soon = timezone.now() + timedelta(minutes=svc.MIN_LEAD_MINUTES // 2)
        AdvisorAvailability.objects.all().delete()
        # On the programme's clock, because that is the clock the window the
        # test is about to write will be read on.
        local = to_display(soon)
        AdvisorAvailability.objects.create(
            advisor=self.advisor,
            weekday=local.weekday(),
            start_time=time(local.hour, 0),
            end_time=time(min(local.hour + 2, 23), 0),
        )
        slots = svc.available_slots(self.advisor, days=1)
        self.assertTrue(all(s >= timezone.now() for s in slots))
        self.assertFalse(
            [s for s in slots if s < timezone.now() + timedelta(minutes=svc.MIN_LEAD_MINUTES)]
        )

    def test_booked_slot_disappears_and_a_declined_one_returns(self):
        slot = svc.available_slots(self.advisor)[0]
        meeting = svc.request_meeting(
            student=self.student, advisor=self.advisor, topic="NIL", scheduled_at=slot
        )
        self.assertNotIn(slot, svc.available_slots(self.advisor))

        svc.respond_to_meeting(meeting, advisor=self.advisor, accept=False, note="Clash.")
        self.assertIn(slot, svc.available_slots(self.advisor))

    def test_set_availability_replaces_the_whole_pattern(self):
        svc.set_availability(
            self.advisor,
            [{"weekday": 4, "start_time": time(14, 0), "end_time": time(15, 0)}],
        )
        windows = list(svc.availability_for(self.advisor))
        self.assertEqual(len(windows), 1)
        self.assertEqual(windows[0].weekday, 4)

    def test_withdrawing_availability_keeps_existing_bookings(self):
        slot = svc.available_slots(self.advisor)[0]
        meeting = svc.request_meeting(
            student=self.student, advisor=self.advisor, topic="NIL", scheduled_at=slot
        )
        svc.set_availability(self.advisor, [])
        meeting.refresh_from_db()
        self.assertEqual(meeting.status, AdvisorMeeting.Status.REQUESTED)


# ---------------------------------------------------------------------------
# Booking
# ---------------------------------------------------------------------------


class RequestMeetingTests(AdvisorTestCase):
    def test_request_creates_a_meeting_and_notifies_the_advisor(self):
        slot = svc.available_slots(self.advisor)[0]
        meeting = svc.request_meeting(
            student=self.student, advisor=self.advisor, topic="Recruiting", scheduled_at=slot
        )
        self.assertEqual(meeting.status, AdvisorMeeting.Status.REQUESTED)
        self.assertEqual(meeting.duration_minutes, svc.SLOT_MINUTES)
        self.assertTrue(meeting.channel_name.startswith("adv-"))
        self.assertTrue(
            Notification.objects.filter(
                recipient=self.advisor, related_object_type="advisor_meeting"
            ).exists()
        )

    def test_a_slot_outside_availability_is_refused(self):
        tuesday = next_weekday_at(1, 9)  # no Tuesday window
        with self.assertRaises(MeetingNotBookableError):
            svc.request_meeting(
                student=self.student, advisor=self.advisor, topic="x", scheduled_at=tuesday
            )

    def test_a_taken_slot_is_refused_for_the_second_student(self):
        slot = svc.available_slots(self.advisor)[0]
        svc.request_meeting(
            student=self.student, advisor=self.advisor, topic="first", scheduled_at=slot
        )
        with self.assertRaises(MeetingNotBookableError):
            svc.request_meeting(
                student=self.other_student,
                advisor=self.advisor,
                topic="second",
                scheduled_at=slot,
            )

    def test_the_database_refuses_a_double_booking_even_without_the_service_check(self):
        """The constraint is the real guard — two students can submit at once."""
        slot = svc.available_slots(self.advisor)[0]
        AdvisorMeeting.objects.create(
            student=self.student, advisor=self.advisor, topic="first", scheduled_at=slot
        )
        with self.assertRaises(IntegrityError):
            with transaction.atomic():
                AdvisorMeeting.objects.create(
                    student=self.other_student,
                    advisor=self.advisor,
                    topic="second",
                    scheduled_at=slot,
                )

    def test_a_cancelled_booking_frees_the_slot_at_database_level(self):
        slot = svc.available_slots(self.advisor)[0]
        first = AdvisorMeeting.objects.create(
            student=self.student,
            advisor=self.advisor,
            topic="first",
            scheduled_at=slot,
            status=AdvisorMeeting.Status.CANCELLED,
        )
        second = AdvisorMeeting.objects.create(
            student=self.other_student, advisor=self.advisor, topic="second", scheduled_at=slot
        )
        self.assertNotEqual(first.pk, second.pk)


# ---------------------------------------------------------------------------
# Responding and cancelling
# ---------------------------------------------------------------------------


class RespondTests(AdvisorTestCase):
    def _requested(self):
        slot = svc.available_slots(self.advisor)[0]
        return svc.request_meeting(
            student=self.student, advisor=self.advisor, topic="NIL", scheduled_at=slot
        )

    def test_confirm_sets_status_and_notifies_the_student(self):
        meeting = svc.respond_to_meeting(self._requested(), advisor=self.advisor, accept=True)
        self.assertEqual(meeting.status, AdvisorMeeting.Status.CONFIRMED)
        self.assertIsNotNone(meeting.responded_at)
        self.assertTrue(Notification.objects.filter(recipient=self.student).exists())

    def test_decline_requires_a_reason(self):
        with self.assertRaises(MeetingTransitionError):
            svc.respond_to_meeting(self._requested(), advisor=self.advisor, accept=False)

    def test_decline_with_a_reason_is_recorded(self):
        meeting = svc.respond_to_meeting(
            self._requested(), advisor=self.advisor, accept=False, note="I am away."
        )
        self.assertEqual(meeting.status, AdvisorMeeting.Status.DECLINED)
        self.assertEqual(meeting.response_note, "I am away.")

    def test_another_advisor_cannot_respond(self):
        other = make_user("advisor2", UserModel.Roles.TEACHER, is_advisor=True)
        with self.assertRaises(MeetingAccessDeniedError):
            svc.respond_to_meeting(self._requested(), advisor=other, accept=True)

    def test_responding_twice_is_refused(self):
        meeting = svc.respond_to_meeting(self._requested(), advisor=self.advisor, accept=True)
        with self.assertRaises(MeetingTransitionError):
            svc.respond_to_meeting(meeting, advisor=self.advisor, accept=True)


class CancelTests(AdvisorTestCase):
    def _confirmed(self):
        slot = svc.available_slots(self.advisor)[0]
        meeting = svc.request_meeting(
            student=self.student, advisor=self.advisor, topic="NIL", scheduled_at=slot
        )
        return svc.respond_to_meeting(meeting, advisor=self.advisor, accept=True)

    def test_student_can_cancel_and_the_advisor_is_told(self):
        meeting = svc.cancel_meeting(self._confirmed(), user=self.student, reason="Exam clash")
        self.assertEqual(meeting.status, AdvisorMeeting.Status.CANCELLED)
        self.assertEqual(meeting.cancelled_by, self.student)
        self.assertTrue(
            Notification.objects.filter(recipient=self.advisor, title="Meeting cancelled").exists()
        )

    def test_advisor_can_cancel_and_the_student_is_told(self):
        meeting = svc.cancel_meeting(self._confirmed(), user=self.advisor)
        self.assertEqual(meeting.cancelled_by, self.advisor)
        self.assertTrue(
            Notification.objects.filter(recipient=self.student, title="Meeting cancelled").exists()
        )

    def test_a_stranger_cannot_cancel(self):
        with self.assertRaises(MeetingAccessDeniedError):
            svc.cancel_meeting(self._confirmed(), user=self.other_student)

    def test_cancelling_twice_is_refused(self):
        meeting = svc.cancel_meeting(self._confirmed(), user=self.student)
        with self.assertRaises(MeetingTransitionError):
            svc.cancel_meeting(meeting, user=self.student)


# ---------------------------------------------------------------------------
# The clock and the door
# ---------------------------------------------------------------------------


@override_settings(AGORA_APP_ID=FAKE_APP_ID, AGORA_APP_CERTIFICATE=FAKE_APP_CERTIFICATE)
class RoomTests(AdvisorTestCase):
    def _meeting(self, *, minutes_from_now, status=AdvisorMeeting.Status.CONFIRMED):
        return AdvisorMeeting.objects.create(
            student=self.student,
            advisor=self.advisor,
            topic="NIL",
            scheduled_at=timezone.now() + timedelta(minutes=minutes_from_now),
            duration_minutes=svc.SLOT_MINUTES,
            status=status,
        )

    def test_states_follow_the_clock_only_once_confirmed(self):
        self.assertEqual(svc.live_state(self._meeting(minutes_from_now=120)), svc.UPCOMING)
        self.assertEqual(svc.live_state(self._meeting(minutes_from_now=-5)), svc.LIVE)
        self.assertEqual(
            svc.live_state(self._meeting(minutes_from_now=-(svc.SLOT_MINUTES + 60))), svc.ENDED
        )

    def test_unconfirmed_states_are_reported_as_themselves(self):
        self.assertEqual(
            svc.live_state(
                self._meeting(minutes_from_now=60, status=AdvisorMeeting.Status.REQUESTED)
            ),
            svc.REQUESTED,
        )
        self.assertEqual(
            svc.live_state(
                self._meeting(minutes_from_now=60, status=AdvisorMeeting.Status.CANCELLED)
            ),
            svc.CANCELLED,
        )

    def test_room_opens_a_few_minutes_early_for_both_parties(self):
        meeting = self._meeting(minutes_from_now=svc.JOIN_WINDOW_MINUTES_BEFORE - 1)
        self.assertTrue(svc.can_join_now(meeting, user=self.student))
        self.assertTrue(svc.can_join_now(meeting, user=self.advisor))

    def test_room_is_shut_before_it_opens(self):
        meeting = self._meeting(minutes_from_now=svc.JOIN_WINDOW_MINUTES_BEFORE + 30)
        self.assertFalse(svc.can_join_now(meeting, user=self.student))
        with self.assertRaises(MeetingNotJoinableError):
            svc.issue_meeting_credentials(meeting=meeting, user=self.student)

    def test_an_unconfirmed_meeting_has_no_room(self):
        meeting = self._meeting(minutes_from_now=0, status=AdvisorMeeting.Status.REQUESTED)
        with self.assertRaises(MeetingNotJoinableError):
            svc.issue_meeting_credentials(meeting=meeting, user=self.student)

    def test_a_cancelled_meeting_has_no_room(self):
        meeting = self._meeting(minutes_from_now=0, status=AdvisorMeeting.Status.CANCELLED)
        with self.assertRaises(MeetingNotJoinableError):
            svc.issue_meeting_credentials(meeting=meeting, user=self.advisor)

    def test_a_non_participant_is_refused_even_while_the_room_is_open(self):
        meeting = self._meeting(minutes_from_now=0)
        with self.assertRaises(MeetingAccessDeniedError):
            svc.issue_meeting_credentials(meeting=meeting, user=self.other_student)

    def test_credentials_are_bound_to_the_channel_and_the_person(self):
        meeting = self._meeting(minutes_from_now=0)
        payload = svc.issue_meeting_credentials(meeting=meeting, user=self.student)
        self.assertEqual(payload["channel_name"], meeting.channel_name)
        self.assertEqual(payload["uid"], self.student.pk)
        self.assertEqual(payload["role"], "student")
        self.assertTrue(payload["token"].startswith("007"))
        # The list-of-objects shape `useAgoraCall` reads, same as a class.
        self.assertEqual(
            {row["uid"] for row in payload["roster"]}, {self.student.pk, self.advisor.pk}
        )
        self.assertEqual(
            {row["role"] for row in payload["roster"]}, {"student", "advisor"}
        )

    def test_joining_records_arrival_once_per_person(self):
        meeting = self._meeting(minutes_from_now=0)
        svc.issue_meeting_credentials(meeting=meeting, user=self.student)
        meeting.refresh_from_db()
        first_seen = meeting.student_joined_at
        self.assertIsNotNone(first_seen)
        self.assertIsNone(meeting.advisor_joined_at)

        svc.issue_meeting_credentials(meeting=meeting, user=self.student)
        meeting.refresh_from_db()
        self.assertEqual(meeting.student_joined_at, first_seen)

    @override_settings(AGORA_APP_ID="", AGORA_APP_CERTIFICATE="")
    def test_an_unconfigured_server_says_so_rather_than_breaking(self):
        from ..exceptions import AdvisorVideoNotConfiguredError

        meeting = self._meeting(minutes_from_now=0)
        with self.assertRaises(AdvisorVideoNotConfiguredError):
            svc.issue_meeting_credentials(meeting=meeting, user=self.student)


# ---------------------------------------------------------------------------
# The HTTP surface
# ---------------------------------------------------------------------------


@override_settings(AGORA_APP_ID=FAKE_APP_ID, AGORA_APP_CERTIFICATE=FAKE_APP_CERTIFICATE)
class ApiTests(AdvisorTestCase):
    def test_roster_endpoint_lists_only_advisors(self):
        response = self.api(self.student).get(reverse("advisor-roster"))
        self.assertEqual(response.status_code, 200)
        ids = [row["id"] for row in response.data["data"]]
        self.assertEqual(ids, [self.advisor.pk])
        self.assertTrue(response.data["data"][0]["accepts_meetings"])

    def test_roster_requires_authentication(self):
        self.assertEqual(APIClient().get(reverse("advisor-roster")).status_code, 401)

    def test_slots_endpoint_returns_bookable_times(self):
        url = reverse("advisor-slots", args=[self.advisor.pk])
        response = self.api(self.student).get(url)
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data["data"]["slot_minutes"], svc.SLOT_MINUTES)
        self.assertTrue(response.data["data"]["slots"])

    def test_slots_for_a_non_advisor_is_a_404(self):
        url = reverse("advisor-slots", args=[self.plain_teacher.pk])
        self.assertEqual(self.api(self.student).get(url).status_code, 404)

    def test_booking_then_listing(self):
        slot = svc.available_slots(self.advisor)[0]
        response = self.api(self.student).post(
            reverse("advisor-meetings"),
            {"advisor_id": self.advisor.pk, "topic": "NIL", "scheduled_at": slot.isoformat()},
            format="json",
        )
        self.assertEqual(response.status_code, 201)
        self.assertEqual(response.data["data"]["status"], "REQUESTED")
        self.assertNotIn("channel_name", response.data["data"])

        listed = self.api(self.student).get(reverse("advisor-meetings"))
        self.assertEqual(len(listed.data["data"]), 1)
        self.assertEqual(listed.data["data"][0]["viewer_role"], "student")

    def test_a_taken_slot_returns_409(self):
        slot = svc.available_slots(self.advisor)[0]
        svc.request_meeting(
            student=self.other_student, advisor=self.advisor, topic="x", scheduled_at=slot
        )
        response = self.api(self.student).post(
            reverse("advisor-meetings"),
            {"advisor_id": self.advisor.pk, "topic": "NIL", "scheduled_at": slot.isoformat()},
            format="json",
        )
        self.assertEqual(response.status_code, 409)

    def test_meetings_list_is_scoped_to_the_caller(self):
        slot = svc.available_slots(self.advisor)[0]
        svc.request_meeting(
            student=self.student, advisor=self.advisor, topic="NIL", scheduled_at=slot
        )
        response = self.api(self.other_student).get(reverse("advisor-meetings"))
        self.assertEqual(response.data["data"], [])

        advisor_view = self.api(self.advisor).get(reverse("advisor-meetings"))
        self.assertEqual(len(advisor_view.data["data"]), 1)
        self.assertEqual(advisor_view.data["data"][0]["viewer_role"], "advisor")

    def test_only_the_advisor_may_respond(self):
        slot = svc.available_slots(self.advisor)[0]
        meeting = svc.request_meeting(
            student=self.student, advisor=self.advisor, topic="NIL", scheduled_at=slot
        )
        url = reverse("advisor-meeting-respond", args=[meeting.pk])

        # A student is not an advisor at all — the permission class refuses.
        self.assertEqual(
            self.api(self.student).post(url, {"accept": True}, format="json").status_code, 403
        )
        # Another advisor is an advisor, but not *this* meeting's.
        other = make_user("advisor3", UserModel.Roles.TEACHER, is_advisor=True)
        self.assertEqual(
            self.api(other).post(url, {"accept": True}, format="json").status_code, 404
        )

        ok = self.api(self.advisor).post(url, {"accept": True}, format="json")
        self.assertEqual(ok.status_code, 200)
        self.assertEqual(ok.data["data"]["status"], "CONFIRMED")

    def test_room_endpoint_mints_credentials_only_inside_the_window(self):
        meeting = AdvisorMeeting.objects.create(
            student=self.student,
            advisor=self.advisor,
            topic="NIL",
            scheduled_at=timezone.now(),
            status=AdvisorMeeting.Status.CONFIRMED,
        )
        url = reverse("advisor-meeting-room", args=[meeting.pk])

        response = self.api(self.student).post(url)
        self.assertEqual(response.status_code, 200)
        self.assertIn("token", response.data["data"])

        # Somebody who is not a party to it cannot even see that it exists.
        self.assertEqual(self.api(self.other_student).post(url).status_code, 404)

    def test_availability_endpoint_is_advisor_only_and_self_scoped(self):
        url = reverse("advisor-availability")
        self.assertEqual(self.api(self.student).get(url).status_code, 403)

        response = self.api(self.advisor).put(
            url,
            {"windows": [{"weekday": 4, "start_time": "14:00", "end_time": "15:00"}]},
            format="json",
        )
        self.assertEqual(response.status_code, 200)
        self.assertEqual(len(response.data["data"]["windows"]), 1)
        self.assertEqual(
            list(svc.availability_for(self.advisor).values_list("weekday", flat=True)), [4]
        )

    def test_availability_rejects_a_window_that_ends_before_it_starts(self):
        response = self.api(self.advisor).put(
            reverse("advisor-availability"),
            {"windows": [{"weekday": 1, "start_time": "15:00", "end_time": "14:00"}]},
            format="json",
        )
        self.assertEqual(response.status_code, 400)


class ChosenAdvisorThreadTests(AdvisorTestCase):
    """The Q&A side: picking an advisor must start a thread with *them*."""

    def test_asking_names_the_chosen_advisor(self):
        other = make_user("advisor4", UserModel.Roles.TEACHER, is_advisor=True)
        response = self.api(self.student).post(
            reverse("messaging-advisor-ask"),
            {"body": "How does NIL work?", "advisor_id": other.pk},
            format="json",
        )
        self.assertEqual(response.status_code, 201)

        from messaging.services import get_advisor_conversation

        conversation = get_advisor_conversation(self.student, advisor=other)
        self.assertIsNotNone(conversation)
        self.assertIn(other, (conversation.participant_one, conversation.participant_two))

    def test_a_student_can_hold_a_thread_with_each_advisor(self):
        other = make_user("advisor5", UserModel.Roles.TEACHER, is_advisor=True)
        for advisor in (self.advisor, other):
            self.api(self.student).post(
                reverse("messaging-advisor-ask"),
                {"body": "hello", "advisor_id": advisor.pk},
                format="json",
            )

        from messaging.models import Conversation

        self.assertEqual(
            Conversation.objects.filter(
                conversation_type=Conversation.ConversationType.ADVISOR
            ).count(),
            2,
        )

    def test_omitting_the_advisor_still_auto_assigns(self):
        response = self.api(self.student).post(
            reverse("messaging-advisor-ask"), {"body": "hello"}, format="json"
        )
        self.assertEqual(response.status_code, 201)

    def test_an_unknown_advisor_is_a_404(self):
        response = self.api(self.student).post(
            reverse("messaging-advisor-ask"),
            {"body": "hello", "advisor_id": self.plain_teacher.pk},
            format="json",
        )
        self.assertEqual(response.status_code, 404)


# ---------------------------------------------------------------------------
# The seeded calendar, and the clock it is written on
# ---------------------------------------------------------------------------


class SeededCalendarTests(AdvisorTestCase):
    """The default week an advisor arrives with.

    These are the rows `courses.management.commands._advisor_roster` opens for
    every seeded council member, and they are the one set of windows nobody
    typed — so the clock they are written on is a decision in code rather than
    something a person can be asked about.
    """

    def setUp(self):
        super().setUp()
        AdvisorAvailability.objects.all().delete()

    def test_the_default_week_is_nine_to_five_on_the_programmes_clock(self):
        """The hours a student is offered, not the hours in the column.

        The defaults used to be written 14:00-22:00 *because* windows were
        read as UTC — compensation for the bug, not a working day anybody
        meant. Now that a window means what it says on the programme's clock,
        a seeded advisor's first slot has to read as 9 AM ET.
        """
        from ..availability_defaults import ensure_default_availability

        self.assertEqual(ensure_default_availability(self.advisor), 5)

        monday = next_weekday_at(0, 9)
        slots = svc.available_slots(self.advisor, days=14)
        on_that_monday = [
            s for s in slots if to_display(s).date() == to_display(monday).date()
        ]
        self.assertTrue(on_that_monday)
        self.assertEqual(to_display(on_that_monday[0]).hour, 9)
        # 09:00 through 16:30 inclusive, in half hours: a 9-to-5 day.
        self.assertEqual(len(on_that_monday), 16)
        self.assertEqual(to_display(on_that_monday[-1]).hour, 16)

    def test_opening_a_calendar_twice_changes_nothing(self):
        from ..availability_defaults import ensure_default_availability

        ensure_default_availability(self.advisor)
        self.assertEqual(ensure_default_availability(self.advisor), 0)
        self.assertEqual(AdvisorAvailability.objects.filter(advisor=self.advisor).count(), 5)

    def test_weekends_stay_closed(self):
        from ..availability_defaults import ensure_default_availability

        ensure_default_availability(self.advisor)
        weekdays = set(
            AdvisorAvailability.objects.filter(advisor=self.advisor).values_list(
                "weekday", flat=True
            )
        )
        self.assertEqual(weekdays, {0, 1, 2, 3, 4})

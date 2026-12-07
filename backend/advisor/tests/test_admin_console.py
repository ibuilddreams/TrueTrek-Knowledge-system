"""Admin → Advisors: the roster an admin maintains, and one advisor's queue.

What is pinned here is the part that is easy to get wrong twice over. The
roster is **not** the student's picker — a suspended advisor has to stay on
it, because that is precisely the person an admin opens — and the workload
counts are several aggregates over several joins, which multiply each other's
rows the moment one of them loses its `distinct=True`.

The rest is the boundary: these are the only advisor routes that name
somebody else in the path, so nobody but an admin may call them, and a
teacher nobody flagged is a 404 rather than a page of zeroes under their name.
"""

from datetime import time, timedelta

from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse
from django.utils import timezone
from rest_framework.test import APIClient

from messaging.models import Conversation, Message
from messaging.services import get_or_create_conversation

from ..models import AdvisorAvailability, AdvisorInquiry, AdvisorMeeting

UserModel = get_user_model()


def make_user(username, role, **extra):
    return UserModel.objects.create_user(
        username=username,
        email=f"{username}@example.com",
        password="StrongPass123!",
        name=username.title(),
        role=role,
        **extra,
    )


class AdminAdvisorConsoleTestCase(TestCase):
    def setUp(self):
        self.admin = make_user("boss", UserModel.Roles.ADMIN)
        self.student = make_user("student", UserModel.Roles.STUDENT)

        self.advisor = make_user(
            "advisor", UserModel.Roles.TEACHER, is_advisor=True, first_name="Ada"
        )
        self.other_advisor = make_user(
            "advisor2", UserModel.Roles.TEACHER, is_advisor=True, first_name="Bea"
        )
        self.suspended_advisor = make_user(
            "advisor3",
            UserModel.Roles.TEACHER,
            is_advisor=True,
            first_name="Cyd",
            account_status=UserModel.AccountStatus.SUSPENDED,
        )
        self.plain_teacher = make_user("teacher", UserModel.Roles.TEACHER)

    def api(self, user):
        client = APIClient()
        client.force_authenticate(user=user)
        return client

    def list_url(self):
        return reverse("admin-advisor-list")

    def detail_url(self, advisor):
        return reverse("admin-advisor-detail", args=[advisor.pk])

    def inquiries_url(self, advisor):
        return reverse("admin-advisor-inquiries", args=[advisor.pk])

    def meetings_url(self, advisor):
        return reverse("admin-advisor-meetings", args=[advisor.pk])

    def conversations_url(self, advisor):
        return reverse("admin-advisor-conversations", args=[advisor.pk])

    def thread_url(self, advisor, conversation):
        return reverse(
            "admin-advisor-conversation-messages", args=[advisor.pk, conversation.pk]
        )

    def every_url(self):
        return [
            self.list_url(),
            self.detail_url(self.advisor),
            self.inquiries_url(self.advisor),
            self.meetings_url(self.advisor),
            self.conversations_url(self.advisor),
        ]

    def make_thread(self, *, advisor=None, student=None, asked="Can we talk about NIL?"):
        """One student's advisor thread, with the student's question unread.

        Built through `messaging.services.get_or_create_conversation` rather
        than `Conversation.objects.create`, because that is what orders the
        pair by primary key — a row created the other way round would never
        be found by the real code.
        """
        advisor = advisor or self.advisor
        student = student or self.student
        conversation = get_or_create_conversation(
            student, advisor, Conversation.ConversationType.ADVISOR
        )
        message = Message.objects.create(
            conversation=conversation, sender=student, body=asked, is_read=False
        )
        conversation.last_message_at = message.created_at
        conversation.save(update_fields=["last_message_at"])
        return conversation, message

    def make_inquiry(self, advisor=None, status=AdvisorInquiry.Status.NEW, **extra):
        return AdvisorInquiry.objects.create(
            advisor=advisor or self.advisor,
            asker_name="A Parent",
            asker_email="parent@example.com",
            question="How does NIL work?",
            topic="Money",
            status=status,
            **extra,
        )

    def make_meeting(self, *, advisor=None, when=None, status=AdvisorMeeting.Status.REQUESTED):
        return AdvisorMeeting.objects.create(
            student=self.student,
            advisor=advisor or self.advisor,
            topic="A first payment",
            details="What should I do with it?",
            scheduled_at=when or (timezone.now() + timedelta(days=3)),
            status=status,
        )


class AdminAdvisorRosterTests(AdminAdvisorConsoleTestCase):
    def test_lists_every_flagged_teacher_including_suspended_ones(self):
        """The admin roster is the flag, not the picker.

        `human_advisors()` drops a suspended advisor because a student must
        not be able to book one. An admin has the opposite need: they are the
        person who suspended them, and the account still holds the questions
        people sent it.
        """
        response = self.api(self.admin).get(self.list_url())
        self.assertEqual(response.status_code, 200)

        ids = {row["id"] for row in response.data["data"]}
        self.assertEqual(
            ids, {self.advisor.pk, self.other_advisor.pk, self.suspended_advisor.pk}
        )

        suspended = next(
            row for row in response.data["data"] if row["id"] == self.suspended_advisor.pk
        )
        self.assertEqual(suspended["account_status"], UserModel.AccountStatus.SUSPENDED)

    def test_the_roster_says_how_each_advisor_reached_it(self):
        """The application decision is a second axis beside the account one.

        Only an approval ever sets `is_advisor`, so a rejected applicant is
        not on this list at all — they are a teacher row in Admin → Teachers.
        What this separates is an advisor who came through the queue from one
        an admin appointed, who holds no application and must not be reported
        as though a decision were outstanding.
        """
        from advisor_onboarding.models import AdvisorOnboarding

        AdvisorOnboarding.objects.create(
            user=self.advisor,
            status=AdvisorOnboarding.ApplicationStatus.APPROVED,
        )

        rows = {row["id"]: row for row in self.api(self.admin).get(self.list_url()).data["data"]}

        self.assertEqual(rows[self.advisor.pk]["application_status"], "APPROVED")
        self.assertEqual(rows[self.advisor.pk]["application_status_display"], "Approved")
        self.assertIsNone(rows[self.other_advisor.pk]["application_status"])
        self.assertIsNone(rows[self.other_advisor.pk]["application_status_display"])

    def test_a_teacher_nobody_flagged_is_not_on_the_roster(self):
        response = self.api(self.admin).get(self.list_url())
        ids = {row["id"] for row in response.data["data"]}
        self.assertNotIn(self.plain_teacher.pk, ids)

    def test_counts_do_not_multiply_each_other(self):
        """Several aggregates over several joins, each needing `distinct=True`.

        Two inquiries, two meetings and two availability windows against one
        advisor: without the distinct, each count is multiplied by the rows
        the other joins contributed and every figure on the roster is wrong.
        """
        self.make_inquiry()
        self.make_inquiry(status=AdvisorInquiry.Status.ANSWERED)
        self.make_meeting(when=timezone.now() + timedelta(days=2))
        self.make_meeting(
            when=timezone.now() + timedelta(days=4), status=AdvisorMeeting.Status.CONFIRMED
        )
        for weekday in (AdvisorAvailability.Weekday.MONDAY, AdvisorAvailability.Weekday.WEDNESDAY):
            AdvisorAvailability.objects.create(
                advisor=self.advisor,
                weekday=weekday,
                start_time=time(9, 0),
                end_time=time(11, 0),
            )

        response = self.api(self.admin).get(self.list_url())
        row = next(r for r in response.data["data"] if r["id"] == self.advisor.pk)

        self.assertEqual(row["inquiry_count"], 2)
        self.assertEqual(row["new_inquiry_count"], 1)
        self.assertEqual(row["meeting_count"], 2)
        self.assertEqual(row["pending_meeting_count"], 1)
        self.assertEqual(row["upcoming_meeting_count"], 2)
        self.assertEqual(row["availability_window_count"], 2)

    def test_a_past_meeting_is_not_counted_as_upcoming(self):
        self.make_meeting(
            when=timezone.now() - timedelta(days=2), status=AdvisorMeeting.Status.CONFIRMED
        )
        response = self.api(self.admin).get(self.list_url())
        row = next(r for r in response.data["data"] if r["id"] == self.advisor.pk)

        self.assertEqual(row["meeting_count"], 1)
        self.assertEqual(row["upcoming_meeting_count"], 0)

    def test_an_advisor_with_nothing_waiting_reads_as_zero_rather_than_absent(self):
        response = self.api(self.admin).get(self.list_url())
        row = next(r for r in response.data["data"] if r["id"] == self.other_advisor.pk)

        self.assertEqual(row["inquiry_count"], 0)
        self.assertEqual(row["new_inquiry_count"], 0)
        self.assertEqual(row["meeting_count"], 0)
        self.assertIsNone(row["last_inquiry_at"])


class AdminAdvisorDetailTests(AdminAdvisorConsoleTestCase):
    def test_detail_carries_the_account_and_the_weekly_pattern(self):
        AdvisorAvailability.objects.create(
            advisor=self.advisor,
            weekday=AdvisorAvailability.Weekday.TUESDAY,
            start_time=time(14, 0),
            end_time=time(16, 0),
        )

        response = self.api(self.admin).get(self.detail_url(self.advisor))
        self.assertEqual(response.status_code, 200)

        payload = response.data["data"]
        self.assertEqual(payload["advisor"]["id"], self.advisor.pk)
        self.assertEqual(payload["advisor"]["email"], self.advisor.email)
        self.assertEqual(len(payload["windows"]), 1)
        self.assertEqual(payload["windows"][0]["weekday"], AdvisorAvailability.Weekday.TUESDAY)
        self.assertTrue(payload["slot_minutes"] > 0)

    def test_a_teacher_nobody_flagged_is_a_404_on_every_screen(self):
        for url_for in (self.detail_url, self.inquiries_url, self.meetings_url):
            with self.subTest(url=url_for.__name__):
                response = self.api(self.admin).get(url_for(self.plain_teacher))
                self.assertEqual(response.status_code, 404)

    def test_inquiries_are_scoped_to_the_advisor_named_in_the_path(self):
        mine = self.make_inquiry()
        self.make_inquiry(advisor=self.other_advisor)

        response = self.api(self.admin).get(self.inquiries_url(self.advisor))
        self.assertEqual(response.status_code, 200)
        self.assertEqual([row["id"] for row in response.data["data"]], [mine.pk])
        self.assertEqual(response.data["data"][0]["asker_email"], "parent@example.com")

    def test_meetings_are_scoped_to_the_advisor_and_carry_no_channel(self):
        """A channel is joinable by anybody holding a token for it.

        An admin is not a party to the meeting and has no room endpoint, so
        the channel must not travel in this payload either — the rule
        `AdvisorMeetingSerializer`, `live_sessions` and `class_sessions` all
        keep.
        """
        mine = self.make_meeting()
        self.make_meeting(advisor=self.other_advisor)

        response = self.api(self.admin).get(self.meetings_url(self.advisor))
        self.assertEqual(response.status_code, 200)

        rows = response.data["data"]
        self.assertEqual([row["id"] for row in rows], [mine.pk])
        self.assertNotIn("channel_name", rows[0])
        self.assertNotIn("can_join", rows[0])
        self.assertEqual(rows[0]["student"]["id"], self.student.pk)
        self.assertEqual(rows[0]["student"]["email"], self.student.email)
        self.assertEqual(rows[0]["state"], "REQUESTED")


class AdminAdvisorConversationTests(AdminAdvisorConsoleTestCase):
    """The advisor's Q&A threads with signed-in students, read by an admin.

    This is the one screen on the roster that reaches into a private
    conversation between two accounts, so what is pinned here is mostly what
    it must *not* do: reach another advisor's thread, reach an ordinary DIRECT
    thread, or mark anything read on the way past.
    """

    def test_it_lists_only_this_advisor_s_advisor_threads(self):
        mine, _ = self.make_thread()
        self.make_thread(advisor=self.other_advisor)

        response = self.api(self.admin).get(self.conversations_url(self.advisor))
        self.assertEqual(response.status_code, 200)
        self.assertEqual([row["id"] for row in response.data["data"]], [mine.pk])

    def test_an_ordinary_direct_thread_is_not_an_advisor_thread(self):
        """A student messaging a teacher who happens to be an advisor is
        ordinary messaging, and none of this feature's business."""
        get_or_create_conversation(
            self.student, self.advisor, Conversation.ConversationType.DIRECT
        )
        response = self.api(self.admin).get(self.conversations_url(self.advisor))
        self.assertEqual(response.data["data"], [])

    def test_the_other_party_is_named_as_the_student_not_the_advisor(self):
        """`Conversation.other_participant` is answered against a *participant*,
        and an admin is neither — asked with `request.user` it would hand back
        whichever of the two sits in `participant_one`."""
        self.make_thread()
        response = self.api(self.admin).get(self.conversations_url(self.advisor))
        row = response.data["data"][0]

        self.assertEqual(row["student"]["id"], self.student.pk)
        self.assertEqual(row["student"]["email"], self.student.email)

    def test_the_count_is_what_is_waiting_on_the_advisor(self):
        """Not "unread by me" — for a non-participant that is every message in
        the thread. The advisor's own replies never count."""
        conversation, _ = self.make_thread()
        Message.objects.create(
            conversation=conversation, sender=self.student, body="Still there?", is_read=False
        )
        Message.objects.create(
            conversation=conversation, sender=self.advisor, body="Yes — here now.", is_read=False
        )

        response = self.api(self.admin).get(self.conversations_url(self.advisor))
        row = response.data["data"][0]

        self.assertEqual(row["message_count"], 3)
        self.assertEqual(row["awaiting_advisor_count"], 2)

    def test_the_thread_reads_oldest_first_and_carries_its_conversation(self):
        conversation, first = self.make_thread(asked="First question.")
        second = Message.objects.create(
            conversation=conversation, sender=self.advisor, body="Second, my reply."
        )

        response = self.api(self.admin).get(self.thread_url(self.advisor, conversation))
        self.assertEqual(response.status_code, 200)

        payload = response.data["data"]
        self.assertEqual(payload["conversation"]["id"], conversation.pk)
        self.assertEqual([m["id"] for m in payload["messages"]], [first.pk, second.pk])
        self.assertEqual(payload["messages"][0]["sender_id"], self.student.pk)

    def test_reading_a_thread_does_not_mark_it_read(self):
        """An admin looking must not clear the advisor's unread badge."""
        conversation, message = self.make_thread()

        self.api(self.admin).get(self.thread_url(self.advisor, conversation))

        message.refresh_from_db()
        self.assertFalse(message.is_read)
        self.assertIsNone(message.read_at)

    def test_another_advisor_s_thread_is_a_404(self):
        theirs, _ = self.make_thread(advisor=self.other_advisor)
        response = self.api(self.admin).get(self.thread_url(self.advisor, theirs))
        self.assertEqual(response.status_code, 404)

    def test_the_detail_payload_summarises_the_threads(self):
        conversation, _ = self.make_thread()
        Message.objects.create(
            conversation=conversation, sender=self.student, body="And one more.", is_read=False
        )

        response = self.api(self.admin).get(self.detail_url(self.advisor))
        summary = response.data["data"]["messaging"]

        self.assertEqual(summary["conversation_count"], 1)
        self.assertEqual(summary["awaiting_advisor_count"], 2)

    def test_nobody_but_an_admin_may_read_a_thread(self):
        conversation, _ = self.make_thread()
        url = self.thread_url(self.advisor, conversation)

        # The advisor is a party to this conversation and still may not read
        # it *here*: this route is the admin's, and their own thread is in
        # `messaging`. The student is not an admin either.
        for caller in (self.student, self.advisor, self.plain_teacher):
            with self.subTest(caller=caller.username):
                self.assertEqual(self.api(caller).get(url).status_code, 403)
        self.assertEqual(APIClient().get(url).status_code, 401)


class AdminAdvisorConsoleAccessTests(AdminAdvisorConsoleTestCase):
    def test_nobody_but_an_admin_may_read_these(self):
        """These are the only advisor routes that name somebody else.

        Every other endpoint in this app either scopes to `request.user` or
        is a student's own booking, which is why `IsAdmin` rather than
        `IsActiveAdvisor` is the gate: an advisor reading a colleague's inbox
        is exactly what this must not allow.
        """
        for caller in (self.student, self.advisor, self.plain_teacher):
            for url in self.every_url():
                with self.subTest(caller=caller.username, url=url):
                    response = self.api(caller).get(url)
                    self.assertEqual(response.status_code, 403)

    def test_an_anonymous_caller_is_refused(self):
        for url in self.every_url():
            with self.subTest(url=url):
                self.assertEqual(APIClient().get(url).status_code, 401)

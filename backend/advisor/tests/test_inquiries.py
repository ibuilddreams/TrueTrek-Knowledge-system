"""Questions sent from the public homepage to a named advisor.

This is the path that replaced the homepage's AI answer: the council are real
people, so the card stores the question and the advisor replies themselves.
What these tests pin is that it reaches the right person, that nobody else can
read it, and that a slug for somebody who is not a bookable advisor is handled
as "no such advisor" rather than stored against whoever happens to match.
"""

from datetime import timedelta

from django.contrib.auth import get_user_model
from django.core.cache import cache
from django.db.utils import IntegrityError
from django.test import TestCase
from django.utils import timezone
from django.urls import reverse
from rest_framework.test import APIClient

from advisor.council import ADVISOR_DEFS, advisor_email
from advisor.models import AdvisorInquiry, AdvisorMeeting
from common.dates import format_datetime
from notifications.models import Notification

User = get_user_model()

SLUG = ADVISOR_DEFS[0]["slug"]


def make_advisor(slug=SLUG, **overrides):
    email = advisor_email(slug)
    fields = {
        "username": email,
        "email": email,
        "first_name": "Test",
        "last_name": "Advisor",
        "role": User.Roles.TEACHER,
        "is_advisor": True,
        "account_status": User.AccountStatus.ACTIVE,
    }
    fields.update(overrides)
    return User.objects.create(**fields)


class AdvisorInquiryCreateTests(TestCase):
    def setUp(self):
        # The `advisor-inquiry` throttle is 5/hour and keyed by IP, and DRF
        # keeps its counters in the cache — which, unlike the database, is not
        # rolled back between tests. Without this the sixth test in the class
        # gets a 429 from the fifth one's requests.
        cache.clear()
        self.client = APIClient()
        self.url = reverse("advisor-inquiry-create")
        self.advisor = make_advisor()

    def payload(self, **overrides):
        data = {
            "advisorSlug": SLUG,
            "name": "A Parent",
            "email": "parent@example.com",
            "question": "What should we check before signing an NIL agreement?",
            "topic": "Legal",
            "advisorName": "Antoine Wade",
        }
        data.update(overrides)
        return data

    def test_an_anonymous_visitor_can_send_a_question(self):
        """Asking is the first thing a visitor does; a signup in front of it
        would lose most of them."""
        response = self.client.post(self.url, self.payload(), format="json")

        self.assertEqual(response.status_code, 201)
        inquiry = AdvisorInquiry.objects.get()
        self.assertEqual(inquiry.advisor, self.advisor)
        self.assertEqual(inquiry.asker_email, "parent@example.com")
        self.assertEqual(inquiry.status, AdvisorInquiry.Status.NEW)

    def test_the_advisor_is_notified(self):
        """A question nobody is told about is a question nobody answers.

        The fan-out is on `transaction.on_commit`, so an advisor is never told
        about a question a rolled-back transaction did not keep — which is why
        this has to run the callbacks by hand: a `TestCase` wraps each test in
        a transaction that never commits.
        """
        with self.captureOnCommitCallbacks(execute=True):
            self.client.post(self.url, self.payload(), format="json")

        notification = Notification.objects.get(recipient=self.advisor)
        self.assertEqual(notification.related_object_type, "advisor_inquiry")
        self.assertEqual(
            notification.related_object_id, AdvisorInquiry.objects.get().pk
        )

    def test_the_card_the_visitor_was_looking_at_is_snapshotted(self):
        """The roster's categories are still being confirmed with the client,
        so what the advisor needs is what the asker saw, not what the roster
        says months later."""
        self.client.post(self.url, self.payload(), format="json")

        inquiry = AdvisorInquiry.objects.get()
        self.assertEqual(inquiry.topic, "Legal")
        self.assertEqual(inquiry.advisor_name, "Antoine Wade")

    def test_a_slug_that_is_not_on_the_roster_is_a_404(self):
        response = self.client.post(
            self.url, self.payload(advisorSlug="nobody-at-all"), format="json"
        )

        self.assertEqual(response.status_code, 404)
        self.assertFalse(AdvisorInquiry.objects.exists())

    def test_an_unflagged_advisor_is_indistinguishable_from_one_who_never_existed(self):
        """`advisor_for_slug` resolves through `human_advisors()`, so somebody
        an admin took off the roster cannot still be written to — and the
        public form does not report which of the two happened."""
        self.advisor.is_advisor = False
        self.advisor.save(update_fields=["is_advisor"])

        response = self.client.post(self.url, self.payload(), format="json")

        self.assertEqual(response.status_code, 404)
        self.assertFalse(AdvisorInquiry.objects.exists())

    def test_a_suspended_advisor_takes_no_questions(self):
        self.advisor.account_status = User.AccountStatus.SUSPENDED
        self.advisor.save(update_fields=["account_status"])

        response = self.client.post(self.url, self.payload(), format="json")

        self.assertEqual(response.status_code, 404)

    def test_an_empty_question_is_refused(self):
        response = self.client.post(
            self.url, self.payload(question="   "), format="json"
        )

        self.assertEqual(response.status_code, 400)
        self.assertFalse(AdvisorInquiry.objects.exists())

    def test_a_bad_address_is_refused(self):
        """Answering is emailing them, so an address that cannot be written to
        makes the question unanswerable."""
        response = self.client.post(
            self.url, self.payload(email="not-an-address"), format="json"
        )

        self.assertEqual(response.status_code, 400)

    def test_the_endpoint_works_for_a_browser_holding_a_django_session(self):
        """The reason `authentication_classes` is cleared here: a developer
        signed into /admin/ carries a sessionid, `apiClient` sends cookies
        cross-origin, and DRF would otherwise authenticate this anonymous POST
        as that admin and enforce CSRF on it. `enforce_csrf_checks` is required
        — the default test client would pass either way."""
        admin = User.objects.create_user(
            username="admin@example.com",
            email="admin@example.com",
            password="irrelevant",
            role=User.Roles.ADMIN,
        )
        csrf_client = APIClient(enforce_csrf_checks=True)
        csrf_client.force_login(admin)

        response = csrf_client.post(self.url, self.payload(), format="json")

        self.assertEqual(response.status_code, 201)


class AdvisorInquiryInboxTests(TestCase):
    def setUp(self):
        self.client = APIClient()
        self.advisor = make_advisor()
        self.other = make_advisor(
            slug=ADVISOR_DEFS[1]["slug"], first_name="Other", last_name="Advisor"
        )
        self.inquiry = AdvisorInquiry.objects.create(
            advisor=self.advisor,
            asker_name="A Parent",
            asker_email="parent@example.com",
            question="A question.",
            topic="Legal",
        )
        self.list_url = reverse("advisor-inquiry-list")
        self.status_url = reverse(
            "advisor-inquiry-status", kwargs={"pk": self.inquiry.pk}
        )

    def test_an_advisor_reads_their_own_inbox(self):
        self.client.force_authenticate(self.advisor)

        response = self.client.get(self.list_url)

        self.assertEqual(response.status_code, 200)
        self.assertEqual(len(response.data["data"]), 1)
        self.assertEqual(response.data["data"][0]["asker_email"], "parent@example.com")

    def test_another_advisors_inbox_is_invisible(self):
        """These hold strangers' names and email addresses. Scoped to
        `request.user`, so there is no id another advisor could name."""
        self.client.force_authenticate(self.other)

        response = self.client.get(self.list_url)

        self.assertEqual(response.data["data"], [])

    def test_another_advisors_question_is_a_404_not_a_403(self):
        self.client.force_authenticate(self.other)

        response = self.client.patch(self.status_url, {"status": "READ"}, format="json")

        self.assertEqual(response.status_code, 404)

    def test_a_student_cannot_reach_the_inbox(self):
        student = User.objects.create_user(
            username="s@example.com", email="s@example.com", password="x"
        )
        self.client.force_authenticate(student)

        self.assertEqual(self.client.get(self.list_url).status_code, 403)

    def test_marking_read_then_answered_stamps_each_once(self):
        """The stamps record when each state was first reached, so going back
        does not erase when it was answered."""
        self.client.force_authenticate(self.advisor)

        self.client.patch(self.status_url, {"status": "READ"}, format="json")
        self.inquiry.refresh_from_db()
        first_read = self.inquiry.read_at
        self.assertIsNotNone(first_read)
        self.assertIsNone(self.inquiry.answered_at)

        self.client.patch(self.status_url, {"status": "ANSWERED"}, format="json")
        self.inquiry.refresh_from_db()
        answered = self.inquiry.answered_at
        self.assertEqual(self.inquiry.read_at, first_read)
        self.assertIsNotNone(answered)

        self.client.patch(self.status_url, {"status": "READ"}, format="json")
        self.inquiry.refresh_from_db()
        self.assertEqual(self.inquiry.answered_at, answered)

    def test_the_question_itself_cannot_be_rewritten(self):
        """Status is the only writable thing: the question and the asker are a
        record of something somebody really sent."""
        self.client.force_authenticate(self.advisor)

        self.client.patch(
            self.status_url,
            {"status": "READ", "question": "something else", "asker_email": "x@y.z"},
            format="json",
        )

        self.inquiry.refresh_from_db()
        self.assertEqual(self.inquiry.question, "A question.")
        self.assertEqual(self.inquiry.asker_email, "parent@example.com")


class AdvisorMeetingRequestTests(TestCase):
    """Asking an advisor for a meeting from the public homepage.

    A meeting request is a question with a proposed time on it, which is why
    it shares this table, this endpoint and this inbox. What it is *not* is an
    `AdvisorMeeting`: nothing is booked, no slot is held and no room exists,
    because the person asking has no account to put on one. These pin that
    distinction and the two rules a time brings with it.
    """

    def setUp(self):
        cache.clear()
        self.client = APIClient()
        self.url = reverse("advisor-inquiry-create")
        self.advisor = make_advisor()

    def payload(self, **overrides):
        data = {
            "advisorSlug": SLUG,
            "name": "A Parent",
            "email": "parent@example.com",
            "question": "We'd like to talk through an NIL offer.",
            "topic": "Legal",
            "advisorName": "Antoine Wade",
            "kind": "MEETING",
            "preferredAt": (timezone.now() + timedelta(days=7)).isoformat(),
        }
        data.update(overrides)
        return data

    def test_a_visitor_can_ask_for_a_meeting(self):
        response = self.client.post(self.url, self.payload(), format="json")

        self.assertEqual(response.status_code, 201)
        inquiry = AdvisorInquiry.objects.get()
        self.assertEqual(inquiry.kind, AdvisorInquiry.Kind.MEETING)
        self.assertIsNotNone(inquiry.preferred_at)

    def test_no_meeting_is_booked_by_asking(self):
        """The whole point of the distinction: an `AdvisorMeeting` holds a slot
        in a real calendar between two accounts, and a homepage visitor has
        neither an account nor a slot."""
        self.client.post(self.url, self.payload(), format="json")

        self.assertEqual(AdvisorMeeting.objects.count(), 0)

    def test_a_meeting_request_needs_a_time(self):
        response = self.client.post(
            self.url, self.payload(preferredAt=None), format="json"
        )

        self.assertEqual(response.status_code, 400)
        self.assertIn("preferredAt", response.data["data"])
        self.assertFalse(AdvisorInquiry.objects.exists())

    def test_a_time_in_the_past_is_refused(self):
        """Only checkable here — "in the future" depends on when the request
        arrives, which the model's constraint cannot know."""
        response = self.client.post(
            self.url,
            self.payload(preferredAt=(timezone.now() - timedelta(days=1)).isoformat()),
            format="json",
        )

        self.assertEqual(response.status_code, 400)
        self.assertFalse(AdvisorInquiry.objects.exists())

    def test_a_time_sent_with_a_plain_question_is_dropped(self):
        """The caller asked for a question and gets one. Storing the time
        would violate the model's check constraint, and nothing reads it."""
        response = self.client.post(
            self.url, self.payload(kind="QUESTION"), format="json"
        )

        self.assertEqual(response.status_code, 201)
        self.assertIsNone(AdvisorInquiry.objects.get().preferred_at)

    def test_the_default_is_a_plain_question(self):
        """The field is optional, so a caller that knows nothing about meetings
        — which is every caller written before this existed — still works."""
        payload = self.payload()
        del payload["kind"]
        del payload["preferredAt"]

        response = self.client.post(self.url, payload, format="json")

        self.assertEqual(response.status_code, 201)
        self.assertEqual(AdvisorInquiry.objects.get().kind, AdvisorInquiry.Kind.QUESTION)

    def test_the_advisor_is_told_it_is_a_meeting_and_when(self):
        """A question needs reading; a meeting needs a decision about a
        particular hour. The hour is written on the programme's clock, never
        in UTC — every other time this advisor is shown is."""
        with self.captureOnCommitCallbacks(execute=True):
            self.client.post(self.url, self.payload(), format="json")

        notification = Notification.objects.get(recipient=self.advisor)
        inquiry = AdvisorInquiry.objects.get()
        self.assertEqual(notification.title, "New meeting request from the website")
        self.assertIn(format_datetime(inquiry.preferred_at), notification.message)

    def test_the_database_refuses_a_meeting_with_no_time(self):
        """The serializer is one caller; this is the shape the inbox renders
        from, so the constraint holds it too."""
        with self.assertRaises(IntegrityError):
            AdvisorInquiry.objects.create(
                advisor=self.advisor,
                asker_name="A Parent",
                asker_email="parent@example.com",
                question="q",
                kind=AdvisorInquiry.Kind.MEETING,
            )

    def test_the_database_refuses_a_time_on_a_plain_question(self):
        with self.assertRaises(IntegrityError):
            AdvisorInquiry.objects.create(
                advisor=self.advisor,
                asker_name="A Parent",
                asker_email="parent@example.com",
                question="q",
                kind=AdvisorInquiry.Kind.QUESTION,
                preferred_at=timezone.now() + timedelta(days=1),
            )

    def test_the_inbox_carries_the_kind_and_the_time(self):
        """`WebsiteInquiries` branches on both to label the card and print the
        hour, so neither may be dropped from the payload."""
        self.client.post(self.url, self.payload(), format="json")
        self.client.force_authenticate(self.advisor)

        row = self.client.get(reverse("advisor-inquiry-list")).data["data"][0]

        self.assertEqual(row["kind"], "MEETING")
        self.assertIsNotNone(row["preferred_at"])

"""The For schools briefing form, end to end.

The things worth pinning here are the ones that made the form a `mailto:`
link in the first place: it has to be reachable by somebody with no account,
it must not be the thing a signed-in developer's session cookie breaks, and
an enquiry that is recorded but announced to nobody is the same as one that
was never sent.
"""

from django.contrib.auth import get_user_model
from django.core import mail
from django.test import TestCase
from rest_framework.test import APIClient

from notifications.models import Notification
from partnerships.models import LicensingBriefingRequest

UserModel = get_user_model()

PAYLOAD = {
    "name": "Dana Rivers",
    "role": "Athletic director",
    "school": "Westview High School",
    "email": "dana@westview.example.com",
    "student_count": 500,
    "notes": "We run eleven varsity programs.",
    "estimate_summary": "Platinum at $19.80 per student / year for 500 students.",
}


def make_admin(email="admin@example.com", **extra):
    return UserModel.objects.create_user(
        username=email.split("@")[0],
        email=email,
        password="StrongPass123!",
        role=UserModel.Roles.ADMIN,
        **extra,
    )


class BriefingRequestTests(TestCase):
    def setUp(self):
        self.client = APIClient()

    def test_a_visitor_with_no_account_may_send_one(self):
        """The whole point: these people have no account here and never will,
        so a sign-in in front of a sales enquiry would lose every one of
        them."""
        response = self.client.post(
            "/api/partnerships/briefings/", PAYLOAD, format="json"
        )

        self.assertEqual(response.status_code, 201)
        enquiry = LicensingBriefingRequest.objects.get()
        self.assertEqual(enquiry.school, "Westview High School")
        self.assertEqual(enquiry.student_count, 500)
        self.assertEqual(enquiry.status, LicensingBriefingRequest.RequestStatus.NEW)

    def test_nothing_about_the_row_comes_back(self):
        """There is no page for an anonymous sender to open, and an id would
        be a handle on somebody else's enquiry."""
        response = self.client.post(
            "/api/partnerships/briefings/", PAYLOAD, format="json"
        )

        self.assertIsNone(response.data.get("data"))

    def test_every_active_admin_is_told(self):
        """A lead nobody hears about is the same as a lead that was never
        sent — which is the failure the `mailto:` form was avoiding."""
        make_admin()
        make_admin(email="second@example.com")
        make_admin(
            email="suspended@example.com",
            account_status=UserModel.AccountStatus.SUSPENDED,
        )

        # The mail goes out `on_commit`, so that nothing is announced which a
        # later failure rolls back — which means a plain TestCase, wrapped in
        # a transaction that never commits, would never see it.
        with self.captureOnCommitCallbacks(execute=True):
            self.client.post("/api/partnerships/briefings/", PAYLOAD, format="json")

        self.assertEqual(
            Notification.objects.filter(verb="LICENSING_BRIEFING_REQUESTED").count(), 2
        )
        self.assertEqual(len(mail.outbox), 1)
        self.assertEqual(sorted(mail.outbox[0].recipients()),
                         ["admin@example.com", "second@example.com"])
        self.assertIn("Westview High School", mail.outbox[0].body)
        self.assertIn(PAYLOAD["estimate_summary"], mail.outbox[0].body)

    def test_an_enquiry_lands_even_with_no_admins_to_tell(self):
        """A fresh environment has none, and losing the lead over it would be
        the worse of the two failures."""
        with self.captureOnCommitCallbacks(execute=True):
            response = self.client.post(
                "/api/partnerships/briefings/", PAYLOAD, format="json"
            )

        self.assertEqual(response.status_code, 201)
        self.assertEqual(LicensingBriefingRequest.objects.count(), 1)
        self.assertEqual(len(mail.outbox), 0)

    def test_not_sure_yet_is_an_answer(self):
        """A dropdown band is asked for, and somebody at the start of a
        procurement conversation genuinely does not know."""
        payload = {key: value for key, value in PAYLOAD.items() if key != "student_count"}

        response = self.client.post("/api/partnerships/briefings/", payload, format="json")

        self.assertEqual(response.status_code, 201)
        self.assertIsNone(LicensingBriefingRequest.objects.get().student_count)

    def test_a_name_school_and_email_are_all_required(self):
        for field in ("name", "school", "email"):
            payload = dict(PAYLOAD, **{field: ""})
            with self.subTest(field=field):
                self.assertEqual(
                    self.client.post(
                        "/api/partnerships/briefings/", payload, format="json"
                    ).status_code,
                    400,
                )

    def test_the_status_cannot_be_set_from_the_form(self):
        self.client.post(
            "/api/partnerships/briefings/",
            dict(PAYLOAD, status="CLOSED"),
            format="json",
        )

        self.assertEqual(
            LicensingBriefingRequest.objects.get().status,
            LicensingBriefingRequest.RequestStatus.NEW,
        )

    def test_a_signed_in_session_does_not_break_the_anonymous_post(self):
        """`authentication_classes` is cleared for the reason `users`' four
        public endpoints clear theirs: a developer signed into /admin/ carries
        a sessionid, apiClient sends cookies cross-origin, and DRF would
        otherwise authenticate this anonymous POST as that admin and enforce
        CSRF on it — which fails from the SPA's origin.

        `enforce_csrf_checks` is required: the default test client sets
        `_dont_enforce_csrf_checks` and this would pass either way.
        """
        admin = make_admin()
        client = APIClient(enforce_csrf_checks=True)
        client.force_login(admin)

        response = client.post("/api/partnerships/briefings/", PAYLOAD, format="json")

        self.assertEqual(response.status_code, 201)


class AdminListTests(TestCase):
    def setUp(self):
        self.client = APIClient()
        LicensingBriefingRequest.objects.create(**PAYLOAD)

    def test_the_list_is_admin_only(self):
        self.assertEqual(
            self.client.get("/api/partnerships/admin/briefings/").status_code, 401
        )

    def test_an_admin_reads_the_enquiries(self):
        self.client.force_authenticate(user=make_admin())

        response = self.client.get("/api/partnerships/admin/briefings/")

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data["data"]["results"][0]["school"], PAYLOAD["school"])

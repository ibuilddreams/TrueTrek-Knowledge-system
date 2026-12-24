"""The "Join our team" enquiry form, end to end.

The things worth pinning here are the ones that would quietly lose an
applicant: the form has to be reachable by somebody with no account, it must
not be the thing a signed-in developer's session cookie breaks, an enquiry
recorded but announced to nobody is the same as one that was never sent, and
a correct profile link must not be refused over a missing `https://`.
"""

from django.contrib.auth import get_user_model
from django.core import mail
from django.test import TestCase
from rest_framework.test import APIClient

from join_team.models import TeamEnquiry
from join_team.social import MAX_SOCIAL_LINKS
from notifications.models import Notification

UserModel = get_user_model()

ENQUIRIES_URL = "/api/join-team/enquiries/"
OPTIONS_URL = "/api/join-team/options/"
ADMIN_URL = "/api/join-team/admin/enquiries/"

PAYLOAD = {
    "track": "TEACHER",
    "name": "Dana Rivers",
    "email": "dana@example.com",
    "focus": "Public speaking and debate",
    "location": "Atlanta, GA",
    "years_of_experience": 9,
    "linkedin_url": "https://www.linkedin.com/in/danarivers",
    "social_links": [
        {"platform": "YOUTUBE", "url": "https://youtube.com/@danarivers"},
        {"platform": "INSTAGRAM", "url": "https://instagram.com/danarivers"},
    ],
    "feedback": "I've taught debate for nine years and would love to build a course.",
}


def make_admin(email="admin@example.com", **extra):
    return UserModel.objects.create_user(
        username=email.split("@")[0],
        email=email,
        password="StrongPass123!",
        role=UserModel.Roles.ADMIN,
        **extra,
    )


class EnquiryTests(TestCase):
    def setUp(self):
        self.client = APIClient()

    def test_a_visitor_with_no_account_may_send_one(self):
        """The whole point: a signup in front of "I might like to teach for
        you" loses the people who were only asking."""
        response = self.client.post(ENQUIRIES_URL, PAYLOAD, format="json")

        self.assertEqual(response.status_code, 201)
        enquiry = TeamEnquiry.objects.get()
        self.assertEqual(enquiry.name, "Dana Rivers")
        self.assertEqual(enquiry.track, TeamEnquiry.Track.TEACHER)
        self.assertEqual(enquiry.status, TeamEnquiry.EnquiryStatus.NEW)

    def test_an_advisor_may_use_the_same_form(self):
        """One page and one form for both, because a visitor does not
        necessarily know yet which of the two they are."""
        response = self.client.post(
            ENQUIRIES_URL, dict(PAYLOAD, track="ADVISOR"), format="json"
        )

        self.assertEqual(response.status_code, 201)
        self.assertEqual(TeamEnquiry.objects.get().track, TeamEnquiry.Track.ADVISOR)

    def test_an_unknown_track_is_refused(self):
        self.assertEqual(
            self.client.post(
                ENQUIRIES_URL, dict(PAYLOAD, track="ADMIN"), format="json"
            ).status_code,
            400,
        )

    def test_nothing_about_the_row_comes_back(self):
        """There is no page for an anonymous sender to open, and an id would
        be a handle on somebody else's enquiry."""
        response = self.client.post(ENQUIRIES_URL, PAYLOAD, format="json")

        self.assertIsNone(response.data.get("data"))

    def test_a_name_and_an_email_are_required(self):
        for field in ("name", "email"):
            with self.subTest(field=field):
                self.assertEqual(
                    self.client.post(
                        ENQUIRIES_URL, dict(PAYLOAD, **{field: ""}), format="json"
                    ).status_code,
                    400,
                )

    def test_an_enquiry_with_no_links_and_no_feedback_still_lands(self):
        """Both are optional: somebody who means to write back later is still
        a lead, and refusing them over a blank textarea loses it."""
        response = self.client.post(
            ENQUIRIES_URL,
            {"track": "ADVISOR", "name": "Sam Okafor", "email": "sam@example.com"},
            format="json",
        )

        self.assertEqual(response.status_code, 201)
        enquiry = TeamEnquiry.objects.get()
        self.assertEqual(enquiry.social_links, [])
        self.assertFalse(enquiry.has_links)

    def test_the_status_cannot_be_set_from_the_form(self):
        self.client.post(ENQUIRIES_URL, dict(PAYLOAD, status="CLOSED"), format="json")

        self.assertEqual(
            TeamEnquiry.objects.get().status, TeamEnquiry.EnquiryStatus.NEW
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
        client = APIClient(enforce_csrf_checks=True)
        client.force_login(make_admin())

        response = client.post(ENQUIRIES_URL, PAYLOAD, format="json")

        self.assertEqual(response.status_code, 201)


class LinkTests(TestCase):
    """What the form does with the links, which are the reason it exists."""

    def setUp(self):
        self.client = APIClient()

    def test_a_pasted_link_with_no_scheme_is_accepted(self):
        """People paste `linkedin.com/in/dana` far more often than they paste
        the `https://` version, and refusing a correct profile over it loses
        the enquiry rather than improving it."""
        response = self.client.post(
            ENQUIRIES_URL,
            dict(
                PAYLOAD,
                linkedin_url="linkedin.com/in/dana",
                social_links=[{"platform": "WEBSITE", "url": "dana.example.com"}],
            ),
            format="json",
        )

        self.assertEqual(response.status_code, 201)
        enquiry = TeamEnquiry.objects.get()
        self.assertEqual(enquiry.linkedin_url, "https://linkedin.com/in/dana")
        self.assertEqual(enquiry.social_links[0]["url"], "https://dana.example.com")

    def test_a_country_subdomain_is_a_linkedin_address(self):
        response = self.client.post(
            ENQUIRIES_URL,
            dict(PAYLOAD, linkedin_url="https://uk.linkedin.com/in/dana"),
            format="json",
        )

        self.assertEqual(response.status_code, 201)

    def test_something_that_is_not_linkedin_is_refused_in_that_field(self):
        """The field is named LinkedIn and the admin's email prints it on a
        line that says so, so an Instagram address pasted here would be
        announced as something it is not."""
        response = self.client.post(
            ENQUIRIES_URL,
            dict(PAYLOAD, linkedin_url="https://instagram.com/dana"),
            format="json",
        )

        self.assertEqual(response.status_code, 400)
        self.assertIn("linkedin_url", str(response.data))

    def test_a_lookalike_host_is_not_linkedin(self):
        """`https://linkedin.com.evil.example` contains the string and is not
        LinkedIn, which is why the check splits the URL rather than searching
        it."""
        response = self.client.post(
            ENQUIRIES_URL,
            dict(PAYLOAD, linkedin_url="https://linkedin.com.evil.example/in/dana"),
            format="json",
        )

        self.assertEqual(response.status_code, 400)

    def test_linkedin_is_not_one_of_the_other_platforms(self):
        """It has a column of its own, and an enquiry carrying two different
        LinkedIn addresses would have nothing to say which is real."""
        response = self.client.post(
            ENQUIRIES_URL,
            dict(PAYLOAD, social_links=[{"platform": "LINKEDIN", "url": "https://linkedin.com/in/x"}]),
            format="json",
        )

        self.assertEqual(response.status_code, 400)

    def test_the_same_profile_twice_is_stored_once(self):
        response = self.client.post(
            ENQUIRIES_URL,
            dict(
                PAYLOAD,
                social_links=[
                    {"platform": "WEBSITE", "url": "https://dana.example.com"},
                    {"platform": "OTHER", "url": "https://dana.example.com/"},
                ],
            ),
            format="json",
        )

        self.assertEqual(response.status_code, 201)
        self.assertEqual(len(TeamEnquiry.objects.get().social_links), 1)

    def test_too_many_profiles_are_refused(self):
        links = [
            {"platform": "OTHER", "url": f"https://example.com/{index}"}
            for index in range(MAX_SOCIAL_LINKS + 1)
        ]

        response = self.client.post(
            ENQUIRIES_URL, dict(PAYLOAD, social_links=links), format="json"
        )

        self.assertEqual(response.status_code, 400)

    def test_links_are_stored_as_plain_dicts(self):
        """What goes into a `JSONField` should be the shape it is read back
        as — DRF hands a nested serializer back as `OrderedDict`s."""
        self.client.post(ENQUIRIES_URL, PAYLOAD, format="json")

        stored = TeamEnquiry.objects.get().social_links
        self.assertEqual(
            stored,
            [
                {"platform": "YOUTUBE", "url": "https://youtube.com/@danarivers"},
                {"platform": "INSTAGRAM", "url": "https://instagram.com/danarivers"},
            ],
        )


class NotificationTests(TestCase):
    def setUp(self):
        self.client = APIClient()

    def test_every_active_admin_is_told(self):
        """A lead nobody hears about is the same as a lead that was never
        sent — and here it is worse, because the sender is a person waiting
        to hear whether there is a job."""
        make_admin()
        make_admin(email="second@example.com")
        make_admin(
            email="suspended@example.com",
            account_status=UserModel.AccountStatus.SUSPENDED,
        )

        # The mail goes out `on_commit`, so a plain TestCase — wrapped in a
        # transaction that never commits — would never see it.
        with self.captureOnCommitCallbacks(execute=True):
            self.client.post(ENQUIRIES_URL, PAYLOAD, format="json")

        self.assertEqual(
            Notification.objects.filter(verb="TEAM_ENQUIRY_RECEIVED").count(), 2
        )
        self.assertEqual(len(mail.outbox), 1)
        self.assertEqual(
            sorted(mail.outbox[0].recipients()),
            ["admin@example.com", "second@example.com"],
        )

    def test_the_email_carries_the_whole_enquiry(self):
        """There is no admin screen to link to: the reply is somebody writing
        back, and everything needed to write it has to be in the mail."""
        make_admin()

        with self.captureOnCommitCallbacks(execute=True):
            self.client.post(ENQUIRIES_URL, PAYLOAD, format="json")

        body = mail.outbox[0].body
        self.assertIn("Dana Rivers", body)
        self.assertIn("dana@example.com", body)
        self.assertIn("Public speaking and debate", body)
        self.assertIn("https://www.linkedin.com/in/danarivers", body)
        # The platform's label, not the stored value.
        self.assertIn("YouTube: https://youtube.com/@danarivers", body)
        self.assertIn(PAYLOAD["feedback"], body)

    def test_an_enquiry_lands_even_with_no_admins_to_tell(self):
        """A fresh environment has none, and losing the lead over it would be
        the worse of the two failures."""
        with self.captureOnCommitCallbacks(execute=True):
            response = self.client.post(ENQUIRIES_URL, PAYLOAD, format="json")

        self.assertEqual(response.status_code, 201)
        self.assertEqual(TeamEnquiry.objects.count(), 1)
        self.assertEqual(len(mail.outbox), 0)


class OptionsTests(TestCase):
    def setUp(self):
        self.client = APIClient()

    def test_the_options_are_public(self):
        """The form renders them before anybody has an account."""
        response = self.client.get(OPTIONS_URL)

        self.assertEqual(response.status_code, 200)
        tracks = [item["value"] for item in response.data["data"]["tracks"]]
        self.assertEqual(tracks, ["TEACHER", "ADVISOR"])

    def test_every_offered_platform_is_one_the_form_accepts(self):
        """The picker, the validation and the label the admin's email prints
        are three things that must not drift."""
        platforms = [
            item["value"]
            for item in self.client.get(OPTIONS_URL).data["data"]["social_platforms"]
        ]

        self.assertNotIn("LINKEDIN", platforms)
        for platform in platforms:
            with self.subTest(platform=platform):
                self.assertEqual(
                    self.client.post(
                        ENQUIRIES_URL,
                        {
                            "track": "TEACHER",
                            "name": "Sam Okafor",
                            "email": "sam@example.com",
                            "social_links": [
                                {"platform": platform, "url": "https://example.com"}
                            ],
                        },
                        format="json",
                    ).status_code,
                    201,
                )


class AdminListTests(TestCase):
    def setUp(self):
        self.client = APIClient()
        TeamEnquiry.objects.create(
            **{key: value for key, value in PAYLOAD.items()}
        )

    def test_the_list_is_admin_only(self):
        self.assertEqual(self.client.get(ADMIN_URL).status_code, 401)

    def test_an_admin_reads_the_enquiries(self):
        self.client.force_authenticate(user=make_admin())

        response = self.client.get(ADMIN_URL)

        self.assertEqual(response.status_code, 200)
        row = response.data["data"]["results"][0]
        self.assertEqual(row["name"], PAYLOAD["name"])
        self.assertEqual(row["track_display"], "Teacher")

    def test_the_list_filters_by_track(self):
        TeamEnquiry.objects.create(
            track=TeamEnquiry.Track.ADVISOR, name="Sam", email="sam@example.com"
        )
        self.client.force_authenticate(user=make_admin())

        response = self.client.get(f"{ADMIN_URL}?track=advisor")

        self.assertEqual(
            [row["name"] for row in response.data["data"]["results"]], ["Sam"]
        )

from django.contrib.auth import get_user_model
from django.test import override_settings
from rest_framework import status
from rest_framework.test import APIClient, APITestCase

from notifications.models import Notification

UserModel = get_user_model()

#: What the browser sends from `npm run dev`. The API is on another origin, so
#: every request from the SPA carries one of these.
SPA_ORIGIN = "http://localhost:3000"


class SignupViewTests(APITestCase):
    # No `name=` kwarg exists for this route (matching the other api/auth/* routes
    # in lms_be/urls.py, none of which are named either) — hit the path directly.
    url = "/api/auth/signup/"

    def _payload(self, **overrides):
        payload = {
            "username": "newstudent",
            "first_name": "New",
            "last_name": "Student",
            "email": "newstudent@example.com",
            "password": "StrongPass123!",
            "role": UserModel.Roles.STUDENT,
        }
        payload.update(overrides)
        return payload

    def test_signup_creates_the_student_and_signs_them_in(self):
        """**Creating the account opens the application, not an inbox.**

        Signing up answers with a session, so the applicant goes straight
        from the form into their first step. The confirmation link is still
        on its way, and the answer says so — `email` and
        `email_verification_sent` are what the screen's "check your email"
        toast is built from — but it stands between nobody and their
        application. What it still gates is the submit at the end of it.
        """
        response = self.client.post(self.url, self._payload(), format="json")

        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        data = response.data["data"]
        self.assertIn("access_token", data)
        self.assertIn("refresh_token", data)
        self.assertEqual(data["user"]["role"], UserModel.Roles.STUDENT)
        self.assertEqual(data["email"], "newstudent@example.com")
        self.assertTrue(data["email_verification_required"])

        user = UserModel.objects.get(email="newstudent@example.com")
        self.assertEqual(user.role, UserModel.Roles.STUDENT)
        self.assertFalse(user.is_verified)
        self.assertTrue(user.check_password("StrongPass123!"))

    @override_settings(EMAIL_VERIFICATION_REQUIRED=False)
    def test_signup_reports_the_requirement_as_off_when_it_is(self):
        """The escape hatch for a broken mailer. The session is unchanged —
        it is issued either way — and only the flag the review step reads
        moves, so a deployment that cannot deliver mail can still take an
        application all the way to a submit."""
        response = self.client.post(self.url, self._payload(), format="json")

        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        data = response.data["data"]
        self.assertFalse(data["email_verification_required"])
        self.assertIn("access_token", data)
        self.assertEqual(data["user"]["role"], UserModel.Roles.STUDENT)

    def test_signup_defaults_to_student_when_role_is_omitted(self):
        # The role field was added after this endpoint shipped, so a caller that
        # sends no role at all must still get a student account.
        payload = self._payload()
        payload.pop("role", None)
        response = self.client.post(self.url, payload, format="json")

        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(
            UserModel.objects.get(email="newstudent@example.com").role,
            UserModel.Roles.STUDENT,
        )

    def test_signup_creates_the_teacher_account_itself(self):
        response = self.client.post(
            self.url,
            self._payload(
                username="newteacher",
                email="newteacher@example.com",
                role=UserModel.Roles.TEACHER,
            ),
            format="json",
        )

        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        data = response.data["data"]
        self.assertIn("access_token", data)
        self.assertEqual(data["user"]["role"], UserModel.Roles.TEACHER)

        user = UserModel.objects.get(email="newteacher@example.com")
        self.assertEqual(user.role, UserModel.Roles.TEACHER)
        self.assertTrue(user.is_teacher)
        self.assertTrue(user.is_active)
        self.assertEqual(user.account_status, UserModel.AccountStatus.ACTIVE)
        self.assertFalse(user.is_advisor)
        self.assertTrue(user.check_password("StrongPass123!"))

    def test_a_new_teacher_can_sign_in_before_confirming_the_address(self):
        """**Signing in is not gated on the link**, and this is the property
        that keeps the flow honest.

        Signup already put this account in the portal; refusing the same
        account at the login form the next morning would lock somebody out of
        an application they are halfway through, over a link still sitting
        unread in an inbox. The gate is at the submit instead.
        """
        self.client.post(
            self.url,
            self._payload(
                username="newteacher",
                email="newteacher@example.com",
                role=UserModel.Roles.TEACHER,
            ),
            format="json",
        )
        self.assertFalse(
            UserModel.objects.get(email="newteacher@example.com").is_verified
        )

        response = self.client.post(
            "/api/auth/login/",
            {"email": "newteacher@example.com", "password": "StrongPass123!"},
            format="json",
        )

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertIn("access_token", response.data["data"])

    def test_signup_teacher_can_log_in_once_confirmed(self):
        self.client.post(
            self.url,
            self._payload(
                username="newteacher",
                email="newteacher@example.com",
                role=UserModel.Roles.TEACHER,
            ),
            format="json",
        )
        UserModel.objects.filter(email="newteacher@example.com").update(is_verified=True)

        response = self.client.post(
            "/api/auth/login/",
            {"email": "newteacher@example.com", "password": "StrongPass123!"},
            format="json",
        )

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["data"]["user"]["role"], UserModel.Roles.TEACHER)

    def test_a_wrong_password_is_refused_the_same_way_it_always_was(self):
        """The enumeration rule: a wrong password says nothing about whether
        the address exists or what state the account is in."""
        self.client.post(self.url, self._payload(), format="json")

        response = self.client.post(
            "/api/auth/login/",
            {"email": "newstudent@example.com", "password": "WrongPass123!"},
            format="json",
        )

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertNotIn("access_token", str(response.data))

    def test_signup_rejects_admin_role(self):
        # Nobody may hand themselves an admin account through the public form.
        response = self.client.post(
            self.url, self._payload(role=UserModel.Roles.ADMIN), format="json"
        )

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertFalse(UserModel.objects.filter(email="newstudent@example.com").exists())

    def test_signup_rejects_unknown_role(self):
        response = self.client.post(self.url, self._payload(role="WIZARD"), format="json")

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertFalse(UserModel.objects.filter(email="newstudent@example.com").exists())

    def test_signup_rejects_duplicate_email(self):
        UserModel.objects.create_user(
            username="existing",
            email="newstudent@example.com",
            password="StrongPass123!",
            role=UserModel.Roles.STUDENT,
        )
        response = self.client.post(self.url, self._payload(), format="json")
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_signup_notifies_active_admins(self):
        """Public signup fans out an in-app notice to every active admin —
        same shape as a teacher/advisor application submit."""
        admin = UserModel.objects.create_user(
            username="siteadmin",
            email="siteadmin@example.com",
            password="StrongPass123!",
            role=UserModel.Roles.ADMIN,
            is_verified=True,
        )
        inactive = UserModel.objects.create_user(
            username="oldadmin",
            email="oldadmin@example.com",
            password="StrongPass123!",
            role=UserModel.Roles.ADMIN,
            account_status=UserModel.AccountStatus.DEACTIVATED,
        )

        response = self.client.post(self.url, self._payload(), format="json")

        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        notice = Notification.objects.get(recipient=admin, verb="USER_SIGNED_UP")
        self.assertIn("student", notice.title.lower())
        self.assertEqual(notice.related_object_type, "student_onboarding")
        self.assertFalse(
            Notification.objects.filter(recipient=inactive, verb="USER_SIGNED_UP").exists()
        )


class PublicAuthCsrfTests(APITestCase):
    """A stray Django admin session must not break the public auth endpoints.

    `apiClient` sends `credentials: "include"`, so a developer who has logged
    into /admin/ has their `sessionid` travel with every SPA request. With
    SessionAuthentication left on these views DRF authenticated the request as
    that admin and then enforced CSRF on it — which the SPA cannot satisfy
    from another origin with no CSRF token, so signing up failed with
    "CSRF Failed: Origin checking failed".
    """

    def setUp(self):
        # The default test client sets `_dont_enforce_csrf_checks`, which is
        # exactly the check being regressed — so this one must not.
        self.client = APIClient(enforce_csrf_checks=True)
        # Confirmed, as every admin-created account now is: this class is
        # about a stray Django session cookie, not about the verification
        # gate, and `test_login_is_unaffected` signs this account in.
        self.admin = UserModel.objects.create_user(
            username="siteadmin",
            email="siteadmin@example.com",
            password="StrongPass123!",
            role=UserModel.Roles.ADMIN,
            is_verified=True,
        )
        # Django's own session cookie, as /admin/ would have left it.
        self.client.force_login(self.admin)

    def test_signup_works_while_a_django_admin_session_cookie_is_present(self):
        response = self.client.post(
            "/api/auth/signup/",
            {
                "username": "newteacher",
                "first_name": "New",
                "last_name": "Teacher",
                "email": "newteacher@example.com",
                "password": "StrongPass123!",
                "role": UserModel.Roles.TEACHER,
            },
            format="json",
            HTTP_ORIGIN=SPA_ORIGIN,
        )

        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(
            UserModel.objects.get(email="newteacher@example.com").role,
            UserModel.Roles.TEACHER,
        )

    def test_the_other_public_auth_endpoints_are_reachable_too(self):
        # Login and refresh never had the bug (SimpleJWT clears
        # authentication_classes itself); these three are the ones that did.
        for url, payload in (
            ("/api/auth/forgot-password/", {"email": "siteadmin@example.com"}),
            ("/api/auth/reset-password/", {"uid": "x", "token": "y", "new_password": "a", "confirm_password": "a"}),
            ("/api/auth/google/", {"credential": "not-a-real-token"}),
        ):
            with self.subTest(url=url):
                response = self.client.post(url, payload, format="json", HTTP_ORIGIN=SPA_ORIGIN)
                # Any of these may legitimately reject the payload; what must
                # never happen is being turned away at the door with a 403.
                self.assertNotEqual(response.status_code, status.HTTP_403_FORBIDDEN)

    def test_login_is_unaffected(self):
        response = self.client.post(
            "/api/auth/login/",
            {"email": "siteadmin@example.com", "password": "StrongPass123!"},
            format="json",
            HTTP_ORIGIN=SPA_ORIGIN,
        )

        self.assertEqual(response.status_code, status.HTTP_200_OK)


class SignupNameValidationTests(APITestCase):
    """G-007 — first/last name reject digits and script/markup."""

    url = "/api/auth/signup/"

    def _payload(self, **overrides):
        payload = {
            "username": "namestudent",
            "first_name": "New",
            "last_name": "Student",
            "email": "namestudent@example.com",
            "password": "StrongPass123!",
            "role": UserModel.Roles.STUDENT,
        }
        payload.update(overrides)
        return payload

    def test_rejects_leading_digit_in_first_name(self):
        response = self.client.post(
            self.url,
            self._payload(first_name="2New", email="digits@example.com", username="digits"),
            format="json",
        )
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("first_name", response.data.get("data", response.data))

    def test_allows_digits_after_letters(self):
        response = self.client.post(
            self.url,
            self._payload(
                first_name="Ali2",
                last_name="Khan3",
                email="trailingdigit@example.com",
                username="trailingdigit",
            ),
            format="json",
        )
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)

    def test_rejects_script_markup_in_last_name(self):
        response = self.client.post(
            self.url,
            self._payload(
                last_name="<script>alert(1)</script>",
                email="xss@example.com",
                username="xssname",
            ),
            format="json",
        )
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("last_name", response.data.get("data", response.data))
        self.assertFalse(UserModel.objects.filter(email="xss@example.com").exists())

    def test_allows_hyphen_and_apostrophe_names(self):
        response = self.client.post(
            self.url,
            self._payload(
                first_name="Mary-Jane",
                last_name="O'Neill",
                email="hyphen@example.com",
                username="hyphenname",
            ),
            format="json",
        )
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)

from decimal import Decimal

from django.contrib.auth import get_user_model
from django.urls import reverse
from rest_framework import status
from rest_framework.test import APITestCase

from courses.models import Category, Course, CourseInstructor
from enrollments.models import Enrollment
from progress.models import CourseProgress

UserModel = get_user_model()

LOGIN_URL = "/api/auth/login/"


class CustomTokenObtainPairViewTests(APITestCase):
    def setUp(self):
        # Confirmed: these pin the view's response shapes, and an
        # unconfirmed address is refused for a reason none of them is about.
        # The refusal itself is pinned in `test_signup.py`.
        self.user = UserModel.objects.create_user(
            username="loginviewuser",
            email="loginviewuser@example.com",
            password="StrongPass123!",
            is_verified=True,
        )

    def test_login_success_returns_200_and_tokens(self):
        response = self.client.post(
            LOGIN_URL,
            {"email": "loginviewuser@example.com", "password": "StrongPass123!"},
        )

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertTrue(response.data["success"] if "success" in response.data else True)
        self.assertIn("data", response.data)
        self.assertIn("access_token", response.data["data"])
        self.assertIn("refresh_token", response.data["data"])

    def test_login_invalid_credentials_returns_error_shape(self):
        response = self.client.post(
            LOGIN_URL,
            {"email": "loginviewuser@example.com", "password": "WrongPassword!"},
        )

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("message", response.data)

    def test_login_inactive_user_returns_error(self):
        self.user.is_active = False
        self.user.save()

        response = self.client.post(
            LOGIN_URL,
            {"email": "loginviewuser@example.com", "password": "StrongPass123!"},
        )

        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)
        self.assertIn("message", response.data)


class StudentListCreateViewTests(APITestCase):
    def setUp(self):
        self.url = reverse("student-list-create")

        self.admin = UserModel.objects.create_user(
            username="adminuser",
            email="adminuser@example.com",
            password="StrongPass123!",
            role=UserModel.Roles.ADMIN,
        )

        self.student = UserModel.objects.create_user(
            username="existingstudent",
            email="existingstudent@example.com",
            password="StrongPass123!",
            role=UserModel.Roles.STUDENT,
        )

        self.teacher = UserModel.objects.create_user(
            username="existingteacher",
            email="existingteacher@example.com",
            password="StrongPass123!",
            role=UserModel.Roles.TEACHER,
        )

    def _valid_student_payload(self, **overrides):
        payload = {
            "username": "brandnewstudent",
            "first_name": "Brand",
            "last_name": "New",
            "email": "brandnewstudent@example.com",
            "password": "StrongPass123!",
        }
        payload.update(overrides)
        return payload

    def test_list_requires_authentication(self):
        response = self.client.get(self.url)

        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)

    def test_list_returns_only_students(self):
        self.client.force_authenticate(user=self.admin)

        response = self.client.get(self.url)

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        returned_usernames = [item["username"] for item in response.data["data"]["users"]]

        self.assertIn("existingstudent", returned_usernames)
        self.assertNotIn("existingteacher", returned_usernames)
        self.assertNotIn("adminuser", returned_usernames)

    def test_list_response_is_paginated_with_users_key(self):
        self.client.force_authenticate(user=self.admin)

        response = self.client.get(self.url)

        self.assertIn("users", response.data["data"])
        self.assertNotIn("results", response.data["data"])

    def test_create_requires_authentication(self):
        response = self.client.post(self.url, self._valid_student_payload())

        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)

    def test_create_valid_data_returns_201(self):
        self.client.force_authenticate(user=self.admin)

        response = self.client.post(self.url, self._valid_student_payload())

        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertTrue(
            UserModel.objects.filter(username="brandnewstudent", role=UserModel.Roles.STUDENT).exists()
        )

    def test_create_invalid_data_returns_400(self):
        self.client.force_authenticate(user=self.admin)

        response = self.client.post(
            self.url,
            self._valid_student_payload(email="existingstudent@example.com"),
        )

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_create_forbidden_for_teacher(self):
        self.client.force_authenticate(user=self.teacher)

        response = self.client.post(self.url, self._valid_student_payload())

        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)
        self.assertFalse(UserModel.objects.filter(username="brandnewstudent").exists())

    def test_create_forbidden_for_student(self):
        self.client.force_authenticate(user=self.student)

        response = self.client.post(self.url, self._valid_student_payload())

        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)
        self.assertFalse(UserModel.objects.filter(username="brandnewstudent").exists())


class TeacherListCreateViewTests(APITestCase):
    def setUp(self):
        self.url = reverse("teacher-list-create")

        self.admin = UserModel.objects.create_user(
            username="adminuser",
            email="adminuser@example.com",
            password="StrongPass123!",
            role=UserModel.Roles.ADMIN,
        )

        self.student = UserModel.objects.create_user(
            username="existingstudent",
            email="existingstudent@example.com",
            password="StrongPass123!",
            role=UserModel.Roles.STUDENT,
        )

        self.teacher = UserModel.objects.create_user(
            username="existingteacher",
            email="existingteacher@example.com",
            password="StrongPass123!",
            role=UserModel.Roles.TEACHER,
        )

    def _valid_teacher_payload(self, **overrides):
        payload = {
            "username": "brandnewteacher",
            "first_name": "Brand",
            "last_name": "New",
            "email": "brandnewteacher@example.com",
            "password": "StrongPass123!",
        }
        payload.update(overrides)
        return payload

    def test_list_requires_authentication(self):
        response = self.client.get(self.url)

        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)

    def test_list_returns_only_teachers(self):
        self.client.force_authenticate(user=self.admin)

        response = self.client.get(self.url)

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        returned_usernames = [item["username"] for item in response.data["data"]["users"]]

        self.assertIn("existingteacher", returned_usernames)
        self.assertNotIn("existingstudent", returned_usernames)
        self.assertNotIn("adminuser", returned_usernames)

    def test_list_response_is_paginated_with_users_key(self):
        self.client.force_authenticate(user=self.admin)

        response = self.client.get(self.url)

        self.assertIn("users", response.data["data"])
        self.assertNotIn("results", response.data["data"])

    def test_create_requires_authentication(self):
        response = self.client.post(self.url, self._valid_teacher_payload())

        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)

    def test_create_valid_data_returns_201(self):
        self.client.force_authenticate(user=self.admin)

        response = self.client.post(self.url, self._valid_teacher_payload())

        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertTrue(
            UserModel.objects.filter(username="brandnewteacher", role=UserModel.Roles.TEACHER).exists()
        )

    def test_create_invalid_data_returns_400(self):
        self.client.force_authenticate(user=self.admin)

        response = self.client.post(
            self.url,
            self._valid_teacher_payload(email="existingteacher@example.com"),
        )

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_create_forbidden_for_teacher(self):
        self.client.force_authenticate(user=self.teacher)

        response = self.client.post(self.url, self._valid_teacher_payload())

        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)
        self.assertFalse(UserModel.objects.filter(username="brandnewteacher").exists())

    def test_create_forbidden_for_student(self):
        self.client.force_authenticate(user=self.student)

        response = self.client.post(self.url, self._valid_teacher_payload())

        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)
        self.assertFalse(UserModel.objects.filter(username="brandnewteacher").exists())


class TeacherDetailViewTests(APITestCase):
    def setUp(self):
        self.admin = UserModel.objects.create_user(
            username="adminuser",
            email="adminuser@example.com",
            password="StrongPass123!",
            role=UserModel.Roles.ADMIN,
        )

        self.teacher = UserModel.objects.create_user(
            username="detailteacher",
            email="detailteacher@example.com",
            password="StrongPass123!",
            first_name="Detail",
            last_name="Teacher",
            role=UserModel.Roles.TEACHER,
        )

        self.student = UserModel.objects.create_user(
            username="detailstudent",
            email="detailstudent@example.com",
            password="StrongPass123!",
            role=UserModel.Roles.STUDENT,
        )

        self.url = reverse("teacher-detail", kwargs={"pk": self.teacher.pk})

    def test_retrieve_requires_admin(self):
        self.client.force_authenticate(user=self.student)

        response = self.client.get(self.url)

        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)

    def test_retrieve_returns_teacher(self):
        self.client.force_authenticate(user=self.admin)

        response = self.client.get(self.url)

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["data"]["username"], "detailteacher")
        self.assertEqual(response.data["data"]["role"], UserModel.Roles.TEACHER)

    def test_update_teacher(self):
        self.client.force_authenticate(user=self.admin)

        response = self.client.patch(
            self.url,
            {
                "first_name": "Updated",
                "last_name": "Name",
                "account_status": UserModel.AccountStatus.SUSPENDED,
            },
        )

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.teacher.refresh_from_db()
        self.assertEqual(self.teacher.first_name, "Updated")
        self.assertEqual(self.teacher.account_status, UserModel.AccountStatus.SUSPENDED)

    def test_admin_can_flag_teacher_as_advisor(self):
        self.client.force_authenticate(user=self.admin)
        self.assertFalse(self.teacher.is_advisor)

        response = self.client.patch(self.url, {"is_advisor": True})

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertTrue(response.data["data"]["is_advisor"])
        self.teacher.refresh_from_db()
        self.assertTrue(self.teacher.is_advisor)

    def test_destroy_deactivates_teacher(self):
        self.client.force_authenticate(user=self.admin)

        response = self.client.delete(self.url)

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.teacher.refresh_from_db()
        self.assertEqual(self.teacher.account_status, UserModel.AccountStatus.DEACTIVATED)
        self.assertFalse(self.teacher.is_active)
        self.assertTrue(UserModel.objects.filter(pk=self.teacher.pk).exists())


class TeacherSelfServiceViewsTests(APITestCase):
    def setUp(self):
        self.teacher = UserModel.objects.create_user(
            username="selfteacher",
            email="selfteacher@example.com",
            password="StrongPass123!",
            role=UserModel.Roles.TEACHER,
        )

        self.other_teacher = UserModel.objects.create_user(
            username="otherteacher",
            email="otherteacher@example.com",
            password="StrongPass123!",
            role=UserModel.Roles.TEACHER,
        )

        self.student_one = UserModel.objects.create_user(
            username="enrolledstudentone",
            email="enrolledstudentone@example.com",
            password="StrongPass123!",
            role=UserModel.Roles.STUDENT,
        )

        self.student_two = UserModel.objects.create_user(
            username="enrolledstudenttwo",
            email="enrolledstudenttwo@example.com",
            password="StrongPass123!",
            role=UserModel.Roles.STUDENT,
        )

        self.unrelated_student = UserModel.objects.create_user(
            username="unrelatedstudent",
            email="unrelatedstudent@example.com",
            password="StrongPass123!",
            role=UserModel.Roles.STUDENT,
        )

        self.category = Category.objects.create(name="Compliance")

        # `Course.code` is unique, so two courses made without one collide on
        # the empty string — which is what made every test in this class error
        # in setUp rather than fail on anything it was written to check.
        self.assigned_course = Course.objects.create(
            title="Assigned Course",
            code="ASSIGNED-101",
            category=self.category,
        )
        CourseInstructor.objects.create(course=self.assigned_course, instructor=self.teacher)

        self.other_course = Course.objects.create(
            title="Other Teacher's Course",
            code="OTHER-101",
            category=self.category,
        )
        CourseInstructor.objects.create(course=self.other_course, instructor=self.other_teacher)

        # Every view under test counts and filters on `Enrollment.teacher`
        # (`services.get_teacher_enrolled_students_roster` and its siblings),
        # so an enrolment created without one belongs to nobody and these
        # rosters come back empty — the second half of the same fixture bug.
        Enrollment.objects.create(
            student=self.student_one, course=self.assigned_course, teacher=self.teacher
        )
        Enrollment.objects.create(
            student=self.student_two, course=self.assigned_course, teacher=self.teacher
        )
        Enrollment.objects.create(
            student=self.unrelated_student,
            course=self.other_course,
            teacher=self.other_teacher,
        )

        CourseProgress.objects.create(
            student=self.student_one,
            course=self.assigned_course,
            completion_percentage=50,
        )

    def test_assigned_courses_requires_teacher(self):
        self.client.force_authenticate(user=self.student_one)

        response = self.client.get(reverse("teacher-assigned-courses-list"))

        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)

    def test_assigned_courses_returns_only_own_courses_with_student_count(self):
        self.client.force_authenticate(user=self.teacher)

        response = self.client.get(reverse("teacher-assigned-courses-list"))

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        data = response.data["data"]
        self.assertEqual(data["total_courses"], 1)
        self.assertEqual(data["courses"][0]["id"], self.assigned_course.id)
        self.assertEqual(data["courses"][0]["total_students"], 2)

    def test_assigned_courses_with_students_returns_enrolled_students(self):
        self.client.force_authenticate(user=self.teacher)

        response = self.client.get(reverse("teacher-assigned-courses-students-list"))

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        data = response.data["data"]
        self.assertEqual(data["total_courses"], 1)
        course_data = data["courses"][0]
        self.assertEqual(course_data["id"], self.assigned_course.id)
        self.assertEqual(course_data["total_students"], 2)
        returned_student_ids = [entry["student"]["id"] for entry in course_data["students"]]
        self.assertIn(self.student_one.id, returned_student_ids)
        self.assertIn(self.student_two.id, returned_student_ids)

    def test_enrolled_students_roster_returns_only_teacher_students(self):
        self.client.force_authenticate(user=self.teacher)

        response = self.client.get(reverse("teacher-enrolled-students-roster"))

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        data = response.data["data"]
        self.assertEqual(data["total_students"], 2)
        returned_ids = {entry["id"] for entry in data["students"]}
        self.assertEqual(returned_ids, {self.student_one.id, self.student_two.id})
        student_one = next(entry for entry in data["students"] if entry["id"] == self.student_one.id)
        self.assertEqual(student_one["average_progress"], 50.0)
        self.assertEqual(student_one["courses_count"], 1)

    def test_enrolled_student_detail_returns_student_scoped_to_teacher_courses(self):
        self.client.force_authenticate(user=self.teacher)

        response = self.client.get(
            reverse("teacher-enrolled-student-detail", kwargs={"student_id": self.student_one.id})
        )

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        data = response.data["data"]
        self.assertEqual(data["student"]["id"], self.student_one.id)
        self.assertEqual(data["total_courses"], 1)
        self.assertEqual(data["courses"][0]["course"]["id"], self.assigned_course.id)
        self.assertEqual(data["courses"][0]["completion_percentage"], Decimal("50.00"))

    def test_enrolled_student_detail_returns_404_for_unrelated_student(self):
        self.client.force_authenticate(user=self.teacher)

        response = self.client.get(
            reverse("teacher-enrolled-student-detail", kwargs={"student_id": self.unrelated_student.id})
        )

        self.assertEqual(response.status_code, status.HTTP_404_NOT_FOUND)


class StudentDetailExtrasTests(APITestCase):
    """The admin's student page shows an enrolment count, an average progress
    and a last login that the student *list* deliberately does not carry."""

    def setUp(self):
        self.admin = UserModel.objects.create_user(
            username="detailadmin",
            email="detailadmin@example.com",
            password="StrongPass123!",
            role=UserModel.Roles.ADMIN,
        )
        self.student = UserModel.objects.create_user(
            username="detailstudent",
            email="detailstudent@example.com",
            password="StrongPass123!",
            role=UserModel.Roles.STUDENT,
        )
        self.url = reverse("student-detail", kwargs={"pk": self.student.pk})
        self.client.force_authenticate(user=self.admin)

    def test_detail_reports_zeroes_for_a_student_with_no_activity(self):
        response = self.client.get(self.url)

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        data = response.data["data"]
        self.assertEqual(data["enrollment_count"], 0)
        self.assertEqual(data["average_progress"], 0.0)
        self.assertIn("last_login", data)

    def test_detail_averages_progress_across_the_students_courses(self):
        teacher = UserModel.objects.create_user(
            username="detailteacher",
            email="detailteacher@example.com",
            password="StrongPass123!",
            role=UserModel.Roles.TEACHER,
        )
        category = Category.objects.create(name="Detail category")
        first = Course.objects.create(
            title="Detail course one", code="DET-901", category=category
        )
        second = Course.objects.create(
            title="Detail course two", code="DET-902", category=category
        )
        for course in (first, second):
            Enrollment.objects.create(student=self.student, course=course, teacher=teacher)
        CourseProgress.objects.create(student=self.student, course=first, completion_percentage=20)
        CourseProgress.objects.create(student=self.student, course=second, completion_percentage=80)

        data = self.client.get(self.url).data["data"]

        self.assertEqual(data["enrollment_count"], 2)
        self.assertEqual(data["average_progress"], 50.0)


class StudentApplicationStatusTests(APITestCase):
    """The admin's student screens carry the *application* decision beside the
    account one.

    Approving or rejecting a `StudentOnboarding` deliberately never touches
    `account_status` — a rejected applicant can still sign in to read why, a
    mistaken rejection is reopenable, and `student_onboarding.can_learn` is
    what refuses them at the two checkout doors — so serving only
    `account_status` left a rejected applicant reading "Active" here with
    nothing anywhere saying they had been turned away.
    """

    def setUp(self):
        self.admin = UserModel.objects.create_user(
            username="applicationadmin",
            email="applicationadmin@example.com",
            password="StrongPass123!",
            role=UserModel.Roles.ADMIN,
        )
        self.applicant = UserModel.objects.create_user(
            username="applicantstudent",
            email="applicantstudent@example.com",
            password="StrongPass123!",
            role=UserModel.Roles.STUDENT,
        )
        self.invited = UserModel.objects.create_user(
            username="invitedstudent",
            email="invitedstudent@example.com",
            password="StrongPass123!",
            role=UserModel.Roles.STUDENT,
        )
        self.list_url = reverse("student-list-create")
        self.client.force_authenticate(user=self.admin)

    def _row_for(self, response, username):
        rows = {item["username"]: item for item in response.data["data"]["users"]}
        return rows[username]

    def test_rejected_application_is_reported_while_the_account_stays_active(self):
        from student_onboarding.models import StudentOnboarding

        StudentOnboarding.objects.create(
            user=self.applicant,
            status=StudentOnboarding.ApplicationStatus.REJECTED,
        )

        response = self.client.get(self.list_url)

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        row = self._row_for(response, "applicantstudent")
        self.assertEqual(row["application_status"], "REJECTED")
        self.assertEqual(row["application_status_display"], "Rejected")
        # The account itself is untouched by a rejection, which is the whole
        # reason both have to be on the row.
        self.assertEqual(row["account_status"], UserModel.AccountStatus.ACTIVE)

    def test_a_student_with_no_application_reports_null_rather_than_a_verdict(self):
        response = self.client.get(self.list_url)

        row = self._row_for(response, "invitedstudent")
        self.assertIsNone(row["application_status"])
        self.assertIsNone(row["application_status_display"])

    def test_detail_carries_the_application_status_too(self):
        from student_onboarding.models import StudentOnboarding

        StudentOnboarding.objects.create(
            user=self.applicant,
            status=StudentOnboarding.ApplicationStatus.UNDER_REVIEW,
        )

        response = self.client.get(
            reverse("student-detail", kwargs={"pk": self.applicant.pk})
        )

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["data"]["application_status"], "UNDER_REVIEW")

    def test_the_list_does_not_query_once_per_student(self):
        """`select_related` is what keeps a hundred rows one query."""
        from student_onboarding.models import StudentOnboarding

        StudentOnboarding.objects.create(
            user=self.applicant,
            status=StudentOnboarding.ApplicationStatus.APPROVED,
        )

        # Two queries whatever the page holds: the paginator's count and the
        # page itself, the application joined into the second. Without the
        # `select_related` this grows by one per row.
        with self.assertNumQueries(2):
            self.client.get(self.list_url)


class TeacherApplicationStatusTests(APITestCase):
    """The admin's teacher screens carry **both** applications a TEACHER
    account can hold, beside the account's own status.

    Reviewing either one never touches `account_status`, so without this a
    rejected applicant read "Active" here and nowhere said otherwise. The
    advisor one belongs on this list as well as the advisor roster: an account
    that signed itself up to advise is a teacher row from the moment it
    exists, while `is_advisor` — and so a place on Admin → Advisors — is
    granted only at approval, so a rejected advisor applicant appears on this
    screen and on no other.
    """

    def setUp(self):
        self.admin = UserModel.objects.create_user(
            username="teacherappadmin",
            email="teacherappadmin@example.com",
            password="StrongPass123!",
            role=UserModel.Roles.ADMIN,
        )
        self.applicant = UserModel.objects.create_user(
            username="teacherapplicant",
            email="teacherapplicant@example.com",
            password="StrongPass123!",
            role=UserModel.Roles.TEACHER,
        )
        self.hired = UserModel.objects.create_user(
            username="hiredteacher",
            email="hiredteacher@example.com",
            password="StrongPass123!",
            role=UserModel.Roles.TEACHER,
        )
        self.list_url = reverse("teacher-list-create")
        self.client.force_authenticate(user=self.admin)

    def _row_for(self, response, username):
        rows = {item["username"]: item for item in response.data["data"]["users"]}
        return rows[username]

    def test_rejected_teacher_application_is_reported_while_the_account_stays_active(self):
        from teacher_onboarding.models import TeacherOnboarding

        TeacherOnboarding.objects.create(
            user=self.applicant,
            status=TeacherOnboarding.ApplicationStatus.REJECTED,
        )

        response = self.client.get(self.list_url)

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        row = self._row_for(response, "teacherapplicant")
        self.assertEqual(row["application_status"], "REJECTED")
        self.assertEqual(row["application_status_display"], "Rejected")
        self.assertIsNone(row["advisor_application_status"])
        self.assertEqual(row["account_status"], UserModel.AccountStatus.ACTIVE)

    def test_a_rejected_advisor_applicant_is_reported_on_the_teacher_list(self):
        from advisor_onboarding.models import AdvisorOnboarding

        AdvisorOnboarding.objects.create(
            user=self.applicant,
            status=AdvisorOnboarding.ApplicationStatus.REJECTED,
        )

        row = self._row_for(self.client.get(self.list_url), "teacherapplicant")

        self.assertEqual(row["advisor_application_status"], "REJECTED")
        self.assertEqual(row["advisor_application_status_display"], "Rejected")
        self.assertIsNone(row["application_status"])
        # Never flagged, so Admin → Advisors cannot show them: this screen is
        # the only one they appear on.
        self.assertFalse(row["is_advisor"])

    def test_an_upgrading_teacher_carries_both(self):
        from advisor_onboarding.models import AdvisorOnboarding
        from teacher_onboarding.models import TeacherOnboarding

        TeacherOnboarding.objects.create(
            user=self.applicant,
            status=TeacherOnboarding.ApplicationStatus.APPROVED,
        )
        AdvisorOnboarding.objects.create(
            user=self.applicant,
            status=AdvisorOnboarding.ApplicationStatus.UNDER_REVIEW,
            origin=AdvisorOnboarding.Origin.EXISTING_TEACHER,
        )

        row = self._row_for(self.client.get(self.list_url), "teacherapplicant")

        self.assertEqual(row["application_status"], "APPROVED")
        self.assertEqual(row["advisor_application_status"], "UNDER_REVIEW")

    def test_a_teacher_with_no_application_reports_null_rather_than_a_verdict(self):
        row = self._row_for(self.client.get(self.list_url), "hiredteacher")

        self.assertIsNone(row["application_status"])
        self.assertIsNone(row["advisor_application_status"])

    def test_detail_carries_both_application_statuses(self):
        from teacher_onboarding.models import TeacherOnboarding

        TeacherOnboarding.objects.create(
            user=self.applicant,
            status=TeacherOnboarding.ApplicationStatus.CHANGES_REQUESTED,
        )

        response = self.client.get(
            reverse("teacher-detail", kwargs={"pk": self.applicant.pk})
        )

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["data"]["application_status"], "CHANGES_REQUESTED")
        self.assertIsNone(response.data["data"]["advisor_application_status"])

    def test_the_list_does_not_query_once_per_teacher(self):
        """`select_related` is what keeps a page of rows one query."""
        from teacher_onboarding.models import TeacherOnboarding

        TeacherOnboarding.objects.create(
            user=self.applicant,
            status=TeacherOnboarding.ApplicationStatus.APPROVED,
        )

        # The paginator's count and the page itself, both applications joined
        # into the second. Without the `select_related` this grows by two per
        # row.
        with self.assertNumQueries(2):
            self.client.get(self.list_url)

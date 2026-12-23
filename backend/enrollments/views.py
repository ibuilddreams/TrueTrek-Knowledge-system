from django.contrib.auth import get_user_model
from django.http import FileResponse
from rest_framework import generics
from rest_framework.parsers import FormParser, MultiPartParser
from rest_framework.permissions import IsAuthenticated

from common.import_files import ImportFileError
from common.pagination import Pagination
from common.response import error_response, success_response
from courses.models import Course
from courses.serializers import CourseListSerializer
from payments.gating import refuse_if_gateway_enforced
from student_onboarding.permissions import IsApprovedStudent
from users.permissions import IsAdmin, IsStudent, IsTeacher

from progress.models import CourseProgress

from .models import Enrollment, EnrollmentHistory
from .serializers import (
    AdminEnrollmentWriteSerializer,
    CourseEnrolledStudentSerializer,
    EnrollmentListSerializer,
    EnrollmentManageSerializer,
    EnrollmentStatusUpdateSerializer,
    EnrollmentStudentSerializer,
    EnrollmentWriteSerializer,
)
from .services import (
    bulk_import_enrollments,
    get_enrollment_card_data,
    get_enrollment_import_sample,
    get_student_certificates,
    get_student_enrolled_course_detail,
    purchase_courses,
    remove_enrollment,
)

UserModel = get_user_model()


class StudentCertificatesView(generics.GenericAPIView):
    permission_classes = [IsStudent]

    def get(self, request):
        data = get_student_certificates(request.user)
        return success_response(data, message="Student certificates fetched successfully")


class StudentEnrolledCourseDetailView(generics.GenericAPIView):
    permission_classes = [IsStudent]

    def get(self, request, course_id):
        data = get_student_enrolled_course_detail(request.user, course_id, request=request)
        if data is None:
            return error_response(
                message="You are not enrolled in this course.",
                status_code=404,
            )
        return success_response(data, message="Enrolled course details fetched successfully")


class EnrollmentListCreateView(generics.ListCreateAPIView):
    # Student self-enroll (POST) is temporarily disabled — commented out below, not removed.
    http_method_names = ["get", "head", "options"]
    permission_classes = [IsAuthenticated]
    pagination_class = Pagination

    def get_permissions(self):
        # if self.request.method == "POST":
        #     return [IsStudent()]
        return super().get_permissions()

    def get_queryset(self):
        from memberships.services import sync_membership_access

        sync_membership_access(self.request.user)
        return (
            Enrollment.objects.filter(
                student=self.request.user,
                status__in=[
                    Enrollment.EnrollmentStatus.ACTIVE,
                    Enrollment.EnrollmentStatus.COMPLETED,
                ],
            )
            .select_related("course", "course__category")
            .prefetch_related("course__tags", "course__instructors__instructor")
        )

    def get_serializer_class(self):
        # if self.request.method == "POST":
        #     return EnrollmentWriteSerializer
        return EnrollmentListSerializer

    def get_serializer_context(self):
        context = super().get_serializer_context()
        course_ids = list(
            Enrollment.objects.filter(
                student=self.request.user,
                status__in=[
                    Enrollment.EnrollmentStatus.ACTIVE,
                    Enrollment.EnrollmentStatus.COMPLETED,
                ],
            ).values_list("course_id", flat=True)
        )
        progress_map = {
            progress.course_id: progress
            for progress in CourseProgress.objects.filter(
                student=self.request.user, course_id__in=course_ids
            )
        }
        context["progress_map"] = progress_map
        context["card_map"] = get_enrollment_card_data(self.request.user, course_ids)
        return context

    def list(self, request, *args, **kwargs):
        enrollments = self.filter_queryset(self.get_queryset())
        page = self.paginate_queryset(enrollments)
        serializer = self.get_serializer(page, many=True)
        paginated_data = self.paginator.get_paginated_response(serializer.data).data
        return success_response(paginated_data, message="Enrollments fetched successfully")

    # def create(self, request, *args, **kwargs):
    #     serializer = self.get_serializer(data=request.data)
    #     serializer.is_valid(raise_exception=True)
    #     enrollment = serializer.save()
    #     return success_response(
    #         EnrollmentListSerializer(enrollment).data,
    #         message="Enrolled successfully",
    #         status_code=201,
    #     )


class AdminEnrollmentListView(generics.ListCreateAPIView):
    permission_classes = [IsAdmin]
    pagination_class = Pagination

    def get_queryset(self):
        queryset = Enrollment.objects.select_related(
            "student", "course", "course__category"
        ).prefetch_related("course__tags", "course__instructors__instructor")

        course_id = self.request.query_params.get("course")
        if course_id:
            queryset = queryset.filter(course_id=course_id)

        teacher_id = self.request.query_params.get("teacher")
        if teacher_id:
            queryset = queryset.filter(teacher_id=teacher_id)

        return queryset

    def get_serializer_class(self):
        if self.request.method == "POST":
            return AdminEnrollmentWriteSerializer
        return EnrollmentManageSerializer

    def list(self, request, *args, **kwargs):
        enrollments = self.filter_queryset(self.get_queryset())
        page = self.paginate_queryset(enrollments)
        serializer = self.get_serializer(page, many=True)
        paginated_data = self.paginator.get_paginated_response(serializer.data).data
        return success_response(paginated_data, message="Enrollments fetched successfully")

    def create(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        enrollment = serializer.save()
        return success_response(
            EnrollmentManageSerializer(enrollment).data,
            message="Student enrolled successfully",
            status_code=201,
        )


class EnrollmentBulkImportView(generics.GenericAPIView):
    permission_classes = [IsAdmin]
    parser_classes = [MultiPartParser, FormParser]

    def post(self, request, *args, **kwargs):
        uploaded_file = request.FILES.get("file")
        try:
            result = bulk_import_enrollments(uploaded_file)
        except ImportFileError as exc:
            return error_response(message=str(exc), status_code=400)

        message = (
            f"Import completed: {result['success_count']} created, "
            f"{result['skipped_count']} skipped as duplicates, "
            f"{result['failed_count']} failed."
        )
        return success_response(result, message=message)


class EnrollmentBulkImportSampleView(generics.GenericAPIView):
    permission_classes = [IsAdmin]

    def get(self, request, *args, **kwargs):
        file_format = request.query_params.get("file_format", "csv")
        try:
            buffer, filename, content_type = get_enrollment_import_sample(file_format)
        except ImportFileError as exc:
            return error_response(message=str(exc), status_code=400)

        response = FileResponse(buffer, as_attachment=True, filename=filename)
        response["Content-Type"] = content_type
        return response


class AdminEnrollmentDetailView(generics.GenericAPIView):
    serializer_class = EnrollmentStatusUpdateSerializer
    permission_classes = [IsAdmin]

    def patch(self, request, pk):
        try:
            enrollment = Enrollment.objects.select_related(
                "student", "course", "course__category"
            ).get(pk=pk)
        except Enrollment.DoesNotExist:
            return error_response(
                message="Enrollment with the given id does not exist.", status_code=404
            )

        serializer = self.get_serializer(instance=enrollment, data=request.data)
        serializer.is_valid(raise_exception=True)

        previous_status = enrollment.status
        enrollment.status = serializer.validated_data["status"]
        enrollment.save(update_fields=["status", "updated_at"])

        EnrollmentHistory.objects.create(
            enrollment=enrollment,
            previous_status=previous_status,
            new_status=enrollment.status,
            note=serializer.validated_data["note"],
        )

        return success_response(
            EnrollmentManageSerializer(enrollment).data,
            message="Enrollment status updated successfully",
        )

    def delete(self, request, pk):
        try:
            enrollment = Enrollment.objects.select_related("student", "course").get(pk=pk)
        except Enrollment.DoesNotExist:
            return error_response(
                message="Enrollment with the given id does not exist.", status_code=404
            )

        remove_enrollment(enrollment)
        return success_response(None, message="Enrollment removed successfully")


class AdminCourseEnrollmentListView(generics.GenericAPIView):
    permission_classes = [IsAdmin]

    def get(self, request, course_id):
        if not Course.objects.filter(pk=course_id).exists():
            return error_response(message="Course with the given id does not exist.", status_code=404)

        enrollments = Enrollment.objects.filter(course_id=course_id).select_related("student")

        data = {
            "total_students": enrollments.count(),
            "students": CourseEnrolledStudentSerializer(enrollments, many=True).data,
        }
        return success_response(data, message="Enrolled students fetched successfully")


class AdminStudentEnrollmentListView(generics.GenericAPIView):
    permission_classes = [IsAdmin]

    def get(self, request, student_id):
        try:
            student = UserModel.objects.get(pk=student_id, role=UserModel.Roles.STUDENT)
        except UserModel.DoesNotExist:
            return error_response(
                message="Student with the given id does not exist.", status_code=404
            )

        courses = Course.objects.filter(
            enrollments__student_id=student_id
        ).select_related("category").prefetch_related("tags", "instructors__instructor")

        data = {
            "student": EnrollmentStudentSerializer(student).data,
            "total_courses": courses.count(),
            "courses": CourseListSerializer(courses, many=True).data,
        }
        return success_response(data, message="Student's courses fetched successfully")


class TeacherEnrollmentListView(generics.ListAPIView):
    serializer_class = EnrollmentManageSerializer
    permission_classes = [IsTeacher]
    pagination_class = Pagination

    def get_queryset(self):
        queryset = Enrollment.objects.filter(
            teacher=self.request.user
        ).select_related("student", "course", "course__category").prefetch_related(
            "course__tags", "course__instructors__instructor"
        )

        course_id = self.request.query_params.get("course")
        if course_id:
            queryset = queryset.filter(course_id=course_id)

        return queryset

    def list(self, request, *args, **kwargs):
        enrollments = self.filter_queryset(self.get_queryset())
        page = self.paginate_queryset(enrollments)
        serializer = self.get_serializer(page, many=True)
        paginated_data = self.paginator.get_paginated_response(serializer.data).data
        return success_response(paginated_data, message="Enrollments fetched successfully")


class CoursePurchaseView(generics.GenericAPIView):
    """Prototype checkout: no real payment gateway yet — the UI says so
    plainly, simulates the payment, then calls this to enroll the student.

    Replaces the cart's checkout, which drained a stored basket. A purchase
    now names the courses outright, so a student can buy one from the portal
    without anything having to be kept between pages.

    One of the **two doors** a student application gates
    (`student_onboarding.services.can_learn`), the other being
    `pathways.PathwayCheckoutView`. Joining the programme is the only thing
    approval decides: every other student-facing write already requires an
    enrolment, so acquiring one is the only place an unapproved account could
    become a participant.

    The two permissions are listed rather than OR'd: `IsStudent` still leads,
    so anybody who was refused here before is refused for the same reason, and
    `IsApprovedStudent` adds "and is not sitting behind an undecided
    application of its own". DRF reports the first failing class's `.message`,
    so a waiting applicant reads that one's sentence rather than a bare "you
    do not have permission". A student holding no application — every student
    an admin created, invited or seeded — passes it unchanged.
    """

    permission_classes = [IsStudent, IsApprovedStudent]

    def post(self, request):
        # Payment comes first now. `payments` opens a Stripe Checkout
        # Session and calls the service below once the money has
        # actually arrived, so this endpoint — which grants outright —
        # refuses while a real gateway is configured.
        refusal = refuse_if_gateway_enforced()
        if refusal is not None:
            return refusal

        course_ids = request.data.get("course_ids")

        # A single id is the common case from the portal's Buy course modal,
        # but the service handles a batch, so accept either shape.
        if isinstance(course_ids, int) and not isinstance(course_ids, bool):
            course_ids = [course_ids]

        if (
            not isinstance(course_ids, list)
            or not course_ids
            or not all(
                isinstance(course_id, int) and not isinstance(course_id, bool)
                for course_id in course_ids
            )
        ):
            return error_response(
                message="course_ids must be a non-empty list of course ids.",
                status_code=400,
            )

        result = purchase_courses(
            request.user,
            course_ids,
            referral_code=request.data.get("referral_code") or None,
        )

        # Nothing bought and nothing already owned means every id failed —
        # that is the student's whole request refused, not a partial success.
        if not result["enrolled"] and not result["already_enrolled"]:
            return error_response(
                message=result["failed"][0]["reason"]
                if result["failed"]
                else "That purchase could not be completed.",
                status_code=400,
            )

        return success_response(result, message="Purchase completed")

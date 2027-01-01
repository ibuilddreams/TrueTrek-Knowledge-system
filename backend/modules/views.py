from django.db.models import Q
from rest_framework import generics
from rest_framework.permissions import IsAuthenticated

from common.models import Status
from common.pagination import Pagination
from common.response import error_response, success_response
from courses.models import Course
from courses.services import is_course_instructor

from enrollments.models import Enrollment
from lessons.models import Lesson
from progress.services import (
    get_module_lock_info,
    lesson_locks_for_courses,
    mark_module_recap_reviewed,
    module_recap_reviewed_at,
)
from users.permissions import IsStudent

from .models import Module
from .permissions import IsCourseInstructorOrAdmin
from .recap import build_module_recap
from .serializers import ModuleOrderEntrySerializer, ModuleSerializer, ModuleWriteSerializer
from .services import ModuleReorderError, reorder_modules


class ModuleListCreateView(generics.ListCreateAPIView):
    queryset = Module.objects.select_related("course")
    pagination_class = Pagination

    def get_permissions(self):
        if self.request.method == "GET":
            return [IsAuthenticated()]
        return [IsCourseInstructorOrAdmin()]

    def get_queryset(self):
        queryset = super().get_queryset()
        course_id = self.request.query_params.get("course")
        if course_id:
            queryset = queryset.filter(course_id=course_id)

        user = self.request.user
        if self.request.method == "GET" and not (user.is_authenticated and user.is_admin):
            if user.is_authenticated and user.is_teacher:
                queryset = queryset.filter(
                    Q(course__status=Status.PUBLISHED) | Q(course__instructors__instructor=user)
                ).distinct()
            else:
                queryset = queryset.filter(course__status=Status.PUBLISHED)

        return queryset

    def get_serializer_class(self):
        if self.request.method == "POST":
            return ModuleWriteSerializer
        return ModuleSerializer

    def list(self, request, *args, **kwargs):
        modules = self.filter_queryset(self.get_queryset())
        page = self.paginate_queryset(modules)
        serializer = self.get_serializer(page, many=True)
        paginated_data = self.paginator.get_paginated_response(serializer.data).data
        return success_response(paginated_data, message="Modules fetched successfully")

    def create(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        module = serializer.save()
        return success_response(
            ModuleSerializer(module).data,
            message="Module created successfully",
            status_code=201,
        )


class ModuleDetailView(generics.RetrieveUpdateDestroyAPIView):
    http_method_names = ["get", "patch", "delete", "head", "options"]
    queryset = Module.objects.select_related("course")

    def get_permissions(self):
        if self.request.method == "GET":
            return [IsAuthenticated()]
        return [IsCourseInstructorOrAdmin()]

    def get_queryset(self):
        queryset = super().get_queryset()

        user = self.request.user
        if self.request.method == "GET" and not (user.is_authenticated and user.is_admin):
            if user.is_authenticated and user.is_teacher:
                queryset = queryset.filter(
                    Q(course__status=Status.PUBLISHED) | Q(course__instructors__instructor=user)
                ).distinct()
            else:
                queryset = queryset.filter(course__status=Status.PUBLISHED)

        return queryset

    def get_serializer_class(self):
        if self.request.method == "PATCH":
            return ModuleWriteSerializer
        return ModuleSerializer

    def retrieve(self, request, *args, **kwargs):
        try:
            module = self.get_queryset().get(pk=kwargs["pk"])
        except Module.DoesNotExist:
            return error_response(message="Module with the given id does not exist.", status_code=404)

        serializer = self.get_serializer(module)
        return success_response(serializer.data, message="Module fetched successfully")

    def update(self, request, *args, **kwargs):
        try:
            module = self.get_queryset().get(pk=kwargs["pk"])
        except Module.DoesNotExist:
            return error_response(message="Module with the given id does not exist.", status_code=404)

        self.check_object_permissions(request, module)

        partial = kwargs.pop("partial", False)
        serializer = self.get_serializer(module, data=request.data, partial=partial)
        serializer.is_valid(raise_exception=True)
        module = serializer.save()
        return success_response(ModuleSerializer(module).data, message="Module updated successfully")

    def destroy(self, request, *args, **kwargs):
        try:
            module = self.get_queryset().get(pk=kwargs["pk"])
        except Module.DoesNotExist:
            return error_response(message="Module with the given id does not exist.", status_code=404)

        self.check_object_permissions(request, module)

        module.delete()
        return success_response(None, message="Module deleted successfully")


class ModuleOrderView(generics.GenericAPIView):
    http_method_names = ["patch", "head", "options"]
    serializer_class = ModuleOrderEntrySerializer

    def get_permissions(self):
        return [IsCourseInstructorOrAdmin()]

    def patch(self, request, *args, **kwargs):
        course_id = kwargs["course_id"]
        try:
            course = Course.objects.get(pk=course_id)
        except Course.DoesNotExist:
            return error_response(message="Course with the given id does not exist.", status_code=404)

        if not (request.user.is_admin or is_course_instructor(request.user, course)):
            return error_response(
                message="You do not have permission to perform this action.",
                status_code=403,
            )

        serializer = self.get_serializer(data=request.data, many=True)
        serializer.is_valid(raise_exception=True)

        try:
            modules = reorder_modules(course_id, serializer.validated_data)
        except ModuleReorderError as exc:
            return error_response(message=str(exc), status_code=400)

        return success_response(
            ModuleSerializer(modules, many=True).data,
            message="Modules reordered successfully",
        )


class ModuleRecapView(generics.GenericAPIView):
    """The module recap: every lesson summarised in one place, plus the cheat
    sheet drawn from them (`modules/recap.py`).

    Read by an enrolled student, by the course's instructors and by an admin —
    the same three people who can see the module's lessons, because that is
    all this is. A locked module's recap is refused for the reason its lessons
    are: reading ahead is reading ahead whichever screen it happens on.

    **A student sees only the lessons they have reached.** The recap prints
    the lessons' own written content, so a locked lesson left in it would be
    a way to read ahead from the one page built for looking back. Staff see
    the module whole.

    It also carries whether *this* student has read it since their last quiz
    attempt, since that is what the retake gate asks
    (`progress.services.recap_reviewed_since_last_attempt`) and the screen has
    to be able to say so without a second request.
    """

    http_method_names = ["get", "head", "options"]
    permission_classes = [IsAuthenticated]
    serializer_class = None

    def get(self, request, pk):
        module = _get_readable_module_or_none(request.user, pk)
        if module is None:
            return error_response(message="Module with the given id does not exist.", status_code=404)

        if request.user.is_student:
            lock_info = get_module_lock_info(request.user, module)
            if lock_info:
                return error_response(message=lock_info["reason"], status_code=403, data=lock_info)

        lessons = None
        if request.user.is_student:
            # The recap prints the lessons' own writing, so it has to respect
            # the same sequence the lessons themselves do — otherwise it is a
            # way to read a locked lesson's content from the page that exists
            # to revise the ones already watched.
            locks = lesson_locks_for_courses(request.user, [module.course_id])
            lessons = [
                lesson
                for lesson in Lesson.objects.filter(module=module).order_by("order", "id")
                if not locks.get(lesson.id)
            ]

        data = build_module_recap(module, lessons=lessons)
        data["reviewed_at"] = (
            module_recap_reviewed_at(request.user, module) if request.user.is_student else None
        )
        return success_response(data, message="Module recap fetched successfully")


class ModuleRecapReviewedView(generics.GenericAPIView):
    """"I've read this." — what re-opens a spent quiz cycle.

    Self-attested, like a lesson being marked complete, and for the same
    reason: there is no way to measure reading and a gate that could not be
    cleared by the student themselves would be a dead end rather than a
    revision step. What it *is* good for is making the student go back to the
    material and say so, which is the whole of what the gate asks.
    """

    http_method_names = ["post", "head", "options"]
    permission_classes = [IsStudent]
    serializer_class = None

    def post(self, request, pk):
        try:
            module = Module.objects.select_related("course").get(pk=pk)
        except Module.DoesNotExist:
            return error_response(message="Module with the given id does not exist.", status_code=404)

        if not Enrollment.objects.filter(
            student=request.user,
            course_id=module.course_id,
            status=Enrollment.EnrollmentStatus.ACTIVE,
        ).exists():
            return error_response(message="You are not enrolled in this course.", status_code=403)

        lock_info = get_module_lock_info(request.user, module)
        if lock_info:
            return error_response(message=lock_info["reason"], status_code=403, data=lock_info)

        review = mark_module_recap_reviewed(request.user, module)
        return success_response(
            {"module_id": module.id, "reviewed_at": review.reviewed_at},
            message="Module recap marked as read",
        )


def _get_readable_module_or_none(user, pk):
    """The module, if this user may read its contents at all.

    Deliberately the same three cases the lesson list already allows: an
    admin, one of the course's instructors, and a student with an ACTIVE
    enrolment. Anything else is a 404 rather than a 403 — a course somebody
    has not bought should not confirm which of its modules exist.
    """
    try:
        module = Module.objects.select_related("course").get(pk=pk)
    except Module.DoesNotExist:
        return None

    if user.is_admin:
        return module
    if user.is_teacher and is_course_instructor(user, module.course):
        return module
    if Enrollment.objects.filter(
        student=user,
        course_id=module.course_id,
        status=Enrollment.EnrollmentStatus.ACTIVE,
    ).exists():
        return module
    return None

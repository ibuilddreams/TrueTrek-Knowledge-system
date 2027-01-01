from rest_framework import generics
from rest_framework.parsers import FormParser, JSONParser, MultiPartParser

from common.pagination import Pagination
from common.response import error_response, success_response
from courses.services import is_course_instructor
from enrollments.models import Enrollment
from modules.models import Module
from progress.services import (
    get_module_lock_info,
    lesson_locks_for_courses,
    mark_lesson_complete,
    mark_lesson_video_watched,
)
from users.permissions import IsStudent

from .models import Lesson
from .permissions import IsCourseInstructorOrAdmin, IsEnrolledStudentOrAdmin
from .serializers import LessonOrderEntrySerializer, LessonSerializer, LessonWriteSerializer
from .services import (
    LessonReorderError,
    apply_student_lesson_locks,
    reorder_lessons,
)


class LessonListCreateView(generics.ListCreateAPIView):
    queryset = Lesson.objects.select_related("module", "module__course")
    pagination_class = Pagination
    parser_classes = [MultiPartParser, FormParser, JSONParser]

    def get_permissions(self):
        if self.request.method == "GET":
            return [IsEnrolledStudentOrAdmin()]
        return [IsCourseInstructorOrAdmin()]

    def get_queryset(self):
        queryset = super().get_queryset()
        module_id = self.request.query_params.get("module")
        if module_id:
            queryset = queryset.filter(module_id=module_id)
        course_id = self.request.query_params.get("course")
        if course_id:
            queryset = queryset.filter(module__course_id=course_id)

        user = self.request.user
        if self.request.method == "GET" and user.is_authenticated:
            if user.is_student:
                enrolled_course_ids = Enrollment.objects.filter(
                    student=user, status=Enrollment.EnrollmentStatus.ACTIVE
                ).values_list("course_id", flat=True)
                queryset = queryset.filter(module__course_id__in=enrolled_course_ids)
            elif user.is_teacher:
                queryset = queryset.filter(module__course__instructors__instructor=user)

        return queryset

    def get_serializer_class(self):
        if self.request.method == "POST":
            return LessonWriteSerializer
        return LessonSerializer

    def list(self, request, *args, **kwargs):
        lessons = self.filter_queryset(self.get_queryset())
        page = self.paginate_queryset(lessons)
        serializer = self.get_serializer(page, many=True, context={"request": request})
        rows = serializer.data
        if request.user.is_authenticated and request.user.is_student:
            # Sequential playback, enforced rather than drawn: a lesson this
            # student has not reached yet comes back with no video, no file
            # and no written content (`apply_student_lesson_locks`).
            rows = apply_student_lesson_locks(request.user, list(page), rows)
        paginated_data = self.paginator.get_paginated_response(rows).data
        return success_response(paginated_data, message="Lessons fetched successfully")

    def create(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        lesson = serializer.save()
        return success_response(
            LessonSerializer(lesson, context={"request": request}).data,
            message="Lesson created successfully",
            status_code=201,
        )


class LessonDetailView(generics.RetrieveUpdateDestroyAPIView):
    http_method_names = ["get", "patch", "delete", "head", "options"]
    queryset = Lesson.objects.select_related("module", "module__course")
    parser_classes = [MultiPartParser, FormParser, JSONParser]

    def get_permissions(self):
        if self.request.method == "GET":
            return [IsEnrolledStudentOrAdmin()]
        return [IsCourseInstructorOrAdmin()]

    def get_serializer_class(self):
        if self.request.method == "PATCH":
            return LessonWriteSerializer
        return LessonSerializer

    def retrieve(self, request, *args, **kwargs):
        try:
            lesson = self.get_queryset().get(pk=kwargs["pk"])
        except Lesson.DoesNotExist:
            return error_response(message="Lesson with the given id does not exist.", status_code=404)

        self.check_object_permissions(request, lesson)

        if request.user.is_student:
            lock_info = get_module_lock_info(request.user, lesson.module)
            if lock_info:
                return error_response(message=lock_info["reason"], status_code=403, data=lock_info)

            # And the lesson's own place in the sequence.
            lesson_lock = lesson_locks_for_courses(
                request.user, [lesson.module.course_id]
            ).get(lesson.id)
            if lesson_lock:
                return error_response(
                    message=lesson_lock["reason"], status_code=403, data=lesson_lock
                )

        serializer = self.get_serializer(lesson, context={"request": request})
        return success_response(serializer.data, message="Lesson fetched successfully")

    def update(self, request, *args, **kwargs):
        try:
            lesson = self.get_queryset().get(pk=kwargs["pk"])
        except Lesson.DoesNotExist:
            return error_response(message="Lesson with the given id does not exist.", status_code=404)

        self.check_object_permissions(request, lesson)

        partial = kwargs.pop("partial", False)
        serializer = self.get_serializer(lesson, data=request.data, partial=partial)
        serializer.is_valid(raise_exception=True)
        lesson = serializer.save()
        return success_response(
            LessonSerializer(lesson, context={"request": request}).data,
            message="Lesson updated successfully",
        )

    def destroy(self, request, *args, **kwargs):
        try:
            lesson = self.get_queryset().get(pk=kwargs["pk"])
        except Lesson.DoesNotExist:
            return error_response(message="Lesson with the given id does not exist.", status_code=404)

        self.check_object_permissions(request, lesson)

        lesson.delete()
        return success_response(None, message="Lesson deleted successfully")


class LessonOrderView(generics.GenericAPIView):
    http_method_names = ["patch", "head", "options"]
    serializer_class = LessonOrderEntrySerializer

    def get_permissions(self):
        return [IsCourseInstructorOrAdmin()]

    def patch(self, request, *args, **kwargs):
        module_id = kwargs["module_id"]
        try:
            module = Module.objects.select_related("course").get(pk=module_id)
        except Module.DoesNotExist:
            return error_response(message="Module with the given id does not exist.", status_code=404)

        if not (request.user.is_admin or is_course_instructor(request.user, module.course)):
            return error_response(
                message="You do not have permission to perform this action.",
                status_code=403,
            )

        serializer = self.get_serializer(data=request.data, many=True)
        serializer.is_valid(raise_exception=True)

        try:
            lessons = reorder_lessons(module_id, serializer.validated_data)
        except LessonReorderError as exc:
            return error_response(message=str(exc), status_code=400)

        return success_response(
            LessonSerializer(lessons, many=True, context={"request": request}).data,
            message="Lessons reordered successfully",
        )


class LessonVideoWatchedView(generics.GenericAPIView):
    """"I watched this to the end" — what opens the next lesson.

    Separate from marking a lesson complete, and deliberately so: completing
    is the student's own decision and moves the module's percentage, while
    this is a fact about what was played. The player reports it a few seconds
    before the video ends (`VIDEO_UNLOCK_SECONDS_BEFORE_END`), so the next
    lesson is already open by the time the current one finishes.

    Idempotent: the browser may report it again on a rewatch, and the stored
    timestamp stays the first one.
    """

    http_method_names = ["post", "head", "options"]
    permission_classes = [IsStudent]

    def post(self, request, pk):
        try:
            lesson = Lesson.objects.select_related("module", "module__course").get(pk=pk)
        except Lesson.DoesNotExist:
            return error_response(message="Lesson with the given id does not exist.", status_code=404)

        if not Enrollment.objects.filter(
            student=request.user,
            course_id=lesson.module.course_id,
            status=Enrollment.EnrollmentStatus.ACTIVE,
        ).exists():
            return error_response(message="You are not enrolled in this course.", status_code=403)

        lock_info = get_module_lock_info(request.user, lesson.module)
        if lock_info:
            return error_response(message=lock_info["reason"], status_code=403, data=lock_info)

        progress = mark_lesson_video_watched(request.user, lesson)
        return success_response(
            {
                "lesson_id": lesson.id,
                "video_watched": True,
                "video_watched_at": progress.video_watched_at,
            },
            message="Lesson video marked as watched",
        )


class LessonCompleteView(generics.GenericAPIView):
    http_method_names = ["post", "head", "options"]
    permission_classes = [IsStudent]

    def post(self, request, pk):
        try:
            lesson = Lesson.objects.select_related("module", "module__course").get(pk=pk)
        except Lesson.DoesNotExist:
            return error_response(message="Lesson with the given id does not exist.", status_code=404)

        if not Enrollment.objects.filter(
            student=request.user,
            course_id=lesson.module.course_id,
            status=Enrollment.EnrollmentStatus.ACTIVE,
        ).exists():
            return error_response(message="You are not enrolled in this course.", status_code=403)

        lock_info = get_module_lock_info(request.user, lesson.module)
        if lock_info:
            return error_response(message=lock_info["reason"], status_code=403, data=lock_info)

        lesson_progress = mark_lesson_complete(request.user, lesson)

        data = {
            "lesson_id": lesson.id,
            "is_completed": lesson_progress.is_completed,
            "completed_at": lesson_progress.completed_at,
        }
        return success_response(data, message="Lesson marked as completed")

from django.db.models import Count, Q
from rest_framework import filters, generics
from rest_framework.permissions import IsAuthenticated
from rest_framework.throttling import ScopedRateThrottle

from common.ai_content_suggestions import (
    SuggestionGenerationError,
    generate_description_suggestions,
    generate_title_suggestions,
)
from common.models import Status
from common.pagination import Pagination
from common.response import error_response, success_response
from courses.models import Course
from courses.services import is_course_instructor
from enrollments.models import Enrollment
from enrollments.services import can_view_student_in_course, get_visible_enrollments
from modules.models import Module
# Reached from the **view** layer only, never from `quizzes/services.py` —
# the same one-way edge `progress` is held to below, so `quizzes` stays
# unaware that proctoring exists and `exam_integrity` is free to import it.
from exam_integrity import services as exam_integrity
from progress.services import (
    assert_final_exam_allowed,
    assert_quiz_retake_allowed,
    get_final_exam_gate,
    get_module_lock_info,
    get_module_lock_map,
    get_quiz_retake_gate,
    reset_lessons_for_quiz_retry,
)
from users.permissions import IsStudent

from .ai_grading import grade_pending_short_answers, grade_short_answer_with_ai
from .models import Choice, Question, Quiz, QuizAnswer, QuizAttempt, QuizResult
from .permissions import IsCourseInstructorOrAdmin
from .serializers import (
    ChoiceSerializer,
    ChoiceWriteSerializer,
    QuestionOrderEntrySerializer,
    QuizDescriptionSuggestionRequestSerializer,
    QuestionSerializer,
    QuestionWriteSerializer,
    QuizAnswerGradeSerializer,
    QuizAttemptAutosaveSerializer,
    QuizAvailableSerializer,
    QuizOrderEntrySerializer,
    QuizPendingAnswerSerializer,
    QuizResultSerializer,
    QuizSerializer,
    QuizSubmitSerializer,
    QuizTitleSuggestionRequestSerializer,
    QuizWriteSerializer,
    StudentQuestionSerializer,
)
from .services import (
    InvalidAnswerError,
    QuestionReorderError,
    QuizAttemptError,
    QuizGradingError,
    QuizPublishError,
    QuizReorderError,
    QuizRegenerationError,
    autosave_quiz_attempt,
    finalize_stale_attempts,
    get_attempt_question_set,
    get_attempt_saved_answers,
    get_attempt_seconds_remaining,
    get_pending_grading_answers,
    get_quiz_attempt_detail,
    get_student_grades,
    get_student_quiz_attempts,
    get_student_quizzes,
    grade_quiz_answer,
    publish_quiz,
    reorder_questions,
    reorder_quizzes,
    start_quiz_attempt,
    submit_quiz_attempt,
)


class StudentQuizListView(generics.GenericAPIView):
    permission_classes = [IsStudent]

    def get(self, request):
        data = get_student_quizzes(request.user)

        # Task 18 — get_student_quizzes() itself never touches progress.services
        # (quizzes/services.py intentionally never imports from progress, same
        # rule progress.services.get_module_lock_map's own module respects in
        # reverse), so the lock is annotated here at the view layer instead —
        # same pattern as StartQuizAttemptView/AssignmentSubmitView. Computed
        # once per course, not once per quiz, to avoid recomputing the same
        # course's lock map for every quiz in it.
        course_ids = {row["course"]["id"] for row in data if row["course"]["id"]}
        courses_by_id = Course.objects.in_bulk(course_ids)
        lock_map_by_course = {
            course_id: get_module_lock_map(request.user, course)
            for course_id, course in courses_by_id.items()
        }
        quizzes_by_id = Quiz.objects.in_bulk([row["id"] for row in data])
        for row in data:
            module = row.get("module")
            lock_map = lock_map_by_course.get(row["course"]["id"], {})
            lock_info = lock_map.get(module["id"]) if module else None
            row["is_locked"] = lock_info is not None
            row["lock_info"] = lock_info
            quiz = quizzes_by_id.get(row["id"])
            row["retake_gate"] = (
                get_quiz_retake_gate(request.user, quiz) if quiz is not None else None
            )
            # None for every row but the course's final exam, which is at most
            # one per course — so this costs one course-wide read per enrolled
            # course, the same shape as the lock map above.
            row["final_exam_gate"] = (
                get_final_exam_gate(request.user, quiz) if quiz is not None else None
            )

        return success_response(data, message="Student quizzes fetched successfully")


class StudentGradesView(generics.GenericAPIView):
    permission_classes = [IsStudent]

    def get(self, request):
        data = get_student_grades(request.user)
        return success_response(data, message="Student grades fetched successfully")


class StudentQuizAttemptsListView(generics.GenericAPIView):
    """Full attempt history for the authenticated student, across every enrolled course."""

    permission_classes = [IsStudent]

    def get(self, request):
        data = get_student_quiz_attempts(request.user)
        return success_response(data, message="Student quiz attempts fetched successfully")


def _scope_quiz_queryset_for_reads(queryset, user):
    if user.is_admin:
        return queryset
    if user.is_teacher:
        return queryset.filter(
            Q(course__status=Status.PUBLISHED) | Q(course__instructors__instructor=user)
        ).distinct()
    return queryset.filter(course__status=Status.PUBLISHED)


class QuizListCreateView(generics.ListCreateAPIView):
    queryset = Quiz.objects.select_related("course", "module")
    pagination_class = Pagination
    filter_backends = [filters.SearchFilter, filters.OrderingFilter]
    search_fields = ["title", "description"]
    ordering_fields = ["title", "created_at", "order", "passing_score"]
    ordering = ["module", "order"]

    def get_permissions(self):
        if self.request.method == "POST":
            return [IsCourseInstructorOrAdmin()]
        return [IsAuthenticated()]

    def get_queryset(self):
        queryset = super().get_queryset()
        course_id = self.request.query_params.get("course")
        if course_id:
            queryset = queryset.filter(course_id=course_id)
        module_id = self.request.query_params.get("module")
        if module_id:
            queryset = queryset.filter(module_id=module_id)
        # `?final_exam=true` is how the course-content screens find the one
        # final exam of a course without paging through its module quizzes.
        final_exam_param = self.request.query_params.get("final_exam")
        if final_exam_param is not None:
            queryset = queryset.filter(
                is_final_exam=final_exam_param.lower() in ("1", "true", "yes")
            )
        status_param = self.request.query_params.get("status")
        if status_param:
            queryset = queryset.filter(status=status_param)

        if self.request.method == "GET":
            queryset = _scope_quiz_queryset_for_reads(queryset, self.request.user)

        return queryset

    def get_serializer_class(self):
        if self.request.method == "POST":
            return QuizWriteSerializer
        return QuizSerializer

    def list(self, request, *args, **kwargs):
        quizzes = self.filter_queryset(self.get_queryset())
        page = self.paginate_queryset(quizzes)
        serializer = self.get_serializer(page, many=True)
        paginated_data = self.paginator.get_paginated_response(serializer.data).data
        return success_response(paginated_data, message="Quizzes fetched successfully")

    def create(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        quiz = serializer.save()
        return success_response(
            QuizSerializer(quiz).data, message="Quiz created successfully", status_code=201
        )


class QuizDetailView(generics.RetrieveUpdateDestroyAPIView):
    http_method_names = ["get", "patch", "delete", "head", "options"]
    queryset = Quiz.objects.select_related("course", "module")

    def get_permissions(self):
        if self.request.method == "GET":
            return [IsAuthenticated()]
        return [IsCourseInstructorOrAdmin()]

    def get_queryset(self):
        queryset = super().get_queryset()
        if self.request.method == "GET":
            queryset = _scope_quiz_queryset_for_reads(queryset, self.request.user)
        return queryset

    def get_serializer_class(self):
        if self.request.method == "PATCH":
            return QuizWriteSerializer
        return QuizSerializer

    def retrieve(self, request, *args, **kwargs):
        try:
            quiz = self.get_queryset().get(pk=kwargs["pk"])
        except Quiz.DoesNotExist:
            return error_response(message="Quiz with the given id does not exist.", status_code=404)

        serializer = self.get_serializer(quiz)
        return success_response(serializer.data, message="Quiz fetched successfully")

    def update(self, request, *args, **kwargs):
        try:
            quiz = self.get_queryset().get(pk=kwargs["pk"])
        except Quiz.DoesNotExist:
            return error_response(message="Quiz with the given id does not exist.", status_code=404)

        self.check_object_permissions(request, quiz)

        partial = kwargs.pop("partial", False)
        serializer = self.get_serializer(quiz, data=request.data, partial=partial)
        serializer.is_valid(raise_exception=True)
        quiz = serializer.save()
        return success_response(QuizSerializer(quiz).data, message="Quiz updated successfully")

    def destroy(self, request, *args, **kwargs):
        try:
            quiz = self.get_queryset().get(pk=kwargs["pk"])
        except Quiz.DoesNotExist:
            return error_response(message="Quiz with the given id does not exist.", status_code=404)

        self.check_object_permissions(request, quiz)

        quiz.delete()
        return success_response(None, message="Quiz deleted successfully")


class QuizPublishView(generics.GenericAPIView):
    queryset = Quiz.objects.select_related("course")
    permission_classes = [IsAuthenticated]

    def post(self, request, pk):
        try:
            quiz = self.get_queryset().get(pk=pk)
        except Quiz.DoesNotExist:
            return error_response(message="Quiz with the given id does not exist.", status_code=404)

        if not (request.user.is_admin or is_course_instructor(request.user, quiz.course)):
            return error_response(
                message="You do not have permission to perform this action.", status_code=403
            )

        try:
            quiz = publish_quiz(quiz)
        except QuizPublishError as exc:
            return error_response(message=str(exc), status_code=400)

        return success_response(QuizSerializer(quiz).data, message="Quiz published successfully")


class QuestionListCreateView(generics.ListCreateAPIView):
    def get_permissions(self):
        return [IsCourseInstructorOrAdmin()]

    def get_queryset(self):
        # Only the template question set is ever authored/managed here — attempt-scoped
        # (AI-regenerated retry) questions belong to one student's one attempt and are
        # never shown or editable through this teacher/admin "Manage Questions" view.
        queryset = Question.objects.filter(
            quiz_id=self.kwargs["quiz_id"], attempt__isnull=True
        ).prefetch_related("choices")
        user = self.request.user
        if self.request.method == "GET" and user.is_teacher and not user.is_admin:
            queryset = queryset.filter(quiz__course__instructors__instructor=user)
        return queryset

    def get_serializer_class(self):
        if self.request.method == "POST":
            return QuestionWriteSerializer
        return QuestionSerializer

    def list(self, request, *args, **kwargs):
        if not Quiz.objects.filter(pk=kwargs["quiz_id"]).exists():
            return error_response(message="Quiz with the given id does not exist.", status_code=404)

        questions = self.filter_queryset(self.get_queryset())
        serializer = self.get_serializer(questions, many=True)
        return success_response(serializer.data, message="Questions fetched successfully")

    def create(self, request, *args, **kwargs):
        try:
            quiz = Quiz.objects.get(pk=kwargs["quiz_id"])
        except Quiz.DoesNotExist:
            return error_response(message="Quiz with the given id does not exist.", status_code=404)

        # A final exam holds no questions of its own: every sitting is sampled
        # from the course's module quizzes (quizzes/final_exam.py). One written
        # here would be a template question nothing ever serves, so it is
        # refused where it is asked for rather than silently ignored.
        if quiz.is_final_exam:
            return error_response(
                message=(
                    "A final exam draws its questions from this course's module quizzes "
                    "— add the question to one of those instead."
                ),
                status_code=400,
            )

        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        question = serializer.save(quiz=quiz)
        return success_response(
            QuestionSerializer(question).data,
            message="Question created successfully",
            status_code=201,
        )


class QuestionDetailView(generics.RetrieveUpdateDestroyAPIView):
    http_method_names = ["get", "patch", "delete", "head", "options"]
    queryset = Question.objects.select_related("quiz__course").prefetch_related("choices")

    def get_permissions(self):
        return [IsCourseInstructorOrAdmin()]

    def get_serializer_class(self):
        if self.request.method == "PATCH":
            return QuestionWriteSerializer
        return QuestionSerializer

    def retrieve(self, request, *args, **kwargs):
        try:
            question = self.get_queryset().get(pk=kwargs["pk"])
        except Question.DoesNotExist:
            return error_response(message="Question with the given id does not exist.", status_code=404)

        self.check_object_permissions(request, question)

        serializer = self.get_serializer(question)
        return success_response(serializer.data, message="Question fetched successfully")

    def update(self, request, *args, **kwargs):
        try:
            question = self.get_queryset().get(pk=kwargs["pk"])
        except Question.DoesNotExist:
            return error_response(message="Question with the given id does not exist.", status_code=404)

        self.check_object_permissions(request, question)

        if question.attempt_id is not None:
            return error_response(
                message="This question belongs to a specific student attempt and cannot be edited.",
                status_code=400,
            )

        partial = kwargs.pop("partial", False)
        serializer = self.get_serializer(question, data=request.data, partial=partial)
        serializer.is_valid(raise_exception=True)
        question = serializer.save()
        return success_response(QuestionSerializer(question).data, message="Question updated successfully")

    def destroy(self, request, *args, **kwargs):
        try:
            question = self.get_queryset().get(pk=kwargs["pk"])
        except Question.DoesNotExist:
            return error_response(message="Question with the given id does not exist.", status_code=404)

        self.check_object_permissions(request, question)

        if question.attempt_id is not None:
            return error_response(
                message="This question belongs to a specific student attempt and cannot be deleted.",
                status_code=400,
            )

        question.delete()
        return success_response(None, message="Question deleted successfully")


class QuestionOrderView(generics.GenericAPIView):
    http_method_names = ["patch", "head", "options"]
    serializer_class = QuestionOrderEntrySerializer

    def get_permissions(self):
        return [IsCourseInstructorOrAdmin()]

    def patch(self, request, *args, **kwargs):
        quiz_id = kwargs["quiz_id"]
        try:
            quiz = Quiz.objects.select_related("course").get(pk=quiz_id)
        except Quiz.DoesNotExist:
            return error_response(message="Quiz with the given id does not exist.", status_code=404)

        if not (request.user.is_admin or is_course_instructor(request.user, quiz.course)):
            return error_response(
                message="You do not have permission to perform this action.",
                status_code=403,
            )

        serializer = self.get_serializer(data=request.data, many=True)
        serializer.is_valid(raise_exception=True)

        try:
            questions = reorder_questions(quiz_id, serializer.validated_data)
        except QuestionReorderError as exc:
            return error_response(message=str(exc), status_code=400)

        return success_response(
            QuestionSerializer(questions, many=True).data,
            message="Questions reordered successfully",
        )


class ChoiceListCreateView(generics.ListCreateAPIView):
    def get_permissions(self):
        return [IsCourseInstructorOrAdmin()]

    def get_queryset(self):
        queryset = Choice.objects.filter(question_id=self.kwargs["question_id"])
        user = self.request.user
        if self.request.method == "GET" and user.is_teacher and not user.is_admin:
            queryset = queryset.filter(question__quiz__course__instructors__instructor=user)
        return queryset

    def get_serializer_class(self):
        if self.request.method == "POST":
            return ChoiceWriteSerializer
        return ChoiceSerializer

    def list(self, request, *args, **kwargs):
        if not Question.objects.filter(pk=kwargs["question_id"]).exists():
            return error_response(
                message="Question with the given id does not exist.", status_code=404
            )

        choices = self.filter_queryset(self.get_queryset())
        serializer = self.get_serializer(choices, many=True)
        return success_response(serializer.data, message="Choices fetched successfully")

    def create(self, request, *args, **kwargs):
        try:
            question = Question.objects.get(pk=kwargs["question_id"])
        except Question.DoesNotExist:
            return error_response(
                message="Question with the given id does not exist.", status_code=404
            )

        if question.attempt_id is not None:
            return error_response(
                message="This question belongs to a specific student attempt and cannot be edited.",
                status_code=400,
            )

        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        choice = serializer.save(question=question)
        return success_response(
            ChoiceSerializer(choice).data, message="Choice created successfully", status_code=201
        )


class ChoiceDetailView(generics.RetrieveUpdateDestroyAPIView):
    http_method_names = ["get", "patch", "delete", "head", "options"]
    queryset = Choice.objects.select_related("question__quiz__course")

    def get_permissions(self):
        return [IsCourseInstructorOrAdmin()]

    def get_serializer_class(self):
        if self.request.method == "PATCH":
            return ChoiceWriteSerializer
        return ChoiceSerializer

    def retrieve(self, request, *args, **kwargs):
        try:
            choice = self.get_queryset().get(pk=kwargs["pk"])
        except Choice.DoesNotExist:
            return error_response(message="Choice with the given id does not exist.", status_code=404)

        self.check_object_permissions(request, choice)

        serializer = self.get_serializer(choice)
        return success_response(serializer.data, message="Choice fetched successfully")

    def update(self, request, *args, **kwargs):
        try:
            choice = self.get_queryset().get(pk=kwargs["pk"])
        except Choice.DoesNotExist:
            return error_response(message="Choice with the given id does not exist.", status_code=404)

        self.check_object_permissions(request, choice)

        if choice.question.attempt_id is not None:
            return error_response(
                message="This choice belongs to a specific student attempt and cannot be edited.",
                status_code=400,
            )

        partial = kwargs.pop("partial", False)
        serializer = self.get_serializer(choice, data=request.data, partial=partial)
        serializer.is_valid(raise_exception=True)
        choice = serializer.save()
        return success_response(ChoiceSerializer(choice).data, message="Choice updated successfully")

    def destroy(self, request, *args, **kwargs):
        try:
            choice = self.get_queryset().get(pk=kwargs["pk"])
        except Choice.DoesNotExist:
            return error_response(message="Choice with the given id does not exist.", status_code=404)

        self.check_object_permissions(request, choice)

        if choice.question.attempt_id is not None:
            return error_response(
                message="This choice belongs to a specific student attempt and cannot be deleted.",
                status_code=400,
            )

        choice.delete()
        return success_response(None, message="Choice deleted successfully")


class AvailableQuizzesView(generics.GenericAPIView):
    permission_classes = [IsStudent]

    def get(self, request, course_id):
        if not Enrollment.objects.filter(
            student=request.user, course_id=course_id, status=Enrollment.EnrollmentStatus.ACTIVE
        ).exists():
            return error_response(message="You are not enrolled in this course.", status_code=403)

        quizzes = Quiz.objects.filter(course_id=course_id, status=Status.PUBLISHED).annotate(
            question_count=Count("questions", filter=Q(questions__attempt__isnull=True))
        )
        serializer = QuizAvailableSerializer(quizzes, many=True)
        return success_response(serializer.data, message="Available quizzes fetched successfully")


class StartQuizAttemptView(generics.GenericAPIView):
    """Attempts are unlimited. The first attempt serves the quiz's template
    question set; every attempt after that generates a fresh AI question set
    (quizzes.ai_generation) — a new trust boundary (a student, not just an
    admin, can trigger a paid AI call), so a would-be-regenerating request is
    throttled separately below."""

    permission_classes = [IsStudent]

    def post(self, request, quiz_id):
        try:
            quiz = Quiz.objects.select_related("course", "module").get(pk=quiz_id)
        except Quiz.DoesNotExist:
            return error_response(message="Quiz with the given id does not exist.", status_code=404)

        if not Enrollment.objects.filter(
            student=request.user, course_id=quiz.course_id, status=Enrollment.EnrollmentStatus.ACTIVE
        ).exists():
            return error_response(message="You are not enrolled in this course.", status_code=403)

        # Task 18 — a module beyond a repeatedly-failed quiz is locked, but
        # the blocking quiz itself never is (the student must be able to
        # keep retrying it — see progress.services.get_module_lock_map).
        if quiz.module_id:
            lock_info = get_module_lock_info(request.user, quiz.module)
            if lock_info:
                return error_response(message=lock_info["reason"], status_code=403, data=lock_info)

        # Resume an in-progress attempt without the lesson-redo gate — that
        # gate only blocks *new* attempts after a fail.
        has_in_progress = QuizAttempt.objects.filter(
            student=request.user,
            quiz=quiz,
            status=QuizAttempt.AttemptStatus.IN_PROGRESS,
        ).exists()
        if not has_in_progress:
            # A final exam is sat after the course, so it opens only once every
            # module is finished. Asked before the retake gate because it is the
            # more fundamental of the two and the more useful thing to be told:
            # somebody who has not finished the modules has no attempts to have
            # used up. A no-op for every other quiz.
            try:
                assert_final_exam_allowed(request.user, quiz)
            except ValueError as exc:
                return error_response(
                    message=str(exc),
                    status_code=403,
                    data={"final_exam_gate": get_final_exam_gate(request.user, quiz)},
                )

            # A supervised paper nobody has agreed to is refused here,
            # beside the other two gates and for the same reason they are
            # here rather than in `services`: it answers a question about
            # the person, not about the quiz. The conditions travel back
            # with the refusal so the screen can say which half is missing
            # without a second request.
            try:
                exam_integrity.assert_exam_allowed(request.user, quiz)
            except exam_integrity.ExamIntegrityError as exc:
                return error_response(
                    message=str(exc),
                    status_code=403,
                    data={
                        "integrity_gate": exam_integrity.consent_state(
                            request.user, exam_integrity.policy_for(quiz)
                        )
                    },
                )

            try:
                assert_quiz_retake_allowed(request.user, quiz)
            except ValueError as exc:
                gate = get_quiz_retake_gate(request.user, quiz)
                return error_response(
                    message=str(exc),
                    status_code=403,
                    data={"retake_gate": gate},
                )

        # A request that will call generate_quiz_questions() (any attempt after the
        # first, when there's no attempt already IN_PROGRESS to resume) is a paid AI
        # call — throttle it separately from ordinary attempt starts/resumes. DRF's
        # declarative throttle_classes can't apply conditionally per-branch, hence the
        # manual check. Best-effort like every other ScopedRateThrottle use in this
        # codebase: a stale IN_PROGRESS attempt not yet lazily expired (finalized just
        # below, inside start_quiz_attempt) can under-count here — acceptable, matches
        # the "burst protection, not an authoritative cap" precedent elsewhere.
        # A final exam never calls a provider — a retake re-samples the course's
        # module quizzes — so it is not throttled as a paid call.
        will_regenerate = not quiz.is_final_exam and QuizAttempt.objects.filter(
            student=request.user, quiz=quiz
        ).exclude(status=QuizAttempt.AttemptStatus.IN_PROGRESS).exists()
        if will_regenerate:
            # ScopedRateThrottle.allow_request() reads its scope off *view.throttle_scope*
            # (getattr(view, self.scope_attr, None)) — it ignores any .scope set directly
            # on the throttle instance beforehand and silently allows every request if the
            # view has no throttle_scope attribute. Set it on `self` (this view instance)
            # right before the check, exactly for this one manual, conditional call.
            self.throttle_scope = "ai-quiz-regeneration"
            throttle = ScopedRateThrottle()
            if not throttle.allow_request(request, self):
                return error_response(
                    message="Too many attempt requests — please wait a bit before trying again.",
                    status_code=429,
                )

        try:
            attempt, is_new = start_quiz_attempt(request.user, quiz)
        except QuizAttemptError as exc:
            return error_response(message=str(exc), status_code=403)
        except QuizRegenerationError:
            return error_response(
                message="We couldn't generate a fresh question set right now — please try again in a moment.",
                status_code=503,
            )

        # The attempt's own order, not the quiz's authored one — and the same
        # call the resume path and the review screens make, so a refresh
        # mid-quiz re-serves the paper exactly as it was first dealt.
        questions = get_attempt_question_set(attempt)
        # None for an ordinary quiz, so this is called unconditionally — the
        # shape `get_final_exam_gate` uses. Idempotent, because resuming is
        # the ordinary way back into an attempt.
        exam_session = exam_integrity.open_exam_session(attempt)
        policy = exam_integrity.policy_for(quiz)
        data = {
            "attempt_id": attempt.id,
            "attempt_number": attempt.attempt_number,
            "resumed": not is_new,
            "seconds_remaining": get_attempt_seconds_remaining(attempt),
            "saved_answers": [] if is_new else get_attempt_saved_answers(attempt),
            "quiz": {
                "id": quiz.id,
                "title": quiz.title,
                "time_limit_minutes": quiz.time_limit_minutes,
                "short_answer_grading_mode": quiz.short_answer_grading_mode,
                "is_final_exam": quiz.is_final_exam,
            },
            "questions": StudentQuestionSerializer(questions, many=True).data,
            # Everything the browser needs to lock the room down, in the
            # response that opened it: a second request would leave the
            # first seconds of a supervised paper unsupervised.
            "integrity": (
                {
                    "session_id": exam_session.id,
                    "policy": exam_integrity.policy_payload(policy),
                    "capture": exam_integrity.exam_capture_config(policy),
                    "violation_count": exam_session.violation_count,
                    "acknowledged": bool(exam_session.student_acknowledged_at),
                }
                if exam_session
                else None
            ),
        }
        message = "Quiz attempt started" if is_new else "Resuming your in-progress attempt"
        return success_response(data, message=message, status_code=201 if is_new else 200)


class QuizAttemptAutosaveView(generics.GenericAPIView):
    """Periodic/background save of in-progress answers, so a refresh, dropped connection,
    or abandoned tab doesn't lose the student's work or leave the attempt's true state
    ambiguous to teachers/admins."""

    permission_classes = [IsStudent]
    serializer_class = QuizAttemptAutosaveSerializer

    def post(self, request, attempt_id):
        try:
            attempt = QuizAttempt.objects.select_related("quiz").get(
                pk=attempt_id, student=request.user
            )
        except QuizAttempt.DoesNotExist:
            return error_response(
                message="Quiz attempt with the given id does not exist.", status_code=404
            )

        finalize_stale_attempts([attempt])
        if attempt.status != QuizAttempt.AttemptStatus.IN_PROGRESS:
            return error_response(
                message="This quiz attempt is no longer in progress.", status_code=400
            )

        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        try:
            autosave_quiz_attempt(attempt, serializer.validated_data["answers"])
        except InvalidAnswerError as exc:
            return error_response(message=str(exc), status_code=400)

        return success_response(
            {"seconds_remaining": get_attempt_seconds_remaining(attempt)},
            message="Progress saved",
        )


class SubmitQuizAttemptView(generics.GenericAPIView):
    permission_classes = [IsStudent]
    serializer_class = QuizSubmitSerializer

    def post(self, request, attempt_id):
        try:
            attempt = QuizAttempt.objects.select_related("quiz").get(
                pk=attempt_id, student=request.user
            )
        except QuizAttempt.DoesNotExist:
            return error_response(
                message="Quiz attempt with the given id does not exist.", status_code=404
            )

        finalize_stale_attempts([attempt])
        if attempt.ended_at is not None:
            if attempt.status == QuizAttempt.AttemptStatus.EXPIRED:
                message = "This quiz attempt already ended after its time limit expired."
            elif attempt.status == QuizAttempt.AttemptStatus.ABANDONED:
                message = "This quiz attempt was marked abandoned due to inactivity."
            else:
                message = "This quiz attempt has already been submitted."
            return error_response(message=message, status_code=400)

        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        try:
            result = submit_quiz_attempt(attempt, serializer.validated_data["answers"])
        except InvalidAnswerError as exc:
            return error_response(message=str(exc), status_code=400)

        # Deterministic MCQ/TRUE_FALSE grading above is already final. Only
        # SHORT_ANSWER answers can still be PENDING_GRADING at this point —
        # AI-grade them now (if this quiz opted in) so the response already
        # reflects the final result, same "commit first, then AI-evaluate"
        # ordering as assignments: the attempt/answers are already saved
        # regardless of what happens next.
        if attempt.quiz.short_answer_grading_mode == Quiz.ShortAnswerGradingMode.AI:
            grade_pending_short_answers(attempt)
            # `attempt.result` (the reverse o2o descriptor) would return a
            # stale cached value here — the same gotcha documented on
            # auto_finalize_attempt above: grading each answer touches its
            # own separately-fetched `answer.attempt` instance, not this
            # `attempt` object, so Django's per-instance cache on THIS
            # `attempt` object was never invalidated. Re-fetch explicitly.
            result = QuizResult.objects.get(attempt=attempt)

        # After the 3rd attempt in a cycle (1 + 2 Retakes) without a pass:
        # clear the previous lesson video so the next attempt waits on a
        # verified rewatch.
        if not result.is_passed:
            gate = get_quiz_retake_gate(request.user, attempt.quiz)
            if gate["attempts_in_cycle"] >= gate["max_attempts"]:
                reset_lessons_for_quiz_retry(request.user, attempt.quiz)

        # Safe for any attempt — a no-op when the quiz was never
        # supervised — so the submit path does not have to ask.
        exam_integrity.finalize_sessions_for_attempt(attempt.id)

        payload = QuizResultSerializer(
            result, context={"request": request, "retake_student": request.user}
        ).data
        return success_response(payload, message="Quiz submitted successfully")


class QuizAttemptResultView(generics.GenericAPIView):
    permission_classes = [IsStudent]

    def get(self, request, attempt_id):
        try:
            result = QuizResult.objects.select_related("attempt", "attempt__quiz").get(
                attempt_id=attempt_id, attempt__student=request.user
            )
        except QuizResult.DoesNotExist:
            return error_response(
                message="Result not found for this attempt.", status_code=404
            )

        return success_response(
            QuizResultSerializer(
                result, context={"request": request, "retake_student": request.user}
            ).data,
            message="Quiz result fetched successfully",
        )


class QuizPendingGradingView(generics.ListAPIView):
    serializer_class = QuizPendingAnswerSerializer
    pagination_class = Pagination
    permission_classes = [IsCourseInstructorOrAdmin]

    def get_queryset(self):
        teacher = None if self.request.user.is_admin else self.request.user
        return get_pending_grading_answers(self.quiz, teacher=teacher)

    def list(self, request, *args, **kwargs):
        try:
            self.quiz = Quiz.objects.select_related("course").get(pk=kwargs["quiz_id"])
        except Quiz.DoesNotExist:
            return error_response(message="Quiz with the given id does not exist.", status_code=404)

        self.check_object_permissions(request, self.quiz)

        answers = self.filter_queryset(self.get_queryset())
        page = self.paginate_queryset(answers)
        serializer = self.get_serializer(page, many=True)
        paginated_data = self.paginator.get_paginated_response(serializer.data).data
        return success_response(paginated_data, message="Pending grading answers fetched successfully")


class QuizAnswerGradeView(generics.GenericAPIView):
    serializer_class = QuizAnswerGradeSerializer
    permission_classes = [IsAuthenticated]

    def post(self, request, pk):
        try:
            answer = QuizAnswer.objects.select_related(
                "attempt", "attempt__quiz__course", "question"
            ).get(pk=pk)
        except QuizAnswer.DoesNotExist:
            return error_response(message="Answer with the given id does not exist.", status_code=404)

        if not (
            request.user.is_admin or is_course_instructor(request.user, answer.attempt.quiz.course)
        ):
            return error_response(
                message="You do not have permission to perform this action.", status_code=403
            )

        if not request.user.is_admin and not can_view_student_in_course(
            request.user, answer.attempt.student_id, answer.attempt.quiz.course
        ):
            return error_response(
                message="You do not have permission to perform this action.", status_code=403
            )

        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        try:
            result = grade_quiz_answer(
                answer,
                serializer.validated_data["marks_awarded"],
                serializer.validated_data.get("feedback", ""),
            )
        except QuizGradingError as exc:
            return error_response(message=str(exc), status_code=400)

        return success_response(QuizResultSerializer(result).data, message="Answer graded successfully")


class QuizAnswerAIRetryView(generics.GenericAPIView):
    """Re-runs AI grading for one still-PENDING_GRADING short answer on an
    AI-mode quiz — the teacher/admin-facing counterpart to
    AssignmentAIReviewRetryView, for the same "the AI was unavailable, just
    try again" case. Manual grading (QuizAnswerGradeView) always remains
    available as the fallback if AI grading keeps failing."""

    permission_classes = [IsAuthenticated]
    throttle_classes = [ScopedRateThrottle]
    throttle_scope = "ai-grading"

    def post(self, request, pk):
        try:
            answer = QuizAnswer.objects.select_related(
                "attempt", "attempt__quiz__course", "question"
            ).get(pk=pk)
        except QuizAnswer.DoesNotExist:
            return error_response(message="Answer with the given id does not exist.", status_code=404)

        if not (
            request.user.is_admin or is_course_instructor(request.user, answer.attempt.quiz.course)
        ):
            return error_response(
                message="You do not have permission to perform this action.", status_code=403
            )

        if answer.attempt.quiz.short_answer_grading_mode != Quiz.ShortAnswerGradingMode.AI:
            return error_response(
                message="This quiz is not configured for AI grading.", status_code=400
            )

        if answer.question.question_type != Question.QuestionType.SHORT_ANSWER:
            return error_response(message="This answer is not a short answer.", status_code=400)

        if answer.grading_status != QuizAnswer.GradingStatus.PENDING_GRADING:
            return error_response(
                message="This answer has already been graded.", status_code=400
            )

        grade_short_answer_with_ai(answer)
        answer.refresh_from_db()

        if answer.grading_status == QuizAnswer.GradingStatus.PENDING_GRADING:
            return error_response(
                message="The AI grading is taking longer than expected or is temporarily "
                "unavailable. Please try again shortly, or grade this answer manually.",
                status_code=503,
            )

        result = QuizResult.objects.get(attempt=answer.attempt)
        return success_response(QuizResultSerializer(result).data, message="Answer graded successfully")


class QuizOrderView(generics.GenericAPIView):
    http_method_names = ["patch", "head", "options"]
    serializer_class = QuizOrderEntrySerializer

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
            quizzes = reorder_quizzes(module_id, serializer.validated_data)
        except QuizReorderError as exc:
            return error_response(message=str(exc), status_code=400)

        return success_response(
            QuizSerializer(quizzes, many=True).data,
            message="Quizzes reordered successfully",
        )


class QuizTitleSuggestionsView(generics.GenericAPIView):
    """AI title suggestions for the Add Quiz modal — fired as the teacher/admin types a title,
    grounded in the target module's course/lesson content. See
    common/ai_content_suggestions.py."""

    http_method_names = ["post", "head", "options"]
    serializer_class = QuizTitleSuggestionRequestSerializer
    throttle_classes = [ScopedRateThrottle]
    throttle_scope = "ai-content-suggestions"

    def get_permissions(self):
        return [IsCourseInstructorOrAdmin()]

    def post(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        try:
            module = Module.objects.select_related("course").get(
                pk=serializer.validated_data["module"]
            )
        except Module.DoesNotExist:
            return error_response(message="Module with the given id does not exist.", status_code=404)

        try:
            suggestions = generate_title_suggestions(
                module, "quiz", serializer.validated_data["draft_title"]
            )
        except SuggestionGenerationError as exc:
            return error_response(message=str(exc), status_code=502)

        return success_response(
            {"suggestions": suggestions}, message="Title suggestions generated successfully"
        )


class QuizDescriptionSuggestionsView(generics.GenericAPIView):
    """AI description suggestions for the Add Quiz modal — fired as the teacher/admin types a
    description, grounded in the target module's course/lesson content and whatever title has
    been chosen so far. See common/ai_content_suggestions.py."""

    http_method_names = ["post", "head", "options"]
    serializer_class = QuizDescriptionSuggestionRequestSerializer
    throttle_classes = [ScopedRateThrottle]
    throttle_scope = "ai-content-suggestions"

    def get_permissions(self):
        return [IsCourseInstructorOrAdmin()]

    def post(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        try:
            module = Module.objects.select_related("course").get(
                pk=serializer.validated_data["module"]
            )
        except Module.DoesNotExist:
            return error_response(message="Module with the given id does not exist.", status_code=404)

        try:
            suggestions = generate_description_suggestions(
                module,
                "quiz",
                serializer.validated_data["title"],
                serializer.validated_data["draft_description"],
            )
        except SuggestionGenerationError as exc:
            return error_response(message=str(exc), status_code=502)

        return success_response(
            {"suggestions": suggestions}, message="Description suggestions generated successfully"
        )


class QuizCourseProgressListView(generics.GenericAPIView):
    """Teacher/admin-facing quiz-results dashboard for one course."""

    permission_classes = [IsAuthenticated]
    pagination_class = Pagination

    def get(self, request, course_id):
        try:
            course = Course.objects.get(pk=course_id)
        except Course.DoesNotExist:
            return error_response(message="Course with the given id does not exist.", status_code=404)

        if not (request.user.is_admin or is_course_instructor(request.user, course)):
            return error_response(
                message="You do not have permission to perform this action.", status_code=403
            )

        quizzes = Quiz.objects.filter(course=course, status=Status.PUBLISHED)
        quiz_id = request.query_params.get("quiz")
        if quiz_id:
            quizzes = quizzes.filter(id=quiz_id)
        quizzes = list(quizzes.order_by("module", "order"))
        quiz_ids = [quiz.id for quiz in quizzes]
        quiz_by_id = {quiz.id: quiz for quiz in quizzes}

        enrollments = get_visible_enrollments(course, request.user).select_related("student")
        student_id = request.query_params.get("student")
        if student_id:
            enrollments = enrollments.filter(student_id=student_id)
        enrollments = list(enrollments)
        student_ids = [enrollment.student_id for enrollment in enrollments]

        attempts = list(
            QuizAttempt.objects.filter(quiz_id__in=quiz_ids, student_id__in=student_ids)
            .select_related("result")
            .order_by("-started_at")
        )
        for attempt in attempts:
            attempt.quiz = quiz_by_id[attempt.quiz_id]
        finalize_stale_attempts(attempts)

        latest_attempt_map = {}
        attempts_count_map = {}
        for attempt in attempts:
            key = (attempt.quiz_id, attempt.student_id)
            attempts_count_map[key] = attempts_count_map.get(key, 0) + 1
            if key not in latest_attempt_map:
                latest_attempt_map[key] = attempt

        all_rows = []
        for quiz in quizzes:
            for enrollment in enrollments:
                key = (quiz.id, enrollment.student_id)
                latest = latest_attempt_map.get(key)
                result = getattr(latest, "result", None) if latest else None

                if latest is None:
                    effective_status = "NOT_ATTEMPTED"
                elif latest.status == QuizAttempt.AttemptStatus.IN_PROGRESS:
                    effective_status = "IN_PROGRESS"
                elif latest.status == QuizAttempt.AttemptStatus.EXPIRED:
                    effective_status = "EXPIRED"
                elif latest.status == QuizAttempt.AttemptStatus.ABANDONED:
                    effective_status = "ABANDONED"
                elif result.is_passed:
                    effective_status = "PASSED"
                else:
                    effective_status = "FAILED"

                time_taken_seconds = None
                if latest and latest.ended_at:
                    time_taken_seconds = int((latest.ended_at - latest.started_at).total_seconds())

                all_rows.append(
                    {
                        "quiz": {
                            "id": quiz.id,
                            "title": quiz.title,
                            "passing_score": quiz.passing_score,
                        },
                        "student": {
                            "id": enrollment.student_id,
                            "name": enrollment.student.name,
                            "email": enrollment.student.email,
                        },
                        "status": effective_status,
                        "attempts_count": attempts_count_map.get(key, 0),
                        "score": float(result.score) if result else None,
                        "percentage": float(result.percentage) if result else None,
                        "is_passed": result.is_passed if result else None,
                        "submitted_at": latest.ended_at if latest else None,
                        "time_taken_seconds": time_taken_seconds,
                    }
                )

        # PASSED/FAILED means the attempt actually reached submission; EXPIRED/ABANDONED
        # attempts get a QuizResult too (so their partial score is visible per-row) but
        # shouldn't count as a genuine completion in the aggregate stats.
        completed_rows = [row for row in all_rows if row["status"] in ("PASSED", "FAILED")]
        passed_count = sum(1 for row in completed_rows if row["is_passed"])
        stats = {
            "average_score": (
                round(sum(row["percentage"] for row in completed_rows) / len(completed_rows), 2)
                if completed_rows
                else 0
            ),
            "pass_rate": (
                round(passed_count / len(completed_rows) * 100, 2) if completed_rows else 0
            ),
            "total_attempts": sum(row["attempts_count"] for row in all_rows),
            "completed_quizzes": len(completed_rows),
            "abandoned_attempts": sum(
                1 for row in all_rows if row["status"] in ("EXPIRED", "ABANDONED")
            ),
        }

        status_filter = request.query_params.get("status")
        rows = (
            [row for row in all_rows if row["status"] == status_filter]
            if status_filter
            else all_rows
        )

        page = self.paginate_queryset(rows)
        paginated_data = self.paginator.get_paginated_response(page).data
        data = {"stats": stats, **paginated_data}
        return success_response(data, message="Quiz progress fetched successfully")


class QuizStudentAttemptListView(generics.GenericAPIView):
    """Full attempt history for one student on one quiz."""

    permission_classes = [IsAuthenticated]

    def get(self, request, quiz_id, student_id):
        try:
            quiz = Quiz.objects.select_related("course").get(pk=quiz_id)
        except Quiz.DoesNotExist:
            return error_response(message="Quiz with the given id does not exist.", status_code=404)

        if not (request.user.is_admin or is_course_instructor(request.user, quiz.course)):
            return error_response(
                message="You do not have permission to perform this action.", status_code=403
            )

        if not request.user.is_admin and not can_view_student_in_course(
            request.user, student_id, quiz.course
        ):
            return error_response(
                message="You do not have permission to perform this action.", status_code=403
            )

        attempts = list(
            QuizAttempt.objects.filter(quiz=quiz, student_id=student_id)
            .select_related("result")
            .order_by("-attempt_number")
        )
        for attempt in attempts:
            attempt.quiz = quiz
        finalize_stale_attempts(attempts)

        data = []
        for attempt in attempts:
            result = getattr(attempt, "result", None)
            time_taken_seconds = (
                int((attempt.ended_at - attempt.started_at).total_seconds())
                if attempt.ended_at
                else None
            )
            data.append(
                {
                    "attempt_id": attempt.id,
                    "attempt_number": attempt.attempt_number,
                    "status": attempt.status,
                    "started_at": attempt.started_at,
                    "ended_at": attempt.ended_at,
                    "time_taken_seconds": time_taken_seconds,
                    "score": float(result.score) if result else None,
                    "percentage": float(result.percentage) if result else None,
                    "is_passed": result.is_passed if result else None,
                }
            )

        return success_response(data, message="Quiz attempt history fetched successfully")


class QuizAttemptDetailView(generics.GenericAPIView):
    """Full question-by-question breakdown of one attempt, for teacher/admin review."""

    permission_classes = [IsAuthenticated]

    def get(self, request, attempt_id):
        try:
            attempt = QuizAttempt.objects.select_related(
                "quiz__course", "student", "result"
            ).get(pk=attempt_id)
        except QuizAttempt.DoesNotExist:
            return error_response(
                message="Quiz attempt with the given id does not exist.", status_code=404
            )

        if not (
            request.user.is_admin or is_course_instructor(request.user, attempt.quiz.course)
        ):
            return error_response(
                message="You do not have permission to perform this action.", status_code=403
            )

        if not request.user.is_admin and not can_view_student_in_course(
            request.user, attempt.student_id, attempt.quiz.course
        ):
            return error_response(
                message="You do not have permission to perform this action.", status_code=403
            )

        finalize_stale_attempts([attempt])
        data = get_quiz_attempt_detail(attempt)
        return success_response(data, message="Quiz attempt detail fetched successfully")


class QuizMyAttemptDetailView(generics.GenericAPIView):
    """Full question-by-question breakdown of one of the authenticated student's own attempts."""

    permission_classes = [IsStudent]

    def get(self, request, attempt_id):
        try:
            attempt = QuizAttempt.objects.select_related("quiz__course", "student", "result").get(
                pk=attempt_id, student=request.user
            )
        except QuizAttempt.DoesNotExist:
            return error_response(
                message="Quiz attempt with the given id does not exist.", status_code=404
            )

        finalize_stale_attempts([attempt])
        data = get_quiz_attempt_detail(attempt)
        return success_response(data, message="Quiz attempt detail fetched successfully")

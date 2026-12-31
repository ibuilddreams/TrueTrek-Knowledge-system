"""The endpoints. Four audiences, and the split between them is the design.

**The student** reports what happened in their own room and uploads the
recording of it — and can read nothing about anybody else's. **The adult**
answers a consent link with no account at all, which is why that one view
clears `authentication_classes`. **The teacher or admin** reads the log and
the recording behind a per-course check. And **the author of the paper**
edits the policy.
"""

import logging

from django.http import FileResponse, Http404
from rest_framework import generics
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.parsers import FormParser, MultiPartParser
from rest_framework.throttling import ScopedRateThrottle

from common.pagination import Pagination
from common.response import error_response, success_response
from courses.services import is_course_instructor
from quizzes.models import Quiz
from users.permissions import IsAdmin, IsStudent
from users.views import PUBLIC_AUTH_AUTHENTICATION_CLASSES

from . import services
from .consent import consent_from_uid, guardian_consent_token_generator
from .models import ExamIntegrityPolicy, ExamRecordingSegment, ExamSession
from .permissions import IsExamReviewer
from .serializers import (
    ExamEventReportSerializer,
    ExamIntegrityPolicySerializer,
    ExamSessionReviewSerializer,
    ExamSessionRowSerializer,
    ExamSessionSerializer,
)

logger = logging.getLogger(__name__)


def _own_session(request, session_id):
    return ExamSession.objects.filter(pk=session_id, student=request.user).first()


# ---------------------------------------------------------------------------
# The student's own room
# ---------------------------------------------------------------------------


class ExamConsentStateView(generics.GenericAPIView):
    """What this student still has to do before they may sit this paper.

    The screen that explains it and the gate that refuses the attempt read
    the same answer, so the screen can never offer a Start the server is
    about to refuse — `student_onboarding.missing_requirements`' rule.
    """

    permission_classes = [IsStudent]

    def get(self, request, quiz_id):
        quiz = Quiz.objects.filter(pk=quiz_id).first()
        if quiz is None:
            return error_response(
                message="Quiz with the given id does not exist.", status_code=404
            )
        policy = services.policy_for(quiz)
        data = {
            "is_proctored": policy is not None,
            "policy": services.policy_payload(policy),
            "capture": services.exam_capture_config(policy),
            "consent": services.consent_state(request.user, policy),
        }
        return success_response(data, message="Exam conditions fetched successfully")


class ExamStudentConsentView(generics.GenericAPIView):
    """The student's own half of the agreement."""

    permission_classes = [IsStudent]

    def post(self, request):
        services.accept_student_consent(request.user)
        return success_response(
            services.consent_state(request.user, None),
            message="Thanks — your agreement has been recorded.",
        )


class ExamGuardianConsentRequestView(generics.GenericAPIView):
    """Asks us to mail the adult on this student's application.

    Throttled, because it sends email to a third party on a signed-in
    user's say-so — the one thing on this app's student surface that leaves
    the building.
    """

    permission_classes = [IsStudent]
    throttle_classes = [ScopedRateThrottle]
    throttle_scope = "exam-guardian-consent"

    def post(self, request):
        quiz = Quiz.objects.filter(pk=request.data.get("quiz")).first()
        try:
            services.request_guardian_consent(request.user, quiz=quiz)
        except services.ExamIntegrityError as exc:
            return error_response(message=str(exc), status_code=400)
        return success_response(
            services.consent_state(request.user, None),
            message="We've emailed your parent or guardian.",
        )


class ExamSessionDetailView(generics.GenericAPIView):
    """The student's own view of the sitting they are in."""

    permission_classes = [IsStudent]
    serializer_class = ExamSessionSerializer

    def get(self, request, session_id):
        session = _own_session(request, session_id)
        if session is None:
            return error_response(
                message="Exam session with the given id does not exist.",
                status_code=404,
            )
        return success_response(
            ExamSessionSerializer(session).data,
            message="Exam session fetched successfully",
        )


class ExamSessionAcknowledgeView(generics.GenericAPIView):
    permission_classes = [IsStudent]

    def post(self, request, session_id):
        session = _own_session(request, session_id)
        if session is None:
            return error_response(
                message="Exam session with the given id does not exist.",
                status_code=404,
            )
        services.acknowledge_session(session)
        return success_response(
            ExamSessionSerializer(session).data, message="Acknowledged"
        )


class ExamEventReportView(generics.GenericAPIView):
    """One violation, reported by the browser that saw it.

    The reply carries what the student should be told *and* whether the
    paper has to end, so the warning lands in the same round trip that
    reported it — a second call or a poll would put the warning seconds
    after the moment it is about, by which time it has stopped being a
    chance to stop.
    """

    permission_classes = [IsStudent]
    serializer_class = ExamEventReportSerializer

    def post(self, request, session_id):
        session = _own_session(request, session_id)
        if session is None:
            return error_response(
                message="Exam session with the given id does not exist.",
                status_code=404,
            )
        if session.status == ExamSession.SessionStatus.ENDED:
            # Not an error: the last few events of a paper race the submit
            # that closed it, and refusing them loudly would put a red
            # toast in front of somebody who has already finished.
            return success_response(
                {"violation_count": session.violation_count, "accepted": False},
                message="This exam is already closed.",
            )

        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        outcome = services.record_event(
            session,
            serializer.validated_data["event_type"],
            detail=serializer.validated_data.get("detail", ""),
            client_timestamp=serializer.validated_data.get("client_timestamp"),
            metadata=serializer.validated_data.get("metadata"),
        )
        outcome["accepted"] = True
        return success_response(outcome, message=outcome.get("message", "Noted"))


class ExamRecordingStatusView(generics.GenericAPIView):
    """The browser saying whether it got the screen, or was refused."""

    permission_classes = [IsStudent]

    def post(self, request, session_id):
        session = _own_session(request, session_id)
        if session is None:
            return error_response(
                message="Exam session with the given id does not exist.",
                status_code=404,
            )
        status = request.data.get("status")
        valid = {
            ExamSession.RecordingStatus.RECORDING,
            ExamSession.RecordingStatus.REFUSED,
            ExamSession.RecordingStatus.FAILED,
            ExamSession.RecordingStatus.COMPLETE,
        }
        if status not in valid:
            return error_response(message="That isn't a recording state.")
        services.set_recording_status(
            session, status, detail=str(request.data.get("detail", ""))[:255]
        )
        return success_response(
            ExamSessionSerializer(session).data, message="Recording state updated"
        )


class ExamRecordingUploadView(generics.GenericAPIView):
    """One slice of the screen recording, posted as it completes."""

    permission_classes = [IsStudent]
    parser_classes = [MultiPartParser, FormParser]

    def post(self, request, session_id):
        session = _own_session(request, session_id)
        if session is None:
            return error_response(
                message="Exam session with the given id does not exist.",
                status_code=404,
            )

        duration = request.data.get("duration_seconds")
        try:
            duration_seconds = int(duration) if duration not in (None, "") else None
        except (TypeError, ValueError):
            duration_seconds = None

        try:
            segment = services.store_recording_segment(
                session=session,
                user=request.user,
                upload=request.FILES.get("recording"),
                client_key=request.data.get("client_key", ""),
                duration_seconds=duration_seconds,
                end=str(request.data.get("end", "")).lower() == "true",
            )
        except services.ExamIntegrityError as exc:
            return error_response(message=str(exc), status_code=400)

        return success_response(
            {"index": segment.index if segment else None},
            message="Recording segment stored",
            status_code=201,
        )


class ExamSessionEndView(generics.GenericAPIView):
    permission_classes = [IsStudent]

    def post(self, request, session_id):
        session = _own_session(request, session_id)
        if session is None:
            return error_response(
                message="Exam session with the given id does not exist.",
                status_code=404,
            )
        services.end_exam_session(session, reason="the student finished")
        return success_response(
            ExamSessionSerializer(session).data, message="Exam session closed"
        )


# ---------------------------------------------------------------------------
# The adult, who has no account
# ---------------------------------------------------------------------------


class GuardianConsentView(generics.GenericAPIView):
    """Answers the link mailed to a parent or guardian.

    `AllowAny` with `authentication_classes` cleared, for the reason
    `users.views.PUBLIC_AUTH_AUTHENTICATION_CLASSES` documents: the project's
    default `SessionAuthentication` would authenticate a developer's own
    `/admin/` cookie onto this anonymous POST and then enforce CSRF on it,
    which a cross-origin SPA carrying no CSRF token cannot satisfy.

    GET describes what is being agreed to without granting anything, so the
    page can show the parent the student's name and the terms before they
    decide; POST is the decision.
    """

    permission_classes = [AllowAny]
    authentication_classes = PUBLIC_AUTH_AUTHENTICATION_CLASSES
    throttle_classes = [ScopedRateThrottle]
    throttle_scope = "exam-guardian-consent"

    def _resolve(self, request):
        uid = request.query_params.get("uid") or request.data.get("uid")
        token = request.query_params.get("token") or request.data.get("token")
        if not uid or not token:
            return None
        consent = consent_from_uid(uid)
        if consent is None:
            return None
        if not guardian_consent_token_generator.check_token(consent, token):
            return None
        return consent

    def get(self, request):
        consent = self._resolve(request)
        if consent is None:
            return error_response(
                message="This link has expired or has been replaced. Ask for a new one.",
                status_code=400,
            )
        student = consent.student
        return success_response(
            {
                "student_name": (student.get_full_name() or student.email or "").strip(),
                "guardian_name": consent.guardian_name,
                "already_granted": consent.is_guardian_granted,
            },
            message="Consent request fetched successfully",
        )

    def post(self, request):
        consent = self._resolve(request)
        if consent is None:
            return error_response(
                message="This link has expired or has been replaced. Ask for a new one.",
                status_code=400,
            )
        _, already = services.accept_guardian_consent(consent)
        return success_response(
            {"already_granted": already},
            message=(
                "You've already given permission — thank you."
                if already
                else "Thank you. Permission recorded."
            ),
        )


# ---------------------------------------------------------------------------
# The reviewer
# ---------------------------------------------------------------------------


class ExamSessionReviewListView(generics.ListAPIView):
    """Every sitting this reviewer may see, newest first.

    An admin sees all of them; a teacher sees the courses they actually
    teach, which is the same narrowing `courses.views` applies everywhere
    else rather than a special case here.
    """

    permission_classes = [IsExamReviewer]
    serializer_class = ExamSessionRowSerializer
    pagination_class = Pagination

    def get_queryset(self):
        from django.db.models import Count

        user = self.request.user
        queryset = (
            ExamSession.objects.select_related("student", "quiz", "quiz__course")
            .annotate(recording_segment_count=Count("recording_segments", distinct=True))
            .order_by("-created_at")
        )
        if not user.is_admin:
            queryset = queryset.filter(quiz__course__instructors__instructor=user)

        params = self.request.query_params
        if params.get("quiz"):
            queryset = queryset.filter(quiz_id=params["quiz"])
        if params.get("course"):
            queryset = queryset.filter(quiz__course_id=params["course"])
        if params.get("student"):
            queryset = queryset.filter(student_id=params["student"])
        # Keyed by attempt because that is the handle every teacher-facing
        # screen already holds: a sitting is read *beside* the paper it
        # belongs to, and a reviewer who has an attempt open should not have
        # to go looking for a session id to match it against.
        if params.get("attempt"):
            queryset = queryset.filter(attempt_id=params["attempt"])
        if params.get("flagged") == "true":
            queryset = queryset.filter(violation_count__gt=0)
        return queryset.distinct()

    def list(self, request, *args, **kwargs):
        response = super().list(request, *args, **kwargs)
        return success_response(
            response.data, message="Exam sessions fetched successfully"
        )


class ExamSessionReviewDetailView(generics.GenericAPIView):
    permission_classes = [IsExamReviewer]
    serializer_class = ExamSessionReviewSerializer

    def get(self, request, session_id):
        session = (
            ExamSession.objects.select_related(
                "student", "quiz", "quiz__course", "attempt"
            )
            .prefetch_related("events", "recording_segments")
            .filter(pk=session_id)
            .first()
        )
        if session is None:
            return error_response(
                message="Exam session with the given id does not exist.",
                status_code=404,
            )
        self.check_object_permissions(request, session)
        return success_response(
            ExamSessionReviewSerializer(session).data,
            message="Exam session fetched successfully",
        )


class ExamRecordingSegmentView(generics.GenericAPIView):
    """Streams one slice of a recording to a reviewer.

    **Streamed through the API rather than served from a MEDIA URL**, so
    nothing outlives the permission check — the rule
    `class_sessions`' notes PDF and `brand_validator`'s kit both follow,
    and the one that matters most here, because this is video of a named
    child's desktop.
    """

    permission_classes = [IsExamReviewer]

    def get(self, request, segment_id):
        segment = (
            ExamRecordingSegment.objects.select_related(
                "session", "session__quiz", "session__quiz__course"
            )
            .filter(pk=segment_id)
            .first()
        )
        if segment is None or not segment.file:
            raise Http404
        self.check_object_permissions(request, segment.session)
        return FileResponse(
            segment.file.open("rb"),
            content_type=segment.content_type or "video/webm",
            filename=f"exam-{segment.session_id}-{segment.index:04d}",
        )


class ExamIntegrityPolicyView(generics.GenericAPIView):
    """Read, create or update the policy on one quiz.

    One URL and no DELETE: turning proctoring off is `is_enabled=False`,
    which keeps the settings a teacher spent time on — and a PUT that
    creates-or-updates is what a OneToOne actually wants, since a second
    POST for the same quiz could only ever be an update anyway.
    """

    permission_classes = [IsExamReviewer]
    serializer_class = ExamIntegrityPolicySerializer

    def _quiz(self, quiz_id):
        return Quiz.objects.select_related("course").filter(pk=quiz_id).first()

    def _may_edit(self, request, quiz):
        return request.user.is_admin or is_course_instructor(request.user, quiz.course)

    def get(self, request, quiz_id):
        quiz = self._quiz(quiz_id)
        if quiz is None:
            return error_response(
                message="Quiz with the given id does not exist.", status_code=404
            )
        if not self._may_edit(request, quiz):
            return error_response(message="You can't review this exam.", status_code=403)
        policy = ExamIntegrityPolicy.objects.filter(quiz=quiz).first()
        return success_response(
            ExamIntegrityPolicySerializer(policy).data if policy else None,
            message="Exam integrity policy fetched successfully",
        )

    def put(self, request, quiz_id):
        quiz = self._quiz(quiz_id)
        if quiz is None:
            return error_response(
                message="Quiz with the given id does not exist.", status_code=404
            )
        if not self._may_edit(request, quiz):
            return error_response(message="You can't review this exam.", status_code=403)

        policy = ExamIntegrityPolicy.objects.filter(quiz=quiz).first()
        serializer = ExamIntegrityPolicySerializer(
            policy, data=request.data, partial=policy is not None
        )
        serializer.is_valid(raise_exception=True)
        serializer.save(quiz=quiz)
        return success_response(
            serializer.data,
            message="Exam integrity policy saved",
            status_code=200 if policy else 201,
        )

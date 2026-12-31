from rest_framework import serializers

from .models import (
    ExamIntegrityEvent,
    ExamIntegrityPolicy,
    ExamRecordingSegment,
    ExamSession,
)


class ExamIntegrityPolicySerializer(serializers.ModelSerializer):
    """The policy as a teacher or admin edits it.

    `quiz` is read-only: a policy belongs to the quiz it was created under
    and moving one to another paper would silently change what a sitting
    already in progress was held to. Creating a second policy for the same
    quiz is refused by the OneToOne, which the view turns into an update.
    """

    class Meta:
        model = ExamIntegrityPolicy
        fields = [
            "id",
            "quiz",
            "is_enabled",
            "require_screen_recording",
            "block_copy_paste",
            "detect_screenshots",
            "blur_on_focus_loss",
            "require_student_consent",
            "require_guardian_consent",
            "warning_threshold",
            "auto_submit_threshold",
            "notify_student",
            "notify_guardians",
            "notify_instructors",
            "created_at",
            "updated_at",
        ]
        read_only_fields = ["id", "quiz", "created_at", "updated_at"]

    def validate(self, attrs):
        """Keeps the two thresholds in an order that means something.

        An auto-submit set *below* the warning would end a paper before
        anybody had been told anything, which is the one configuration that
        is simply a mistake — the warning exists so a student can stop.
        """
        instance = self.instance
        warning = attrs.get(
            "warning_threshold",
            getattr(instance, "warning_threshold", 0),
        )
        auto = attrs.get(
            "auto_submit_threshold",
            getattr(instance, "auto_submit_threshold", 0),
        )
        if auto and warning and auto < warning:
            raise serializers.ValidationError(
                {
                    "auto_submit_threshold": (
                        "Ending the exam automatically has to come after the "
                        "warning, not before it — otherwise the student is "
                        "never told."
                    )
                }
            )
        return attrs


class ExamIntegrityEventSerializer(serializers.ModelSerializer):
    event_label = serializers.CharField(source="get_event_type_display", read_only=True)

    class Meta:
        model = ExamIntegrityEvent
        fields = [
            "id",
            "event_type",
            "event_label",
            "severity",
            "detail",
            "metadata",
            "client_timestamp",
            "created_at",
        ]


class ExamEventReportSerializer(serializers.Serializer):
    """One violation, as the browser reports it.

    `event_type` is validated against the enum rather than stored as typed,
    because this endpoint is reachable by any signed-in student for their
    own sitting and an unvalidated string would let somebody write whatever
    they liked into the evidence behind their own mark.
    """

    event_type = serializers.ChoiceField(choices=ExamIntegrityEvent.EventType.choices)
    detail = serializers.CharField(required=False, allow_blank=True, max_length=255)
    client_timestamp = serializers.DateTimeField(required=False, allow_null=True)
    metadata = serializers.DictField(required=False)

    def validate_metadata(self, value):
        """A bounded bag, not a place to put a megabyte.

        Only the handful of keys the client actually sends are kept, each
        coerced to a short string — this lands in a JSONField on a row
        nobody edits afterwards, so what arrives is what a reviewer reads.
        """
        allowed = {"key", "combo", "hidden_ms", "surface", "width", "height"}
        return {
            str(name)[:40]: str(item)[:120]
            for name, item in list(value.items())[:10]
            if name in allowed
        }


class ExamRecordingSegmentSerializer(serializers.ModelSerializer):
    """What a reviewer is told about a slice — never a URL to it.

    The file is streamed by `views.ExamRecordingSegmentView` behind the
    reviewer check, so there is nothing forwardable here: the rule
    `brand_validator`'s PDF and a class recording's playback link both
    follow, and it matters more here because this is video of a child's
    desktop.
    """

    class Meta:
        model = ExamRecordingSegment
        fields = ["id", "index", "size_bytes", "duration_seconds", "content_type", "created_at"]


class ExamSessionSerializer(serializers.ModelSerializer):
    """One sitting, for the student who sat it."""

    class Meta:
        model = ExamSession
        fields = [
            "id",
            "status",
            "recording_status",
            "violation_count",
            "student_acknowledged_at",
            "policy_snapshot",
            "created_at",
            "ended_at",
        ]


class ExamSessionReviewSerializer(serializers.ModelSerializer):
    """The same sitting, for the teacher or admin reviewing it.

    Carries the things a reviewer needs and a student has no business
    reading off their own row — who it was, which paper, the whole timeline
    and what recording exists.
    """

    student_name = serializers.SerializerMethodField()
    student_email = serializers.EmailField(source="student.email", read_only=True)
    quiz_title = serializers.CharField(source="quiz.title", read_only=True)
    course_title = serializers.CharField(source="quiz.course.title", read_only=True)
    attempt_number = serializers.IntegerField(
        source="attempt.attempt_number", read_only=True
    )
    events = ExamIntegrityEventSerializer(many=True, read_only=True)
    recording_segments = ExamRecordingSegmentSerializer(many=True, read_only=True)

    class Meta:
        model = ExamSession
        fields = [
            "id",
            "student",
            "student_name",
            "student_email",
            "quiz",
            "quiz_title",
            "course_title",
            "attempt",
            "attempt_number",
            "status",
            "recording_status",
            "violation_count",
            "student_acknowledged_at",
            "guardian_notified_at",
            "policy_snapshot",
            "events",
            "recording_segments",
            "created_at",
            "ended_at",
        ]

    def get_student_name(self, obj):
        return (obj.student.get_full_name() or obj.student.email or "").strip()


class ExamSessionRowSerializer(serializers.ModelSerializer):
    """A row in the reviewer's table — no timeline, no segments.

    A list of a hundred sittings must not drag every event behind it; the
    detail view is where the timeline lives.
    """

    student_name = serializers.SerializerMethodField()
    quiz_title = serializers.CharField(source="quiz.title", read_only=True)
    course_title = serializers.CharField(source="quiz.course.title", read_only=True)
    recording_segment_count = serializers.IntegerField(read_only=True)

    class Meta:
        model = ExamSession
        fields = [
            "id",
            "student",
            "student_name",
            "quiz",
            "quiz_title",
            "course_title",
            "status",
            "recording_status",
            "violation_count",
            "recording_segment_count",
            "guardian_notified_at",
            "created_at",
            "ended_at",
        ]

    def get_student_name(self, obj):
        return (obj.student.get_full_name() or obj.student.email or "").strip()

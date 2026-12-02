from rest_framework import serializers

from . import kit_services
from .kit_validators import validate_questionnaire_answers
from .models import BrandKit, MediaKitReview, SponsorMatchRun
from .validators import validate_media_kit_file


class MediaKitReviewSerializer(serializers.ModelSerializer):
    file_url = serializers.SerializerMethodField()

    class Meta:
        model = MediaKitReview
        fields = [
            "id",
            "original_name",
            "file_size",
            "file_url",
            "athlete_context",
            "status",
            "is_media_kit",
            "overall_score",
            "verdict",
            "sponsor_verdict",
            "summary",
            "strengths",
            "weaknesses",
            "recommendations",
            "missing_elements",
            "error_message",
            "created_at",
            "completed_at",
        ]

    def get_file_url(self, obj):
        if not obj.file:
            return None
        request = self.context.get("request")
        return request.build_absolute_uri(obj.file.url) if request else obj.file.url


class MediaKitReviewListSerializer(serializers.ModelSerializer):
    """Lighter shape for the history list — the findings arrays are only
    needed on the detail/results screen and would bloat every list page."""

    class Meta:
        model = MediaKitReview
        fields = [
            "id",
            "original_name",
            "status",
            "overall_score",
            "verdict",
            "created_at",
            "completed_at",
        ]


class MediaKitUploadSerializer(serializers.Serializer):
    file = serializers.FileField()
    athlete_context = serializers.CharField(required=False, allow_blank=True, max_length=1000)

    def validate_file(self, value):
        # Returns the mime type, stashed here so the view doesn't re-derive
        # it from the extension a second time.
        self.context["mime_type"] = validate_media_kit_file(value)
        return value


class SponsorMatchRunSerializer(serializers.ModelSerializer):
    """One sponsor-matching pass, as the student reads it."""

    class Meta:
        model = SponsorMatchRun
        fields = [
            "id",
            "status",
            "headline",
            "matches",
            "safety_notes",
            "error_message",
            "created_at",
            "completed_at",
        ]


class BrandKitSerializer(serializers.ModelSerializer):
    """The whole Brand Kit screen in one payload.

    The review and the latest match run are **nested rather than linked**
    because all three rows move while the student watches: the kit generates,
    its review starts by itself a second later, and matching runs after that.
    Served separately, the screen would be polling three endpoints and
    stitching three clocks together; served like this the browser polls one
    row until `is_working` goes false, exactly as `AiCourseModal` polls one
    generation.
    """

    # Deliberately a flag and not a URL. The PDF carries a possibly-underage
    # athlete's name, city, email and sometimes a phone number, so it is
    # served by `BrandKitDocumentView` behind an owner check rather than from
    # a MEDIA path that checks nothing — the rule `class_sessions` applies to
    # a class's notes, for the same reason.
    has_pdf = serializers.SerializerMethodField()
    review = MediaKitReviewSerializer(read_only=True)
    match_run = serializers.SerializerMethodField()
    is_working = serializers.SerializerMethodField()
    can_match_sponsors = serializers.SerializerMethodField()
    match_blocked_reason = serializers.SerializerMethodField()
    min_match_score = serializers.SerializerMethodField()
    intro_status_label = serializers.CharField(source="get_intro_status_display", read_only=True)

    class Meta:
        model = BrandKit
        fields = [
            "id",
            "status",
            "answers",
            "is_working",
            "athlete_name",
            "tagline",
            "sport_line",
            "bio",
            "brand_pillars",
            "brand_voice",
            "color_palette",
            "achievements",
            "academics",
            "audience_summary",
            "audience_demographics",
            "social_platforms",
            "value_proposition",
            "deliverables",
            "packages",
            "call_to_action",
            "contact",
            "gaps_to_fill",
            "has_pdf",
            "review",
            "validation_note",
            "match_run",
            "can_match_sponsors",
            "match_blocked_reason",
            "min_match_score",
            "intro_status",
            "intro_status_label",
            "shared_at",
            "share_message",
            "team_notes",
            "error_message",
            "created_at",
            "completed_at",
        ]

    def get_has_pdf(self, obj):
        return bool(obj.pdf)

    def _latest_run(self, obj):
        """One lookup per serialized kit.

        `match_run` and `is_working` both need it, and without this the
        detail endpoint the browser polls every 2.5s would run the same query
        twice on every pass.
        """
        if not hasattr(obj, "_latest_match_run"):
            obj._latest_match_run = kit_services.latest_match_run(obj)
        return obj._latest_match_run

    def get_match_run(self, obj):
        run = self._latest_run(obj)
        return SponsorMatchRunSerializer(run).data if run else None

    def get_is_working(self, obj):
        """True while *anything* on this screen is still moving.

        One flag rather than three statuses because the browser's only
        question is whether to poll again, and a kit whose review has not
        finished is still a screen that changes under the reader.
        """
        if obj.status in (BrandKit.KitStatus.PENDING, BrandKit.KitStatus.PROCESSING):
            return True
        review = obj.review
        if review is not None and review.status in (
            MediaKitReview.ReviewStatus.PENDING,
            MediaKitReview.ReviewStatus.PROCESSING,
        ):
            return True
        run = self._latest_run(obj)
        return bool(
            run
            and run.status in (SponsorMatchRun.RunStatus.PENDING, SponsorMatchRun.RunStatus.PROCESSING)
        )

    def _readiness(self, obj):
        if not hasattr(obj, "_match_readiness"):
            obj._match_readiness = kit_services.match_readiness(obj)
        return obj._match_readiness

    def get_can_match_sponsors(self, obj):
        return self._readiness(obj)[0]

    def get_match_blocked_reason(self, obj):
        return self._readiness(obj)[1]

    def get_min_match_score(self, obj):
        return kit_services.SPONSOR_MATCH_MIN_SCORE


class BrandKitListSerializer(serializers.ModelSerializer):
    """Lighter shape for the history list — the generated sections are only
    needed on the kit screen and would bloat every page of this."""

    score = serializers.IntegerField(source="review.overall_score", read_only=True, default=None)

    class Meta:
        model = BrandKit
        fields = [
            "id",
            "athlete_name",
            "tagline",
            "status",
            "score",
            "intro_status",
            "created_at",
            "completed_at",
        ]


class BrandKitCreateSerializer(serializers.Serializer):
    """The questionnaire, validated against its own definition.

    `answers` is checked by `kit_validators.validate_questionnaire_answers`
    rather than by declared fields, because the questions live in
    `questionnaire.QUESTION_STEPS` and adding one must not mean editing a
    serializer as well.
    """

    answers = serializers.JSONField()

    def validate_answers(self, value):
        return validate_questionnaire_answers(value)


class ShareBrandKitSerializer(serializers.Serializer):
    message = serializers.CharField(required=False, allow_blank=True, max_length=2000)


class AdminBrandKitListSerializer(serializers.ModelSerializer):
    """The introductions queue: one row per kit a student asked us to pass on."""

    student_name = serializers.CharField(source="student.name", read_only=True)
    student_email = serializers.EmailField(source="student.email", read_only=True)
    score = serializers.IntegerField(source="review.overall_score", read_only=True, default=None)

    class Meta:
        model = BrandKit
        fields = [
            "id",
            "student_name",
            "student_email",
            "athlete_name",
            "tagline",
            "sport_line",
            "score",
            "intro_status",
            "shared_at",
            "created_at",
        ]


class AdminBrandKitDetailSerializer(BrandKitSerializer):
    student_name = serializers.CharField(source="student.name", read_only=True)
    student_email = serializers.EmailField(source="student.email", read_only=True)

    class Meta(BrandKitSerializer.Meta):
        fields = BrandKitSerializer.Meta.fields + ["student_name", "student_email"]


class AdminBrandKitStatusSerializer(serializers.Serializer):
    """The only thing an admin writes on a kit.

    Everything else on the row is either the student's answers or the model's
    output, and neither is an admin's to rewrite — the equivalent of
    `ProductOrderStatusSerializer` keeping an order's lines read-only.
    """

    intro_status = serializers.ChoiceField(choices=BrandKit.IntroStatus.choices)
    team_notes = serializers.CharField(required=False, allow_blank=True, max_length=4000)

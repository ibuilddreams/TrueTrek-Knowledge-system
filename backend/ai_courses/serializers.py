from django.conf import settings
from django.contrib.auth import get_user_model
from rest_framework import serializers

from courses.models import Category, Course
from quizzes.constants import (
    DEFAULT_QUESTIONS_PER_QUIZ,
    MAX_QUESTIONS_PER_QUIZ,
    MIN_QUESTIONS_PER_QUIZ,
)
from tiers.models import Tier

from .models import AICourseGeneration

UserModel = get_user_model()


class SimpleCourseSerializer(serializers.ModelSerializer):
    class Meta:
        model = Course
        fields = ["id", "title", "slug", "code", "status"]
        read_only_fields = fields


class GenerationRequestSerializer(serializers.Serializer):
    """What the admin supplies (plan §8.1). Everything the AI is forbidden from
    emitting — code, slug, status, category, instructors, order, due_date — is a
    real FK/value picked here, never invented by the model (plan §8.3)."""

    # Step 1 — course basics
    title = serializers.CharField(max_length=255)
    description = serializers.CharField(required=False, allow_blank=True, default="")
    category = serializers.PrimaryKeyRelatedField(queryset=Category.objects.all())
    difficulty = serializers.ChoiceField(
        choices=Course.Difficulty.choices, default=Course.Difficulty.BEGINNER
    )
    instructors = serializers.PrimaryKeyRelatedField(
        queryset=UserModel.objects.filter(role=UserModel.Roles.TEACHER),
        many=True,
    )
    amount = serializers.DecimalField(max_digits=10, decimal_places=2, default=0, min_value=0)

    # Step 2 — curriculum context
    target_audience = serializers.CharField(required=False, allow_blank=True, default="")
    objectives = serializers.ListField(
        child=serializers.CharField(max_length=500), required=False, default=list
    )
    tier = serializers.PrimaryKeyRelatedField(
        queryset=Tier.objects.all(), required=False, allow_null=True, default=None
    )

    # Step 3 — structure & instructions
    modules_count = serializers.IntegerField(min_value=1, max_value=settings.AI_MAX_MODULES)
    lessons_per_module = serializers.IntegerField(min_value=1, max_value=settings.AI_MAX_LESSONS)
    include_quizzes = serializers.BooleanField(default=True)
    # Bound shared with the quiz API's own number_of_questions — ai_courses writes
    # straight into quizzes.models, so the two must agree about how big a quiz can be.
    # Defaults to Quiz.number_of_questions' own default rather than a smaller number
    # of its own: a generated quiz is a quiz, and an admin who never opened the field
    # should not get a shorter one than a hand-authored course's.
    questions_per_quiz = serializers.IntegerField(
        min_value=MIN_QUESTIONS_PER_QUIZ,
        max_value=MAX_QUESTIONS_PER_QUIZ,
        default=DEFAULT_QUESTIONS_PER_QUIZ,
    )
    include_assignments = serializers.BooleanField(default=True)
    # Whether the generated quizzes' short-answer questions and generated
    # assignments should default to AI grading (assignments/quizzes.GradingMode.AI)
    # instead of the usual manual-review default — see ai_courses/writer.py.
    ai_grading = serializers.BooleanField(default=True)
    weeks_between_modules = serializers.IntegerField(min_value=1, max_value=52, default=2)
    additional_instructions = serializers.CharField(
        required=False, allow_blank=True, default="", max_length=2000
    )

    def validate_instructors(self, value):
        if not value:
            raise serializers.ValidationError(
                "At least one instructor is required — a generated course with no "
                "instructor can never be enrolled."
            )
        return value

    def validate_title(self, value):
        value = value.strip()
        if not value:
            raise serializers.ValidationError("Title cannot be blank.")
        return value


class GenerationDetailSerializer(serializers.ModelSerializer):
    """Cheap, poll-safe fields only. Never expose raw_response or normalized_plan
    here — the poll endpoint is hit every 2s by every open wizard and both fields
    are unbounded-size provider payloads used only for debugging."""

    course = SimpleCourseSerializer(read_only=True)

    class Meta:
        model = AICourseGeneration
        fields = [
            "id",
            "status",
            "step",
            "step_detail",
            "step_changed_at",
            "progress_percent",
            "warnings",
            "error_message",
            "course",
            "created_at",
            "started_at",
            "finished_at",
        ]
        read_only_fields = fields


class GenerationListSerializer(serializers.ModelSerializer):
    course = SimpleCourseSerializer(read_only=True)
    title = serializers.SerializerMethodField()
    requested_by_email = serializers.CharField(source="requested_by.email", read_only=True)

    class Meta:
        model = AICourseGeneration
        fields = [
            "id",
            "title",
            "status",
            "step",
            "progress_percent",
            "course",
            "requested_by_email",
            "created_at",
            "started_at",
            "finished_at",
        ]
        read_only_fields = fields

    def get_title(self, obj):
        return (obj.input_payload or {}).get("title", "")

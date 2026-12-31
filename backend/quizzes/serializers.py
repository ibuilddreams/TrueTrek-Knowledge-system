from django.db.models import Sum
from rest_framework import serializers

from common.ordering import get_next_order
from courses.models import Course
from modules.models import Module

from . import final_exam
from .constants import (
    FINAL_EXAM_DEFAULT_QUESTIONS,
    FINAL_EXAM_MAX_QUESTIONS,
    FINAL_EXAM_MIN_QUESTIONS,
    MAX_QUESTIONS_PER_QUIZ,
    MIN_QUESTIONS_PER_QUIZ,
)
from .models import Choice, Question, Quiz, QuizAnswer, QuizResult


class QuizCourseSerializer(serializers.ModelSerializer):
    class Meta:
        model = Course
        fields = ["id", "title", "slug"]
        read_only_fields = fields


class QuizModuleSerializer(serializers.ModelSerializer):
    class Meta:
        model = Module
        fields = ["id", "title"]
        read_only_fields = fields


class QuizSerializer(serializers.ModelSerializer):
    course = QuizCourseSerializer(read_only=True)
    module = QuizModuleSerializer(read_only=True)
    total_marks = serializers.SerializerMethodField()
    final_exam = serializers.SerializerMethodField()

    class Meta:
        model = Quiz
        fields = [
            "id",
            "course",
            "module",
            "title",
            "description",
            "passing_score",
            "time_limit_minutes",
            "status",
            "number_of_questions",
            "available_from",
            "available_until",
            "order",
            "total_marks",
            "short_answer_grading_mode",
            "is_final_exam",
            "final_exam",
            "created_at",
            "updated_at",
        ]
        read_only_fields = fields

    def get_total_marks(self, obj):
        # Template questions only — obj.questions also includes every student's
        # accumulated AI-regenerated retry questions once any attempt #2+ exists.
        #
        # None rather than 0 for a final exam: it authors no questions, and what
        # one of its papers is worth depends on which of the pool it samples
        # (quizzes/final_exam.py). "0 marks" would read as a misconfigured quiz
        # where there is nothing to report yet — the `final_exam` block below is
        # what describes an exam instead.
        if obj.is_final_exam:
            return None
        return obj.questions.filter(attempt__isnull=True).aggregate(total=Sum("marks"))["total"] or 0

    def get_final_exam(self, obj):
        """Where this exam's paper comes from, and whether it can be sat yet —
        None for an ordinary quiz.

        Read per row rather than annotated across the queryset: a course holds
        at most one final exam, so the listings this is actually asked for —
        one course's quizzes, or the `?final_exam=true` row the course-content
        screens fetch — pay for these two counts exactly once.
        """
        if not obj.is_final_exam:
            return None
        pool_count = final_exam.pool_question_count(obj)
        return {
            "source_quiz_count": final_exam.source_quiz_count(obj),
            "pool_question_count": pool_count,
            "questions_per_attempt": final_exam.questions_per_attempt(
                obj, pool_count=pool_count
            ),
            # The same rule `services.publish_quiz` refuses on, answered before
            # the admin presses the button rather than only after.
            "can_publish": pool_count >= obj.number_of_questions,
        }


class QuizWriteSerializer(serializers.ModelSerializer):
    module = serializers.PrimaryKeyRelatedField(
        queryset=Module.objects.all(), required=False, allow_null=True
    )
    course = serializers.PrimaryKeyRelatedField(queryset=Course.objects.all(), required=False)
    order = serializers.IntegerField(min_value=1, required=False)
    # Bound matches ai_courses' questions_per_quiz — how many questions the original
    # quiz should have, and how many an AI-regenerated retry produces each time. A
    # retry asks for them in parallel batches (quizzes/ai_generation.py), which is
    # what keeps a 70-question set inside one synchronous request's budget.
    number_of_questions = serializers.IntegerField(
        min_value=MIN_QUESTIONS_PER_QUIZ,
        max_value=MAX_QUESTIONS_PER_QUIZ,
        required=False,
    )
    # Deliberately create-only (see validate_is_final_exam). The two kinds of
    # quiz keep their questions in different places — a module quiz authors its
    # own, a final exam samples the course's — so flipping one into the other
    # would either strand a bank of authored questions nothing serves, or
    # publish an exam-shaped quiz with no pool behind it.
    is_final_exam = serializers.BooleanField(required=False)

    class Meta:
        model = Quiz
        fields = [
            "id",
            "course",
            "module",
            "title",
            "description",
            "passing_score",
            "time_limit_minutes",
            "status",
            "number_of_questions",
            "available_from",
            "available_until",
            "order",
            "short_answer_grading_mode",
            "is_final_exam",
        ]
        read_only_fields = ["id", "status"]
        # The model's conditional UniqueConstraint on (module, order) would otherwise make
        # DRF auto-generate a UniqueTogetherValidator that force-requires `module` on every
        # create, even though it's intentionally optional. The DB constraint plus
        # get_next_order()/reorder_quizzes() already guard against collisions.
        validators = []

    def validate_is_final_exam(self, value):
        if self.instance is not None and value != self.instance.is_final_exam:
            raise serializers.ValidationError(
                "Whether a quiz is the course's final exam is fixed when it is created. "
                "Create a new one instead."
            )
        return value

    def _validate_final_exam(self, attrs, course, module):
        """The three rules a final exam has to satisfy, checked in both
        directions (a PATCH may send only one of them, so each falls back to
        what the row already holds).

        They are serializer rules *as well as* database constraints on `Quiz`:
        the constraints are what make the sampling safe to rely on, and these
        are what turn a violation into a message naming the field rather than
        an IntegrityError.
        """
        if module is not None:
            raise serializers.ValidationError(
                {
                    "module": "A final exam covers the whole course, so it is not "
                    "attached to a module."
                }
            )
        if course is None:
            raise serializers.ValidationError({"course": "A final exam needs a course."})

        siblings = Quiz.objects.filter(course=course, is_final_exam=True)
        if self.instance is not None:
            siblings = siblings.exclude(pk=self.instance.pk)
        if siblings.exists():
            raise serializers.ValidationError(
                {"is_final_exam": "This course already has a final exam."}
            )

        count = attrs.get("number_of_questions")
        if count is None:
            count = getattr(self.instance, "number_of_questions", None)
        if count is None:
            # The model default (DEFAULT_QUESTIONS_PER_QUIZ) is below an exam's
            # own minimum, so an exam created without an explicit count is
            # given one here rather than failing validation on a number nobody
            # typed.
            count = FINAL_EXAM_DEFAULT_QUESTIONS
            attrs["number_of_questions"] = count
        if not FINAL_EXAM_MIN_QUESTIONS <= count <= FINAL_EXAM_MAX_QUESTIONS:
            raise serializers.ValidationError(
                {
                    "number_of_questions": (
                        f"A final exam is between {FINAL_EXAM_MIN_QUESTIONS} and "
                        f"{FINAL_EXAM_MAX_QUESTIONS} questions."
                    )
                }
            )

    def validate(self, attrs):
        module = attrs.get("module", getattr(self.instance, "module", None))
        course = attrs.get("course", getattr(self.instance, "course", None))
        is_final_exam = attrs.get(
            "is_final_exam", getattr(self.instance, "is_final_exam", False)
        )

        if is_final_exam:
            self._validate_final_exam(attrs, course, module)
        elif module is not None:
            attrs["course"] = module.course
        elif not course:
            raise serializers.ValidationError(
                {"course": "Either a course or a module must be provided."}
            )

        available_from = attrs.get("available_from", getattr(self.instance, "available_from", None))
        available_until = attrs.get("available_until", getattr(self.instance, "available_until", None))
        if available_from and available_until and available_until <= available_from:
            raise serializers.ValidationError(
                {"available_until": "Available until must be after available from."}
            )

        return attrs

    def create(self, validated_data):
        module = validated_data.get("module")
        if module is not None and not validated_data.get("order"):
            validated_data["order"] = get_next_order(Quiz.objects.filter(module=module))
        return Quiz.objects.create(**validated_data)

    def update(self, instance, validated_data):
        for attr, value in validated_data.items():
            setattr(instance, attr, value)
        instance.save()

        return instance


class ChoiceSerializer(serializers.ModelSerializer):
    class Meta:
        model = Choice
        fields = ["id", "text", "is_correct"]
        read_only_fields = fields


class ChoiceEntrySerializer(serializers.Serializer):
    text = serializers.CharField()
    is_correct = serializers.BooleanField(default=False)


class ChoiceWriteSerializer(serializers.ModelSerializer):
    class Meta:
        model = Choice
        fields = ["id", "text", "is_correct"]
        read_only_fields = ["id"]


class QuestionSerializer(serializers.ModelSerializer):
    choices = ChoiceSerializer(many=True, read_only=True)

    class Meta:
        model = Question
        fields = [
            "id",
            "quiz",
            "text",
            "question_type",
            "marks",
            "order",
            "grading_notes",
            "choices",
            "created_at",
            "updated_at",
        ]
        read_only_fields = fields


class QuestionWriteSerializer(serializers.ModelSerializer):
    choices = ChoiceEntrySerializer(many=True, required=False)

    class Meta:
        model = Question
        fields = ["id", "text", "question_type", "marks", "order", "grading_notes", "choices"]
        read_only_fields = ["id"]

    def create(self, validated_data):
        choices = validated_data.pop("choices", [])
        question = Question.objects.create(**validated_data)
        for entry in choices:
            Choice.objects.create(question=question, **entry)
        return question

    def update(self, instance, validated_data):
        choices = validated_data.pop("choices", None)

        for attr, value in validated_data.items():
            setattr(instance, attr, value)
        instance.save()

        if choices is not None:
            instance.choices.all().delete()
            for entry in choices:
                Choice.objects.create(question=instance, **entry)

        return instance


class StudentChoiceSerializer(serializers.ModelSerializer):
    class Meta:
        model = Choice
        fields = ["id", "text"]
        read_only_fields = fields


class StudentQuestionSerializer(serializers.ModelSerializer):
    """The student-facing view of one question *as this attempt serves it*.

    Both order-carrying fields are deliberately the attempt's and not the
    quiz's: `choices` reads the per-attempt choice order and `order` is the
    question's position in this attempt, not its authored `Question.order` —
    which, once the attempt is shuffled, no longer describes anything the
    student can see. Both are prepared by
    `services.get_attempt_question_set`, the only supported way to build the
    objects this serializer is given; `order` would otherwise be a number a
    client could sort by and quietly undo the shuffle with.
    """

    choices = serializers.SerializerMethodField()
    order = serializers.IntegerField(source="display_order", read_only=True)

    class Meta:
        model = Question
        fields = ["id", "text", "question_type", "marks", "order", "choices"]
        read_only_fields = fields

    def get_choices(self, obj):
        return StudentChoiceSerializer(obj.attempt_choices, many=True).data


class QuizAvailableSerializer(serializers.ModelSerializer):
    question_count = serializers.IntegerField(read_only=True)

    class Meta:
        model = Quiz
        fields = [
            "id",
            "title",
            "description",
            "passing_score",
            "time_limit_minutes",
            "number_of_questions",
            "available_from",
            "available_until",
            "question_count",
            "is_final_exam",
        ]
        read_only_fields = fields


class QuizAnswerEntrySerializer(serializers.Serializer):
    question = serializers.IntegerField()
    selected_choice = serializers.IntegerField(required=False, allow_null=True)
    text_answer = serializers.CharField(required=False, allow_blank=True)


class QuizSubmitSerializer(serializers.Serializer):
    answers = QuizAnswerEntrySerializer(many=True)


class QuizAttemptAutosaveSerializer(serializers.Serializer):
    answers = QuizAnswerEntrySerializer(many=True)


class QuizResultSerializer(serializers.ModelSerializer):
    quiz = serializers.SerializerMethodField()
    attempt_number = serializers.IntegerField(source="attempt.attempt_number", read_only=True)
    attempt_status = serializers.CharField(source="attempt.status", read_only=True)
    points_awarded = serializers.SerializerMethodField()
    retake_gate = serializers.SerializerMethodField()

    class Meta:
        model = QuizResult
        fields = [
            "id",
            "quiz",
            "attempt_number",
            "attempt_status",
            "score",
            "percentage",
            "is_passed",
            "points_awarded",
            "retake_gate",
        ]
        read_only_fields = fields

    def get_quiz(self, instance):
        return {"id": instance.attempt.quiz_id, "title": instance.attempt.quiz.title}

    def get_retake_gate(self, instance):
        student = self.context.get("retake_student")
        if student is None:
            request = self.context.get("request")
            student = getattr(request, "user", None) if request is not None else None
        if student is None or not getattr(student, "is_authenticated", False):
            return None
        from progress.services import get_quiz_retake_gate

        return get_quiz_retake_gate(student, instance.attempt.quiz)

    def get_points_awarded(self, instance):
        """Read back off the ledger rather than recomputed from the score, so
        this can only ever say what the student was actually paid — including
        0 for an attempt whose band was never awarded (a third try, or a score
        that has since been re-graded down). See quizzes/points.py.

        Imported here because `rewards` has a foreign key back into this app.
        """
        from rewards.models import PointsTransaction

        awarded = (
            PointsTransaction.objects.filter(
                quiz_attempt_id=instance.attempt_id,
                transaction_type=PointsTransaction.TransactionType.QUIZ_REWARD,
            )
            .values_list("amount", flat=True)
            .first()
        )
        return awarded or 0


class QuizOrderEntrySerializer(serializers.Serializer):
    quiz_id = serializers.IntegerField()
    order = serializers.IntegerField(min_value=1)


class QuizTitleSuggestionRequestSerializer(serializers.Serializer):
    module = serializers.IntegerField()
    draft_title = serializers.CharField(
        max_length=255, required=False, allow_blank=True, default="", trim_whitespace=True
    )


class QuizDescriptionSuggestionRequestSerializer(serializers.Serializer):
    module = serializers.IntegerField()
    title = serializers.CharField(
        max_length=255, required=False, allow_blank=True, default="", trim_whitespace=True
    )
    draft_description = serializers.CharField(
        max_length=2000, required=False, allow_blank=True, default="", trim_whitespace=True
    )


class QuestionOrderEntrySerializer(serializers.Serializer):
    question_id = serializers.IntegerField()
    order = serializers.IntegerField(min_value=1)


class QuizPendingAnswerSerializer(serializers.ModelSerializer):
    student = serializers.SerializerMethodField()
    question = serializers.SerializerMethodField()

    class Meta:
        model = QuizAnswer
        fields = ["id", "attempt", "question", "student", "text_answer", "grading_status"]
        read_only_fields = fields

    def get_student(self, obj):
        return {"id": obj.attempt.student_id, "name": obj.attempt.student.name}

    def get_question(self, obj):
        return {"id": obj.question_id, "text": obj.question.text, "marks": obj.question.marks}


class QuizAnswerGradeSerializer(serializers.Serializer):
    marks_awarded = serializers.DecimalField(max_digits=6, decimal_places=2, min_value=0)
    feedback = serializers.CharField(required=False, allow_blank=True, default="")

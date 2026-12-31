from django.conf import settings
from django.core.validators import MinValueValidator
from django.db import models
from django.db.models import Q
from django.utils import timezone

from common.models import BaseModel, Status
from courses.models import Course
from modules.models import Module

from .constants import DEFAULT_QUESTIONS_PER_QUIZ, MIN_QUESTIONS_PER_QUIZ
from .randomization import NO_SHUFFLE_SEED


class Quiz(BaseModel):
    class ShortAnswerGradingMode(models.TextChoices):
        MANUAL = "MANUAL", "Manual Review"
        AI = "AI", "AI Grading"

    course = models.ForeignKey(Course, on_delete=models.CASCADE, related_name="quizzes")
    module = models.ForeignKey(
        Module, on_delete=models.CASCADE, related_name="quizzes", null=True, blank=True
    )
    title = models.CharField(max_length=255)
    description = models.TextField(blank=True)
    passing_score = models.PositiveIntegerField(default=40)
    time_limit_minutes = models.PositiveIntegerField(default=0)
    status = models.CharField(max_length=20, choices=Status.choices, default=Status.DRAFT)
    # How many questions belong to a single attempt: the original quiz's authored/AI-course
    # template set, and every AI-regenerated retry (see Question.attempt below).
    number_of_questions = models.PositiveIntegerField(
        default=DEFAULT_QUESTIONS_PER_QUIZ,
        validators=[MinValueValidator(MIN_QUESTIONS_PER_QUIZ)],
    )
    available_from = models.DateTimeField(null=True, blank=True)
    available_until = models.DateTimeField(null=True, blank=True)
    order = models.PositiveIntegerField(default=0)
    # Deterministic MCQ/TRUE_FALSE grading is always backend-computed and
    # completely unaffected by this field — it only governs SHORT_ANSWER
    # questions. MANUAL (default) preserves today's behavior for every
    # existing quiz (answers sit PENDING_GRADING for a teacher); AI is an
    # explicit per-quiz opt-in. See quizzes/ai_grading.py.
    short_answer_grading_mode = models.CharField(
        max_length=20, choices=ShortAnswerGradingMode.choices, default=ShortAnswerGradingMode.MANUAL
    )
    # The course's final exam: the one quiz whose paper is *sampled* from the
    # course's module quizzes instead of being authored on the quiz itself
    # (quizzes/final_exam.py). It is otherwise an ordinary course-level quiz —
    # same attempts, same grading, same review, same progress — so nothing
    # downstream branches on it beyond where the questions come from.
    #
    # It carries no module (a final exam covers the whole course) and there is
    # at most one per course; both are constraints below as well as serializer
    # rules, because the sampling reads "every published module quiz of this
    # course" and an exam filed under a module would be drawing partly on
    # itself.
    is_final_exam = models.BooleanField(default=False)

    class Meta:
        ordering = ["module", "order"]
        constraints = [
            models.UniqueConstraint(
                fields=["module", "order"],
                condition=Q(module__isnull=False),
                name="unique_quiz_order_per_module",
            ),
            models.UniqueConstraint(
                fields=["course"],
                condition=Q(is_final_exam=True),
                name="unique_final_exam_per_course",
            ),
            models.CheckConstraint(
                condition=Q(is_final_exam=False) | Q(module__isnull=True),
                name="final_exam_has_no_module",
            ),
        ]

    def __str__(self):
        return self.title


class Question(BaseModel):
    class QuestionType(models.TextChoices):
        MCQ = "MCQ", "Multiple Choice"
        TRUE_FALSE = "TRUE_FALSE", "True/False"
        SHORT_ANSWER = "SHORT_ANSWER", "Short Answer"

    quiz = models.ForeignKey(Quiz, on_delete=models.CASCADE, related_name="questions")
    # NULL = template question (authored by a teacher/admin, or written by AI course
    # generation) — always what attempt #1 serves. Non-NULL = ephemeral, generated for and
    # owned by exactly this one attempt (AI-regenerated retry), never reused by another
    # attempt or student. Lazy string ref since QuizAttempt is declared later in this file.
    attempt = models.ForeignKey(
        "quizzes.QuizAttempt", on_delete=models.CASCADE, related_name="questions", null=True, blank=True
    )
    text = models.TextField()
    question_type = models.CharField(max_length=20, choices=QuestionType.choices, default=QuestionType.MCQ)
    marks = models.PositiveIntegerField(default=1, validators=[MinValueValidator(1)])
    order = models.PositiveIntegerField(default=0)
    # Only meaningful for SHORT_ANSWER questions on an AI-graded quiz —
    # optional trusted grading guidance/expected-answer hint shown to the AI
    # (the quiz equivalent of an assignment rubric criterion's description).
    grading_notes = models.TextField(blank=True)

    class Meta:
        ordering = ["quiz", "order"]

    def __str__(self):
        return self.text[:50]


class Choice(BaseModel):
    question = models.ForeignKey(Question, on_delete=models.CASCADE, related_name="choices")
    text = models.CharField(max_length=255)
    is_correct = models.BooleanField(default=False)

    def __str__(self):
        return self.text


class QuizAttempt(BaseModel):
    class AttemptStatus(models.TextChoices):
        IN_PROGRESS = "IN_PROGRESS", "In Progress"
        SUBMITTED = "SUBMITTED", "Submitted"
        GRADED = "GRADED", "Graded"
        EXPIRED = "EXPIRED", "Expired"
        ABANDONED = "ABANDONED", "Abandoned"

    quiz = models.ForeignKey(Quiz, on_delete=models.CASCADE, related_name="attempts")
    student = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="quiz_attempts"
    )
    attempt_number = models.PositiveIntegerField(default=1)
    status = models.CharField(
        max_length=20, choices=AttemptStatus.choices, default=AttemptStatus.IN_PROGRESS
    )
    started_at = models.DateTimeField(auto_now_add=True)
    ended_at = models.DateTimeField(null=True, blank=True)
    # Seeds this attempt's own question/choice order — see quizzes/randomization.py.
    # Assigned once, when the attempt is created, and never rewritten: the order a
    # student sat the quiz in is the order their review screen (and their teacher's)
    # has to keep showing forever. 0 means "serve the authored order", which is what
    # every attempt taken before this field existed carries.
    question_seed = models.PositiveIntegerField(default=NO_SHUFFLE_SEED)
    # Bumped on every autosave while IN_PROGRESS; used to detect genuinely abandoned
    # attempts (as opposed to ones with an active but slow/disconnected client).
    last_activity_at = models.DateTimeField(default=timezone.now)

    class Meta:
        ordering = ["-started_at"]

    def __str__(self):
        return f"{self.student} - {self.quiz} #{self.attempt_number}"


class QuizAnswer(BaseModel):
    class GradingStatus(models.TextChoices):
        AUTO_GRADED = "AUTO_GRADED", "Auto Graded"
        PENDING_GRADING = "PENDING_GRADING", "Pending Grading"
        MANUALLY_GRADED = "MANUALLY_GRADED", "Manually Graded"
        AI_GRADED = "AI_GRADED", "AI Graded"

    attempt = models.ForeignKey(QuizAttempt, on_delete=models.CASCADE, related_name="answers")
    question = models.ForeignKey(Question, on_delete=models.CASCADE, related_name="answers")
    selected_choice = models.ForeignKey(
        Choice, on_delete=models.SET_NULL, related_name="answers", null=True, blank=True
    )
    text_answer = models.TextField(blank=True)
    marks_awarded = models.DecimalField(max_digits=6, decimal_places=2, null=True, blank=True)
    feedback = models.TextField(blank=True)
    grading_status = models.CharField(
        max_length=20, choices=GradingStatus.choices, default=GradingStatus.AUTO_GRADED
    )

    def __str__(self):
        return f"{self.attempt} - {self.question}"


class QuizResult(BaseModel):
    attempt = models.OneToOneField(QuizAttempt, on_delete=models.CASCADE, related_name="result")
    score = models.DecimalField(max_digits=6, decimal_places=2, default=0)
    percentage = models.DecimalField(max_digits=5, decimal_places=2, default=0)
    is_passed = models.BooleanField(default=False)

    def __str__(self):
        return f"{self.attempt} result"

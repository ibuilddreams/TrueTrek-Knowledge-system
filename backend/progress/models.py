from django.conf import settings
from django.db import models

from common.models import BaseModel
from courses.models import Course
from lessons.models import Lesson
from modules.models import Module


class LessonProgress(BaseModel):
    student = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="lesson_progress"
    )
    lesson = models.ForeignKey(Lesson, on_delete=models.CASCADE, related_name="progress")
    is_completed = models.BooleanField(default=False)
    completed_at = models.DateTimeField(null=True, blank=True)
    # When this student watched this lesson's video to the end — what opens
    # the next lesson in the module (`progress.services.lesson_lock_map`).
    #
    # It is deliberately *not* `is_completed`. Completing a lesson is the
    # student's own decision and counts towards the module's percentage, and
    # the retake gate clears it to make somebody rewatch a video
    # (`reset_lessons_for_quiz_retry`). Watching is a fact about what was
    # played, it is never cleared, and it moves no progress figure — so
    # failing a quiz cannot re-lock lessons the student has already sat
    # through.
    video_watched_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        unique_together = ("student", "lesson")

    def __str__(self):
        return f"{self.student} - {self.lesson}"


class ModuleProgress(BaseModel):
    student = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="module_progress"
    )
    module = models.ForeignKey(Module, on_delete=models.CASCADE, related_name="progress")
    completion_percentage = models.DecimalField(max_digits=5, decimal_places=2, default=0)
    is_completed = models.BooleanField(default=False)
    completed_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        unique_together = ("student", "module")

    def __str__(self):
        return f"{self.student} - {self.module}"


class ModuleRecapReview(BaseModel):
    """When this student last read a module's recap.

    One row per student per module, rewritten on each read rather than
    appended to: what the retake gate asks is "have they been back through the
    material *since* the attempts they just spent", which one timestamp
    answers. A log of every visit would be a second thing to keep and nothing
    reads it.

    It is deliberately not a flag on `ModuleProgress`. Reading the recap is not
    progress through the module — it neither completes anything nor counts
    towards the percentage — and `_recompute_module_progress` rewrites that row
    from the lessons, quizzes and assignments whenever any of them move, so a
    field parked on it would be one stray recompute away from being lost.
    """

    student = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="module_recap_reviews"
    )
    module = models.ForeignKey(Module, on_delete=models.CASCADE, related_name="recap_reviews")
    reviewed_at = models.DateTimeField()

    class Meta:
        unique_together = ("student", "module")

    def __str__(self):
        return f"{self.student} - {self.module} recap"


class CourseProgress(BaseModel):
    student = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="course_progress"
    )
    course = models.ForeignKey(Course, on_delete=models.CASCADE, related_name="progress")
    completion_percentage = models.DecimalField(max_digits=5, decimal_places=2, default=0)
    is_completed = models.BooleanField(default=False)
    completed_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        unique_together = ("student", "course")

    def __str__(self):
        return f"{self.student} - {self.course}"


class LearningActivity(BaseModel):
    class ActivityType(models.TextChoices):
        LOGIN = "LOGIN", "Login"
        LESSON_VIEW = "LESSON_VIEW", "Lesson View"
        QUIZ_ATTEMPT = "QUIZ_ATTEMPT", "Quiz Attempt"
        COURSE_ENROLL = "COURSE_ENROLL", "Course Enroll"
        OTHER = "OTHER", "Other"

    student = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="activities"
    )
    activity_type = models.CharField(max_length=20, choices=ActivityType.choices)
    course = models.ForeignKey(
        Course, on_delete=models.SET_NULL, related_name="activities", null=True, blank=True
    )
    lesson = models.ForeignKey(
        Lesson, on_delete=models.SET_NULL, related_name="activities", null=True, blank=True
    )
    metadata = models.JSONField(default=dict, blank=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return f"{self.student} - {self.activity_type}"

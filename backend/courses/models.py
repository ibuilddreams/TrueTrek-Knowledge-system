from django.conf import settings
from django.core.validators import MaxValueValidator, MinValueValidator
from django.db import models
from django.utils.text import slugify

from common.models import BaseModel, Status

from .grades import MAX_GRADE, MIN_GRADE, grade_range_label, parse_grade_range


class Category(BaseModel):
    name = models.CharField(max_length=255, unique=True)
    slug = models.SlugField(max_length=255, unique=True, blank=True)

    class Meta:
        verbose_name_plural = "Categories"
        ordering = ["name"]

    def __str__(self):
        return self.name

    def save(self, *args, **kwargs):
        if not self.slug:
            self.slug = slugify(self.name)
        super().save(*args, **kwargs)


class Tag(BaseModel):
    name = models.CharField(max_length=100, unique=True)
    slug = models.SlugField(max_length=100, unique=True, blank=True)

    class Meta:
        ordering = ["name"]

    def __str__(self):
        return self.name

    def save(self, *args, **kwargs):
        self.slug = slugify(self.name)
        super().save(*args, **kwargs)


class Course(BaseModel):
    class Difficulty(models.TextChoices):
        BEGINNER = "BEGINNER", "Beginner"
        INTERMEDIATE = "INTERMEDIATE", "Intermediate"
        ADVANCED = "ADVANCED", "Advanced"

    class DeliveryMode(models.TextChoices):
        """How a course is meant to be worked through — the client's three
        course types, added Nov 2026.

        SELF_PACED is what the whole catalog was before this field existed
        (AI courses, AI video courses, AI-taught courses), which is why it is
        the default: every existing row is already one, and no backfill is
        needed. The three differ only in the video each carries, never in how
        lessons, assignments or quizzes behave:

        * SELF_PACED — the student works through the material on their own,
          after an optional introduction to the course
          (`Course.intro_video_url`).
        * TEACHER_LED — the student watches the teacher's own video
          (`Course.intro_video_url`) and then works through the course. This is
          the one type whose video is required before the course may be
          published, because the course *is* that video.
        * READ_AND_WATCH — the student reads the course, with a short video
          explaining what is inside it (`Course.intro_video_url`) and inside
          each module (`modules.Module.overview_video_url`).
        """

        SELF_PACED = "SELF_PACED", "Self-paced"
        TEACHER_LED = "TEACHER_LED", "Teacher-led"
        READ_AND_WATCH = "READ_AND_WATCH", "Read & watch"

    title = models.CharField(max_length=255)
    code = models.CharField(max_length=50, unique=True)
    slug = models.SlugField(max_length=255, unique=True, blank=True)
    description = models.TextField(blank=True)
    thumbnail = models.ImageField(upload_to="course_thumbnails/", null=True, blank=True)
    category = models.ForeignKey(Category, on_delete=models.PROTECT, related_name="courses")
    tags = models.ManyToManyField(Tag, related_name="courses", blank=True)
    status = models.CharField(max_length=20, choices=Status.choices, default=Status.DRAFT)
    difficulty = models.CharField(
        max_length=20, choices=Difficulty.choices, default=Difficulty.BEGINNER
    )
    duration_minutes = models.PositiveIntegerField(default=0)
    amount = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    delivery_mode = models.CharField(
        max_length=20, choices=DeliveryMode.choices, default=DeliveryMode.SELF_PACED
    )
    # The one video that introduces the course. Every delivery mode may carry
    # one; what it *is* depends on `delivery_mode` — the course's own
    # introduction for SELF_PACED, the teacher's own video for TEACHER_LED, the
    # "what's inside this course" explainer for READ_AND_WATCH — which is why
    # the three modes share one field rather than each carrying a near-duplicate
    # of the others, and why the heading over it is generated from the mode
    # (`frontend/src/lib/courseDeliveryMode.js::introVideoCopy`) rather than
    # stored beside it. Changing a course's type therefore keeps its video:
    # only TEACHER_LED *requires* one, and that rule lives in
    # `CourseWriteSerializer.validate`. It is never serialized to an anonymous
    # visitor: this is course content a student has paid for, so it stays on
    # the enrolled/admin serializers exactly as lesson media does.
    intro_video_url = models.URLField(max_length=500, blank=True, default="")
    # The same one video, uploaded here instead of linked elsewhere. A course
    # has two ways of carrying its introduction and only ever one of them set,
    # exactly as a video lesson does (`lessons.Lesson.video_url` / `.file`):
    # a teacher with the recording on their laptop should not have to publish
    # it to YouTube first. `CourseWriteSerializer` is where that "one of the
    # two" is kept true — it refuses a request sending both, and lets whichever
    # one a request supplies replace the other. It is paid course content, so
    # like `intro_video_url` it never reaches the public serializers.
    intro_video_file = models.FileField(
        upload_to="course_intro_videos/", null=True, blank=True
    )
    # "What you'll learn" bullet points shown on the course detail page.
    learning_outcomes = models.JSONField(default=list, blank=True)
    # Inclusive grade range (Pre-K = -1, K = 0, 1-12, then Undergraduate = 13
    # and Graduate School = 14); null when unknown. Derived on save from the
    # description's "Grades X–Y" segment, or its "Grade Level: <stage>" one.
    grade_min = models.SmallIntegerField(
        null=True,
        blank=True,
        validators=[MinValueValidator(MIN_GRADE), MaxValueValidator(MAX_GRADE)],
    )
    grade_max = models.SmallIntegerField(
        null=True,
        blank=True,
        validators=[MinValueValidator(MIN_GRADE), MaxValueValidator(MAX_GRADE)],
    )

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return f"{self.code} — {self.title}"

    @property
    def grade_label(self):
        return grade_range_label(self.grade_min, self.grade_max)

    def save(self, *args, **kwargs):
        if self.code:
            self.code = self.code.strip().upper()
        if not self.slug:
            self.slug = slugify(self.title)
        grades = parse_grade_range(self.description)
        if grades:
            self.grade_min, self.grade_max = grades
        super().save(*args, **kwargs)


class CourseInstructor(BaseModel):
    course = models.ForeignKey(Course, on_delete=models.CASCADE, related_name="instructors")
    instructor = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="taught_courses"
    )
    is_lead = models.BooleanField(default=False)

    class Meta:
        unique_together = ("course", "instructor")
        ordering = ["-is_lead", "id"]

    def __str__(self):
        return f"{self.instructor} -> {self.course}"

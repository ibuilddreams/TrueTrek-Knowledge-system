from django.conf import settings
from django.db import models
from django.db.models import Q
from django.utils.text import slugify

from common.models import BaseModel, Status
from courses.models import Course


class Audience(models.Model):
    name = models.CharField(max_length=100)
    slug = models.SlugField(unique=True)
    order = models.PositiveIntegerField(default=0)

    class Meta:
        ordering = ["order", "name"]

    def __str__(self):
        return self.name


class Pathway(BaseModel):
    class Difficulty(models.TextChoices):
        BEGINNER = "BEGINNER", "Beginner"
        INTERMEDIATE = "INTERMEDIATE", "Intermediate"
        ADVANCED = "ADVANCED", "Advanced"

    name = models.CharField(max_length=255)
    slug = models.SlugField(max_length=255, unique=True, blank=True)
    summary = models.CharField(max_length=500, blank=True)
    description = models.TextField(blank=True)
    status = models.CharField(max_length=20, choices=Status.choices, default=Status.DRAFT)
    base_price = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    audiences = models.ManyToManyField(Audience, blank=True, related_name="pathways")

    # Marketing copy for the public pathway page (/pathways/<slug>), mirroring
    # what Course exposes on the course page. All optional: a pathway created
    # before these existed still renders, just with fewer sections.
    # "Why this pathway exists" — a short prose block above the outcomes.
    purpose = models.TextField(blank=True)
    # "What you'll learn" bullet points — same shape as Course.learning_outcomes.
    learning_outcomes = models.JSONField(default=list, blank=True)
    # "Who this pathway is for" bullet points.
    who_is_for = models.JSONField(default=list, blank=True)
    # "Before you start" bullet points.
    prerequisites = models.JSONField(default=list, blank=True)
    difficulty = models.CharField(
        max_length=20, choices=Difficulty.choices, default=Difficulty.BEGINNER
    )
    # Estimated time to complete; 0 means "not specified" and hides the badge.
    duration_weeks = models.PositiveIntegerField(default=0)

    # The one video introducing the bundle, shaped exactly as a course's
    # (`courses.Course.intro_video_url` / `.intro_video_file`): a pathway has
    # two ways of carrying its introduction and only ever one of them set, so
    # a pathway with the recording on an admin's laptop does not have to be
    # published to YouTube first. `PathwayWriteSerializer` is where that "one
    # of the two" is kept true — it refuses a request sending both, and lets
    # whichever one a request supplies replace the other.
    #
    # Unlike a course's, this one is **public**. A course's introduction is
    # paid content sitting above the modules a student bought; a pathway's page
    # is the sales page itself — price, course list and Enrol button — so the
    # video is what helps somebody decide to buy, and hiding it until after the
    # purchase would hide it from everyone it is for. That is why it is on
    # `PathwayDetailSerializer`, which `PublicPathwayDetailSerializer` extends,
    # rather than fenced off the way `CourseDetailSerializer` fences a course's.
    intro_video_url = models.URLField(max_length=500, blank=True, default="")
    intro_video_file = models.FileField(
        upload_to="pathway_intro_videos/", null=True, blank=True
    )

    # "Build your own pathway": a bundle a student assembled themselves on
    # /pathways/build. Custom pathways are ordinary Pathway rows so checkout
    # and course enrollment work unchanged, but `is_custom` keeps them out of
    # every catalog surface (public list, admin list, tiers, onboarding) and
    # `created_by` scopes one to the student who built it — only its owner can
    # see, edit or buy it.
    is_custom = models.BooleanField(default=False)
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        null=True,
        blank=True,
        related_name="custom_pathways",
    )

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return self.name

    def save(self, *args, **kwargs):
        if not self.slug:
            self.slug = slugify(self.name)
        super().save(*args, **kwargs)


class PathwayCourse(BaseModel):
    pathway = models.ForeignKey(Pathway, on_delete=models.CASCADE, related_name="pathway_courses")
    course = models.ForeignKey(Course, on_delete=models.CASCADE, related_name="pathway_courses")
    order = models.PositiveIntegerField(default=0)

    class Meta:
        unique_together = ("pathway", "course")
        ordering = ["pathway", "order"]
        constraints = [
            models.UniqueConstraint(
                fields=["pathway", "order"],
                condition=Q(pathway__isnull=False),
                name="unique_pathwaycourse_order_per_pathway",
            )
        ]

    def __str__(self):
        return f"{self.pathway} -> {self.course}"


class PathwayBundleRule(BaseModel):
    pathway_count = models.PositiveIntegerField(unique=True)
    discount_percent = models.DecimalField(max_digits=5, decimal_places=2)

    class Meta:
        ordering = ["pathway_count"]

    def __str__(self):
        return f"{self.pathway_count} pathways -> {self.discount_percent}% off"


class PathwayEnrollment(BaseModel):
    class EnrollmentStatus(models.TextChoices):
        ACTIVE = "ACTIVE", "Active"
        CANCELLED = "CANCELLED", "Cancelled"

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="pathway_enrollments"
    )
    pathway = models.ForeignKey(Pathway, on_delete=models.CASCADE, related_name="enrollments")
    status = models.CharField(
        max_length=20, choices=EnrollmentStatus.choices, default=EnrollmentStatus.ACTIVE
    )
    price_paid = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    enrolled_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        unique_together = ("user", "pathway")
        ordering = ["-enrolled_at"]

    def __str__(self):
        return f"{self.user} -> {self.pathway}"

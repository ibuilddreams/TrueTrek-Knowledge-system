from django.conf import settings
from django.core.exceptions import ValidationError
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

    # Which of those audiences this pathway was *written for*, as opposed to
    # the ones that can usefully read it. `audiences` answers "whose page lists
    # this", which is deliberately generous -- a parent genuinely uses the
    # recruiting curriculum and a coach the mental-toughness one -- but a
    # generous list with no ranking inside it is what made every audience page
    # lead with whichever pathway happened to be newest. A parent landing on
    # the Parents page was shown the Cool Nerds bundle above The Parent
    # Pathway, which is the one bundle addressed to them.
    #
    # So this is the lead, and `PublicPathwayListView` sorts on it whenever a
    # page is asking for one audience's pathways: the bundle written for you
    # first, then everything else that audience can use, in the order it
    # already had. It is nullable because a pathway written for nobody in
    # particular is a real thing (a bundle an admin builds for several cards at
    # once), and SET_NULL for the reason `tiers.Pathway.tier` is -- removing an
    # audience must not take its pathways with it.
    #
    # It must be one of `audiences`: a pathway written for a card that does not
    # list it would never be led with, and `PathwayWriteSerializer` refuses
    # that pairing rather than storing a value nothing reads.
    primary_audience = models.ForeignKey(
        Audience,
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="primary_pathways",
    )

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


class PathwayTier(BaseModel):
    """A band of courses *inside* one pathway — the client's "Developmental
    Tier", the middle level of Pathway > Tier > Course.

    **Not `tiers.Tier`**, which is the opposite axis: that one groups whole
    pathways into a nine-rung unlock ladder (`tiers.TierPathway`) and carries
    a student's `TierProgress`. This one never leaves its pathway, gates
    nothing and is bought with the bundle it belongs to; it exists so a
    fifty-course pathway reads as four stages rather than one list of fifty.
    That is why it lives here beside `PathwayCourse` rather than in the
    `tiers` app, and why the API calls it `pathway_tiers` — a pathway payload
    already carries `tiers`, meaning the ladder rungs it hangs from.

    The name is the client's own band label, which is also the `subject`
    ("Tier 1: Foundations") each of its courses carries in `seeddata`'s
    `COURSE_DEFS`. Every pathway spells it "Tier N: ..."; the client's earlier
    sheets said "Level N: ...", which a database seeded before that change
    still holds and `seeddata._adopt_respelled_band` renames in place. The two are seeded from one
    value for that reason: a course page saying it sits in one band while the
    pathway outline files it under another is the contradiction this model
    exists to remove.

    A tier holds no courses of its own — `PathwayCourse.tier` is what puts a
    course in one, so a course is in a tier only by way of the pathway that
    tier belongs to, and never in a tier of some other pathway
    (`PathwayCourse.clean`, and the serializers that write it).
    """

    pathway = models.ForeignKey(
        Pathway, on_delete=models.CASCADE, related_name="pathway_tiers"
    )
    name = models.CharField(max_length=255)
    # The sheet's "Focus Area & Core Domain" column — the one line describing
    # what the whole band covers ("Self-Mastery & Core Philosophy"). Optional:
    # the earlier sheets gave the band a name and nothing else.
    focus_area = models.CharField(max_length=255, blank=True)
    description = models.TextField(blank=True)
    order = models.PositiveIntegerField(default=0)

    class Meta:
        unique_together = ("pathway", "name")
        ordering = ["pathway", "order", "id"]
        constraints = [
            models.UniqueConstraint(
                fields=["pathway", "order"],
                name="unique_pathwaytier_order_per_pathway",
            )
        ]

    def __str__(self):
        return f"{self.pathway} / {self.name}"


class PathwayCourse(BaseModel):
    pathway = models.ForeignKey(Pathway, on_delete=models.CASCADE, related_name="pathway_courses")
    course = models.ForeignKey(Course, on_delete=models.CASCADE, related_name="pathway_courses")
    # Which band of its pathway this course sits in; NULL means "not filed in
    # one yet", which is what every row held before tiers existed and what a
    # course attached by hand starts as. SET_NULL rather than CASCADE because
    # deleting a tier must not take its courses out of the bundle — a student
    # may have bought it; the courses simply stop being filed under a band.
    tier = models.ForeignKey(
        "PathwayTier",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="tier_courses",
    )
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

    def clean(self):
        """A course is filed under a band of its *own* pathway, never another's.

        Enforced here and in the serializers rather than by a database
        constraint, because Postgres cannot check a value against a column on
        a second table without a trigger.
        """
        super().clean()
        if self.tier_id and self.tier.pathway_id != self.pathway_id:
            raise ValidationError(
                {"tier": "That tier belongs to a different pathway."}
            )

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

    class AccessSource(models.TextChoices):
        PURCHASE = "PURCHASE", "Purchase"
        MEMBERSHIP = "MEMBERSHIP", "Membership"

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="pathway_enrollments"
    )
    pathway = models.ForeignKey(Pathway, on_delete=models.CASCADE, related_name="enrollments")
    status = models.CharField(
        max_length=20, choices=EnrollmentStatus.choices, default=EnrollmentStatus.ACTIVE
    )
    # Membership opens pathways for the current period only. A later outright
    # purchase flips this to PURCHASE so expiry of the membership does not
    # cancel a bundle the student paid to keep.
    source = models.CharField(
        max_length=20, choices=AccessSource.choices, default=AccessSource.PURCHASE
    )
    price_paid = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    enrolled_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        unique_together = ("user", "pathway")
        ordering = ["-enrolled_at"]

    def __str__(self):
        return f"{self.user} -> {self.pathway}"

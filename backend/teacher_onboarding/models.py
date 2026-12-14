from django.conf import settings
from django.db import models

from common.models import BaseModel

from .verification import generate_verification_code


class TeacherOnboarding(BaseModel):
    """One teacher's application to teach on the platform, reviewed by an admin.

    **A row existing is what makes an account need vetting.** Teachers an admin
    created directly (`users.CreateTeacherSerializer`), invited
    (`users.invitations`) or seeded have no row and are treated as already
    vouched for, which is why adding this feature can't lock anybody who was
    already teaching out of their own courses. `users.SignupSerializer` creates
    the row for a teacher who signed themselves up, so the public form can
    never be a way round the review.

    **What an applicant has to produce is the point of the application**, and
    it is deliberately four separate kinds of evidence rather than one:

    * where they teach *now* (`TeachingPlatform` — a Udemy profile, a school, a
      tutoring page), which is the only part a reviewer can check against the
      open internet;
    * a degree certificate *or* a resume (`TeacherCredential`, see
      `QUALIFYING_TYPES`), because a qualification and a track record are
      different claims and either one is evidence while neither is optional;
    * a video of their own face reading out `verification_code`, which is what
      ties one recording to this application — a clip lifted from somebody
      else's public profile shows a face perfectly well but cannot contain a
      code generated after it was filmed;
    * a signed declaration (`identity_declaration_accepted`) that the person in
      the video is them and the documents are theirs.

    None of those four is facial recognition and none of them is meant to be:
    the check is a human reviewer holding four pieces of evidence that have to
    agree with each other. Dropping any one of them leaves a hole the other
    three do not cover, which is why `services.missing_requirements` refuses a
    submit that is short of any of them.

    The submitted details are stored here rather than written straight onto
    `instructors.InstructorProfile` / `users.UserProfile`, even though several
    of them have a home there, because an application is a *snapshot an admin
    judged*: a teacher editing their public profile a month later must not
    rewrite the thing that was approved. `services.apply_to_profiles` copies
    the approved values across once, at approval, so the public profile starts
    out filled in.
    """

    class ApplicationStatus(models.TextChoices):
        DRAFT = "DRAFT", "Draft"
        SUBMITTED = "SUBMITTED", "Submitted"
        UNDER_REVIEW = "UNDER_REVIEW", "Under Review"
        CHANGES_REQUESTED = "CHANGES_REQUESTED", "Changes Requested"
        APPROVED = "APPROVED", "Approved"
        REJECTED = "REJECTED", "Rejected"

    class Step(models.TextChoices):
        PROFILE = "PROFILE", "Profile"
        EXPERTISE = "EXPERTISE", "Expertise"
        TEACHING = "TEACHING", "Where You Teach"
        CREDENTIALS = "CREDENTIALS", "Credentials"
        VERIFICATION = "VERIFICATION", "Identity Check"
        REVIEW = "REVIEW", "Review & Submit"

    class Qualification(models.TextChoices):
        HIGH_SCHOOL = "HIGH_SCHOOL", "High School Diploma"
        ASSOCIATE = "ASSOCIATE", "Associate Degree"
        BACHELORS = "BACHELORS", "Bachelor's Degree"
        MASTERS = "MASTERS", "Master's Degree"
        DOCTORATE = "DOCTORATE", "Doctorate"
        PROFESSIONAL = "PROFESSIONAL", "Professional Qualification"
        OTHER = "OTHER", "Other"

    #: Statuses in which the teacher still owns the application and may edit it.
    EDITABLE_STATUSES = (ApplicationStatus.DRAFT, ApplicationStatus.CHANGES_REQUESTED)
    #: Statuses that are sitting in the admin's queue.
    QUEUED_STATUSES = (ApplicationStatus.SUBMITTED, ApplicationStatus.UNDER_REVIEW)

    user = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="teacher_onboarding",
        limit_choices_to={"role": "TEACHER"},
    )
    status = models.CharField(
        max_length=20, choices=ApplicationStatus.choices, default=ApplicationStatus.DRAFT
    )
    # Where the teacher had got to in the wizard, so closing the browser and
    # signing in again resumes rather than restarts — the same reason
    # `onboarding.OnboardingProgress.step` exists for students.
    step = models.CharField(max_length=20, choices=Step.choices, default=Step.PROFILE)

    # --- Step 1: professional profile ---
    headline = models.CharField(max_length=120, blank=True)
    bio = models.TextField(blank=True)
    # Where in the world this teacher is, asked exactly as
    # `student_onboarding.StudentOnboarding` asks it and stored the same way:
    # the country as its full name ("United States"), the state as its
    # two-letter USPS code ("GA"). `frontend/src/data/usStates.js` is the one
    # list behind both forms, so an admin reads one spelling across all three
    # applications rather than "USA", "U.S." and "america".
    #
    # **It is not a timezone and must not become one.** Every time on this
    # platform is written on the programme's single clock
    # (`common.dates`, US Eastern) — an advisor's availability window
    # included — so this answers "whereabouts are you" for a reviewer and for
    # the team who will ring them, not "what clock should your hours be read
    # on". Giving a teacher their own zone is what puts them and the student
    # they are meeting on two different numbers for one appointment.
    country = models.CharField(max_length=100, blank=True)
    # Optional where the country is required, the rule the student
    # application already follows: a state narrows the answer rather than
    # deciding it, and an application drafted before this column existed must
    # not stop being submittable because a field appeared underneath it.
    state = models.CharField(max_length=2, blank=True)
    highest_qualification = models.CharField(
        max_length=20, choices=Qualification.choices, blank=True
    )
    years_of_experience = models.PositiveSmallIntegerField(null=True, blank=True)
    linkedin_url = models.URLField(blank=True)
    portfolio_url = models.URLField(blank=True)
    # An optional link to a video of them already teaching somewhere public —
    # editorial, not evidence, and the one video field that travels to
    # `InstructorProfile.intro_video_url` at approval. Deliberately *not* the
    # verification video below: a link is to something hosted elsewhere, and
    # the identity check is about a recording made for this application.
    public_video_url = models.URLField(blank=True)

    # --- Step 2: expertise ---
    # ["Algebra", "Public speaking", ...] — a plain list for the same reason
    # `instructors.InstructorProfile.skills` is one: nothing queries into it.
    expertise = models.JSONField(default=list, blank=True)
    teaching_statement = models.TextField(blank=True)

    # --- Step 5: the identity check (steps 3 and 4 are the related models) ---
    # The code the applicant reads aloud on camera. Generated when the row is
    # created and never rewritten, so the recording and the application are
    # tied together — see `verification.py` for why that is the check rather
    # than the face on its own.
    verification_code = models.CharField(max_length=32, default=generate_verification_code)
    verification_video = models.FileField(
        upload_to="teacher_onboarding/verification/%Y/%m/", blank=True, null=True
    )
    verification_video_name = models.CharField(max_length=255, blank=True)
    verification_video_size = models.PositiveIntegerField(null=True, blank=True)
    # The applicant's own statement that the face is theirs and the documents
    # are theirs. Stored with its moment, because what it is for is being
    # produced later if an account turns out not to belong to who it claimed.
    identity_declaration_accepted = models.BooleanField(default=False)
    identity_declaration_accepted_at = models.DateTimeField(null=True, blank=True)

    # --- Review ---
    submitted_at = models.DateTimeField(null=True, blank=True)
    reviewed_at = models.DateTimeField(null=True, blank=True)
    reviewed_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="reviewed_teacher_onboardings",
        limit_choices_to={"role": "ADMIN"},
    )
    # Shown to the teacher verbatim, so it is written for them to read — it is
    # the whole of what "changes requested" or "rejected" means to them.
    review_notes = models.TextField(blank=True)

    class Meta:
        ordering = ["-submitted_at", "-created_at"]
        indexes = [models.Index(fields=["status", "-submitted_at"])]

    def __str__(self):
        return f"Teacher onboarding of {self.user} ({self.status})"

    @property
    def is_approved(self):
        return self.status == self.ApplicationStatus.APPROVED

    @property
    def is_editable(self):
        return self.status in self.EDITABLE_STATUSES

    @property
    def is_awaiting_review(self):
        return self.status in self.QUEUED_STATUSES


class TeachingPlatform(BaseModel):
    """One place this applicant teaches — a Udemy profile, a school, a
    tutoring page, a YouTube channel.

    This is the only part of an application a reviewer can check **against
    something outside it**: a bio and a certificate are both things the
    applicant produced, while a public instructor profile is a third party's
    record of them teaching, with its own reviews and course list. That is why
    at least one is required and why an online platform must carry a URL — an
    entry a reviewer cannot open is worth no more than the bio.

    Somewhere offline (a school, a college, private tutoring) usually has no
    profile page to link, so for those the *organisation* is what is required
    instead and the link is optional. `ONLINE_PLATFORMS` is which rule a row
    falls under, and `serializers.TeachingPlatformWriteSerializer` enforces it.

    `is_current` is asked because the question is where they teach *now*: a
    course taught five years ago says something, but it does not say the same
    thing, and a reviewer should not have to guess which an entry is.
    """

    class Platform(models.TextChoices):
        UDEMY = "UDEMY", "Udemy"
        COURSERA = "COURSERA", "Coursera"
        SKILLSHARE = "SKILLSHARE", "Skillshare"
        TEACHABLE = "TEACHABLE", "Teachable / Kajabi"
        OUTSCHOOL = "OUTSCHOOL", "Outschool"
        TUTORING_SITE = "TUTORING_SITE", "Preply / italki / Wyzant"
        YOUTUBE = "YOUTUBE", "YouTube"
        ONLINE_OTHER = "ONLINE_OTHER", "Another online platform"
        SCHOOL = "SCHOOL", "School"
        COLLEGE = "COLLEGE", "College or university"
        PRIVATE_TUTORING = "PRIVATE_TUTORING", "Private tutoring"
        OTHER = "OTHER", "Somewhere else"

    #: Platforms whose teachers have a public profile page, so a link is what
    #: makes the entry checkable and is therefore required.
    ONLINE_PLATFORMS = (
        Platform.UDEMY,
        Platform.COURSERA,
        Platform.SKILLSHARE,
        Platform.TEACHABLE,
        Platform.OUTSCHOOL,
        Platform.TUTORING_SITE,
        Platform.YOUTUBE,
        Platform.ONLINE_OTHER,
    )

    onboarding = models.ForeignKey(
        TeacherOnboarding, on_delete=models.CASCADE, related_name="teaching_platforms"
    )
    platform = models.CharField(
        max_length=20, choices=Platform.choices, default=Platform.UDEMY
    )
    # The school, college or platform account name. Required for an offline
    # entry, optional for an online one where the platform choice already
    # names it and the link proves it.
    organization = models.CharField(max_length=200, blank=True)
    profile_url = models.URLField(blank=True)
    role = models.CharField(max_length=120, blank=True)
    learners_taught = models.PositiveIntegerField(null=True, blank=True)
    is_current = models.BooleanField(default=True)

    class Meta:
        # Where they teach now first, since that is the question being asked.
        ordering = ["-is_current", "-created_at", "-id"]

    def __str__(self):
        return f"{self.display_name} ({'current' if self.is_current else 'past'})"

    @property
    def is_online(self):
        return self.platform in self.ONLINE_PLATFORMS

    @property
    def display_name(self):
        """What to call this entry: the organisation when it was given,
        otherwise the platform's own name."""
        return self.organization.strip() or self.get_platform_display()


class TeacherCredential(BaseModel):
    """One document attached to an application — a degree certificate, a
    resume, a teaching licence, a CPD certificate.

    The file is the point, so there is no "credential with no document": the
    row and the upload are created together and deleting the row is how a
    teacher removes the document.

    `QUALIFYING_TYPES` is the pair that actually satisfies the application. A
    certification or an award is worth attaching and neither is evidence of
    the same thing: a degree says somebody was taught, a resume says where
    they have worked, and an application carrying neither is one a reviewer
    cannot place at all.
    """

    class CredentialType(models.TextChoices):
        DEGREE = "DEGREE", "Degree"
        RESUME = "RESUME", "Resume / CV"
        CERTIFICATION = "CERTIFICATION", "Certification"
        LICENSE = "LICENSE", "Teaching Licence"
        AWARD = "AWARD", "Award"
        OTHER = "OTHER", "Other"

    #: Either of these satisfies the application; the rest are supporting.
    QUALIFYING_TYPES = (CredentialType.DEGREE, CredentialType.RESUME)

    onboarding = models.ForeignKey(
        TeacherOnboarding, on_delete=models.CASCADE, related_name="credentials"
    )
    credential_type = models.CharField(
        max_length=20, choices=CredentialType.choices, default=CredentialType.DEGREE
    )
    title = models.CharField(max_length=200)
    institution = models.CharField(max_length=200, blank=True)
    year_awarded = models.PositiveSmallIntegerField(null=True, blank=True)
    document = models.FileField(upload_to="teacher_onboarding/credentials/%Y/%m/")
    original_name = models.CharField(max_length=255, blank=True)
    file_size = models.PositiveIntegerField(null=True, blank=True)

    class Meta:
        ordering = ["-created_at", "-id"]

    def __str__(self):
        return f"{self.get_credential_type_display()}: {self.title}"

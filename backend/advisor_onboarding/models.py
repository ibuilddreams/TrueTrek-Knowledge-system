from django.conf import settings
from django.db import models

from common.models import BaseModel

from .verification import generate_verification_code


class AdvisorOnboarding(BaseModel):
    """One advisor's application to join the advisory council, reviewed by an admin.

    **An advisor is a `TEACHER`-role account carrying `is_advisor`**, which is
    what the whole advisory side of this codebase already means by the word
    (`advisor.permissions.IsActiveAdvisor`, `advisor.meetings.human_advisors`,
    `messaging.services.advisor_queryset`). This application does not invent a
    fourth role; what it adds is a way for somebody to *ask* for that flag and
    for an admin to grant it. `services.apply_to_profiles` is the only place it
    is ever turned on from here, and it happens exactly once, at approval.

    **A row existing is what makes an account need vetting**, exactly as
    `teacher_onboarding.TeacherOnboarding`'s does. The advisors an admin
    created, invited or seeded (`courses.management.commands._advisor_roster`)
    hold no row and are treated as already vouched for — which is why adding
    this feature takes nothing away from the council the client already has on
    the homepage.

    **A teacher who is already here may also apply**, and that is the one case
    where holding a row must *not* gate the account — see `Origin`. There are
    therefore exactly two places a row is created, one per origin:
    `services.start_onboarding_for_signup` (from the public signup form, via
    `users.SignupSerializer`) and `services.start_onboarding_for_teacher` (from
    the Faculty Portal). Nothing else creates one, and in particular no
    endpoint here creates one lazily on a GET: that would hand an application
    to every advisor an admin appointed the moment they opened a screen.

    **What an applicant has to produce is the point of the application**, and
    for an advisor it is deliberately *not* the same four things a teacher
    sends. A teacher is judged on being able to teach a subject; an advisor
    sits in a one-to-one video meeting with a student who may be a minor and
    answers questions about their money, their contracts, their health or their
    family. So the evidence is six kinds:

    * **a speciality** (`advisory_category`), because the council is a set of
      named seats and a student picks one by topic — an advisor with no
      speciality is somebody nobody knows what to ask;
    * **where they practise now** (`AdvisorPractice`), each entry carrying
      something a reviewer can open or look up — a firm profile, a company
      page, or a registration number on a public register. That is the one
      part of an application a reviewer can check against something the
      applicant does not control;
    * **a professional licence or a resume** (`AdvisorCredential`, see
      `QUALIFYING_TYPES`), because standing and track record are different
      claims and either one places the applicant while neither is optional;
    * **a video of their own face reading out `verification_code`**, which is
      what ties one recording to this application;
    * **an identity declaration** (`identity_declaration_accepted`), that the
      face is theirs and the documents are theirs;
    * **a safeguarding declaration** (`safeguarding_declaration_accepted`),
      which is the one requirement that has no counterpart on the teacher's
      application and is the reason this is a separate application rather than
      a checkbox on that one. A teacher works through recorded material and a
      classroom roster; an advisor meets one young person at a time, privately,
      on video. The declaration names that duty of care in words — the course
      catalog's own COH-103 framing — and is kept with the moment it was made,
      because what it is for is being produced later.

    None of this is a background check and none of it claims to be: required
    checks differ completely by country, profession and regulator, which is why
    one is **invited as a document** (`AdvisorCredential.BACKGROUND_CHECK`) and
    never stated as a universal rule. The check is a human reviewer holding six
    pieces of evidence that have to agree with each other, and
    `services.missing_requirements` refuses a submit short of any of them.

    The submitted details are stored here rather than written straight onto
    `instructors.InstructorProfile` / `users.UserProfile`, for the reason the
    teacher application stores its own copies: an application is **a snapshot
    an admin judged**, and an advisor editing their public profile a month
    later must not rewrite the thing that was approved.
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
        EXPERTISE = "EXPERTISE", "Speciality"
        PRACTICE = "PRACTICE", "Where You Practise"
        CREDENTIALS = "CREDENTIALS", "Credentials"
        VERIFICATION = "VERIFICATION", "Identity & Safeguarding"
        REVIEW = "REVIEW", "Review & Submit"

    class Origin(models.TextChoices):
        """How this application came to exist, which is what decides whether
        holding it *gates* the account or merely adds to it.

        The rest of this app reads a row's existence as "this account has not
        been vouched for" — that is what `has_unapproved_application` means and
        what `teacher_onboarding.services.can_teach` consults. That reading is
        right for `SIGNUP`, where the account exists *only* because somebody
        asked to join the council and nothing about them has been checked.

        It is exactly wrong for `EXISTING_TEACHER`. A teacher already on the
        platform has been vetted, may have courses, a roster and live classes,
        and is asking for an **additional** capability. Gating them on this row
        would take their own portal away the moment they opened the
        application, lock the rail behind them and refuse the course creation
        they were doing yesterday — so an upgrade application gates nothing,
        and the only thing approval changes for them is `is_advisor`.

        Both kinds are reviewed identically, by the same admin on the same
        queue, against the same six requirements. The origin travels onto that
        queue because it is a fact about the applicant worth knowing — somebody
        already teaching here has a history an admin can look at — never
        because it shortens the check.
        """

        SIGNUP = "SIGNUP", "Signed up as an advisor"
        EXISTING_TEACHER = "EXISTING_TEACHER", "Already teaching here"

    class Qualification(models.TextChoices):
        HIGH_SCHOOL = "HIGH_SCHOOL", "High School Diploma"
        ASSOCIATE = "ASSOCIATE", "Associate Degree"
        BACHELORS = "BACHELORS", "Bachelor's Degree"
        MASTERS = "MASTERS", "Master's Degree"
        DOCTORATE = "DOCTORATE", "Doctorate"
        PROFESSIONAL = "PROFESSIONAL", "Professional Qualification"
        OTHER = "OTHER", "Other"

    class Availability(models.TextChoices):
        """Roughly how much of their month an applicant is offering.

        Asked because an advisory seat that nobody can get a meeting with is
        worse than an empty one: a student picks an advisor from a roster and
        `advisor.AdvisorAvailability` turns their windows into bookable slots,
        so an admin approving somebody is deciding whether a real calendar
        will appear behind the name. It is a band rather than a number of
        hours because nobody can promise a figure months ahead, and a band is
        what the question is really asking.
        """

        LIGHT = "LIGHT", "An hour or two a month"
        REGULAR = "REGULAR", "A few hours a month"
        COMMITTED = "COMMITTED", "A few hours a week"
        FLEXIBLE = "FLEXIBLE", "As and when I am needed"

    #: Statuses in which the applicant still owns the application and may edit it.
    EDITABLE_STATUSES = (ApplicationStatus.DRAFT, ApplicationStatus.CHANGES_REQUESTED)
    #: Statuses that are sitting in the admin's queue.
    QUEUED_STATUSES = (ApplicationStatus.SUBMITTED, ApplicationStatus.UNDER_REVIEW)

    user = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="advisor_onboarding",
        limit_choices_to={"role": "TEACHER"},
    )
    status = models.CharField(
        max_length=20, choices=ApplicationStatus.choices, default=ApplicationStatus.DRAFT
    )
    # Where the applicant had got to in the wizard, so closing the browser and
    # signing in again resumes rather than restarts — the promise
    # `onboarding.OnboardingProgress.step` makes to students and
    # `TeacherOnboarding.step` makes to teachers.
    step = models.CharField(max_length=20, choices=Step.choices, default=Step.PROFILE)
    # Defaults to SIGNUP so every row written before this field existed keeps
    # the meaning it was created with — all of them came through the public
    # form — and so `start_onboarding_for_signup` needs no edit to stay right.
    # `services.start_onboarding_for_teacher` is the only thing that ever
    # writes the other value.
    origin = models.CharField(
        max_length=20, choices=Origin.choices, default=Origin.SIGNUP
    )

    # --- Step 1: professional profile ---
    headline = models.CharField(max_length=120, blank=True)
    bio = models.TextField(blank=True)
    # What they do and who for, right now. Two fields rather than one line of
    # prose because a reviewer reads them against the practice entries below:
    # an applicant whose headline says "Partner" and whose only current
    # practice is a company nobody can look up is the application to read
    # twice.
    current_role = models.CharField(max_length=120, blank=True)
    current_organization = models.CharField(max_length=200, blank=True)
    # Where in the world this advisor is, asked exactly as the student and
    # teacher applications ask it and stored the same way: the country as its
    # full name ("United States"), the state as its two-letter USPS code
    # ("GA"), both from `frontend/src/data/usStates.js`.
    #
    # **It is not a timezone and must not become one.** An advisor's
    # availability windows are wall-clock times on the programme's single
    # clock (`common.dates`, US Eastern) — see
    # `advisor.models.AdvisorAvailability` — so this tells a reviewer and the
    # team whereabouts somebody is, and decides nothing about how their hours
    # are read. Per-advisor zones are what leave an advisor and the student
    # they are meeting reading two different numbers for one appointment.
    country = models.CharField(max_length=100, blank=True)
    # Optional where the country is required, the rule both sibling
    # applications follow: a state narrows the answer rather than deciding it,
    # and an application drafted before this column existed must not stop
    # being submittable because a field appeared underneath it.
    state = models.CharField(max_length=2, blank=True)
    highest_qualification = models.CharField(
        max_length=20, choices=Qualification.choices, blank=True
    )
    years_of_experience = models.PositiveSmallIntegerField(null=True, blank=True)
    linkedin_url = models.URLField(blank=True)
    portfolio_url = models.URLField(blank=True)
    # An optional link to a video of them already speaking publicly — editorial,
    # not evidence, and the one video field that travels to
    # `InstructorProfile.intro_video_url` at approval. Deliberately *not* the
    # verification video below: a link points at something hosted elsewhere and
    # already recorded, and the identity check is about a recording made for
    # this application.
    public_video_url = models.URLField(blank=True)

    # --- Step 2: the seat they are applying for ---
    # One of `categories.ADVISORY_CATEGORIES`, validated in the serializer
    # rather than by model `choices` — see that module for why.
    advisory_category = models.CharField(max_length=120, blank=True)
    # ["Contract law", "NIL deals", ...] — a plain list for the same reason
    # `instructors.InstructorProfile.skills` is one: nothing queries into it.
    expertise = models.JSONField(default=list, blank=True)
    # How they would actually advise a young person. The part a reviewer reads
    # most closely, and the advisor's counterpart of a teacher's teaching
    # statement: it is where somebody who answers a sixteen-year-old's money
    # question by selling them something gives themselves away.
    advisory_statement = models.TextField(blank=True)
    availability = models.CharField(
        max_length=20, choices=Availability.choices, blank=True
    )

    # --- Step 5: identity and safeguarding (steps 3 and 4 are the related models) ---
    # The code the applicant reads aloud on camera. Generated when the row is
    # created and never rewritten, so the recording and the application are
    # tied together — see `verification.py`.
    verification_code = models.CharField(max_length=32, default=generate_verification_code)
    verification_video = models.FileField(
        upload_to="advisor_onboarding/verification/%Y/%m/", blank=True, null=True
    )
    verification_video_name = models.CharField(max_length=255, blank=True)
    verification_video_size = models.PositiveIntegerField(null=True, blank=True)
    # The applicant's own statement that the face is theirs and the documents
    # are theirs. Stored with its moment, because what it is for is being
    # produced later if an account turns out not to belong to who it claimed.
    identity_declaration_accepted = models.BooleanField(default=False)
    identity_declaration_accepted_at = models.DateTimeField(null=True, blank=True)
    # The duty-of-care statement. Separate from the identity one and required
    # separately, because they are two different things to agree to: one is
    # about who the applicant is, the other about how they will behave in a
    # private video call with somebody's child.
    safeguarding_declaration_accepted = models.BooleanField(default=False)
    safeguarding_declaration_accepted_at = models.DateTimeField(null=True, blank=True)

    # --- Review ---
    submitted_at = models.DateTimeField(null=True, blank=True)
    reviewed_at = models.DateTimeField(null=True, blank=True)
    reviewed_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="reviewed_advisor_onboardings",
        limit_choices_to={"role": "ADMIN"},
    )
    # Shown to the applicant verbatim, so it is written for them to read — it
    # is the whole of what "changes requested" or "rejected" means to them.
    review_notes = models.TextField(blank=True)

    class Meta:
        ordering = ["-submitted_at", "-created_at"]
        indexes = [models.Index(fields=["status", "-submitted_at"])]

    def __str__(self):
        return f"Advisor onboarding of {self.user} ({self.status})"

    @property
    def is_approved(self):
        return self.status == self.ApplicationStatus.APPROVED

    @property
    def is_editable(self):
        return self.status in self.EDITABLE_STATUSES

    @property
    def is_awaiting_review(self):
        return self.status in self.QUEUED_STATUSES

    @property
    def is_gating(self):
        """Whether holding this application is what stands between its owner
        and the portal.

        True only for a `SIGNUP` application — see `Origin`. Every gate in
        this app and the one in `teacher_onboarding` asks this rather than
        testing the status alone, so an existing teacher's upgrade application
        can never shut a door that was already open to them.
        """
        return self.origin == self.Origin.SIGNUP


class AdvisorPractice(BaseModel):
    """One place this applicant practises — a firm, a company, a club, their
    own practice.

    This is the only part of an application a reviewer can check **against
    something outside it**: a bio and a certificate are both things the
    applicant produced, while a firm's own people page, a company register
    entry or a regulator's licence lookup is a third party's record of them.

    So every entry has to be **checkable**, and
    `serializers.AdvisorPracticeWriteSerializer` enforces it: a row must carry
    either a `profile_url` a reviewer can open or a `registration_number` they
    can look up. Which of the two makes sense differs by profession — a
    lawyer, an accountant and a financial adviser are on public registers and
    may have no personal page, while a founder or a coach usually has the
    page and no register — and demanding the wrong one of a whole profession
    is how an application gets refused for the wrong reason. Demanding
    *neither* is worse: an entry a reviewer cannot check is worth no more than
    the bio.

    `organization` is always required, unlike `TeachingPlatform.organization`,
    because there is no advisor equivalent of "Udemy" — a platform's name says
    where a teacher teaches, while a professional is always somewhere with a
    name, including when that somewhere is their own practice.

    `is_current` is asked because the question is where they practise *now*: a
    partnership they left five years ago says something, but it does not say
    the same thing, and a reviewer should not have to guess which an entry is.
    """

    class PracticeType(models.TextChoices):
        FIRM = "FIRM", "Professional firm or practice"
        SELF_EMPLOYED = "SELF_EMPLOYED", "My own practice or consultancy"
        COMPANY = "COMPANY", "A company I work for"
        FOUNDER = "FOUNDER", "A business I founded"
        NONPROFIT = "NONPROFIT", "Nonprofit or charity"
        PUBLIC_SECTOR = "PUBLIC_SECTOR", "Public sector or government"
        ACADEMIA = "ACADEMIA", "University or research"
        SPORTS_ORG = "SPORTS_ORG", "Club, team or sports organisation"
        OTHER = "OTHER", "Somewhere else"

    onboarding = models.ForeignKey(
        AdvisorOnboarding, on_delete=models.CASCADE, related_name="practices"
    )
    practice_type = models.CharField(
        max_length=20, choices=PracticeType.choices, default=PracticeType.FIRM
    )
    organization = models.CharField(max_length=200)
    role = models.CharField(max_length=120)
    profile_url = models.URLField(blank=True)
    # A bar number, a CPA licence, an FCA or SEC reference, a company number —
    # whatever a reviewer can type into the register that issued it. Free text
    # rather than a structured field for the reason `regulator` is free text:
    # there are as many formats as there are registers, and a validation rule
    # written against one country's would silently refuse the rest.
    registration_number = models.CharField(max_length=120, blank=True)
    # Who issued it, which is what turns a number into something lookupable.
    regulator = models.CharField(max_length=200, blank=True)
    started_year = models.PositiveSmallIntegerField(null=True, blank=True)
    is_current = models.BooleanField(default=True)

    class Meta:
        # Where they practise now first, since that is the question being asked.
        ordering = ["-is_current", "-created_at", "-id"]

    def __str__(self):
        return f"{self.organization} ({'current' if self.is_current else 'past'})"

    @property
    def display_name(self):
        """What to call this entry on screen."""
        return self.organization.strip() or self.get_practice_type_display()

    @property
    def is_registered(self):
        """Whether this entry is checkable on a public register rather than a page."""
        return bool(self.registration_number.strip())


class AdvisorCredential(BaseModel):
    """One document attached to an application — a professional licence, a
    resume, a degree certificate, a background check.

    The file is the point, so there is no "credential with no document": the
    row and the upload are created together, and deleting the row is how an
    applicant removes the document.

    `QUALIFYING_TYPES` is the pair that actually satisfies the application, and
    it is deliberately **not** the teacher application's pair. There, a degree
    and a resume are the two: one says somebody was taught their subject, the
    other says where they have taught it. Here the equivalent pair is a
    **licence or registration** and a **resume** — because what makes somebody
    worth asking about contracts, tax or a torn ligament is either a regulator
    vouching for them right now or a career that shows the work, and a degree
    awarded twenty years ago says neither. A degree is still worth attaching
    and is still read; it simply cannot stand alone.

    `BACKGROUND_CHECK` is offered and never required. What a check is called,
    who may run one and whether an advisor needs one at all differ completely
    by country, profession and governing body — the catalog's own COH files say
    so about coaches — so asking for "a background check" as though it were one
    universal document would be asking most applicants for something that does
    not exist where they live. Uploading one is evidence; not having one is not
    a refusal, and an admin reads the application knowing which it is.
    """

    class CredentialType(models.TextChoices):
        LICENSE = "LICENSE", "Professional licence or registration"
        RESUME = "RESUME", "Resume / CV"
        DEGREE = "DEGREE", "Degree"
        CERTIFICATION = "CERTIFICATION", "Certification"
        BACKGROUND_CHECK = "BACKGROUND_CHECK", "Background check"
        AWARD = "AWARD", "Award"
        OTHER = "OTHER", "Other"

    #: Either of these satisfies the application; the rest are supporting.
    QUALIFYING_TYPES = (CredentialType.LICENSE, CredentialType.RESUME)

    onboarding = models.ForeignKey(
        AdvisorOnboarding, on_delete=models.CASCADE, related_name="credentials"
    )
    credential_type = models.CharField(
        max_length=20, choices=CredentialType.choices, default=CredentialType.LICENSE
    )
    title = models.CharField(max_length=200)
    institution = models.CharField(max_length=200, blank=True)
    year_awarded = models.PositiveSmallIntegerField(null=True, blank=True)
    document = models.FileField(upload_to="advisor_onboarding/credentials/%Y/%m/")
    original_name = models.CharField(max_length=255, blank=True)
    file_size = models.PositiveIntegerField(null=True, blank=True)

    class Meta:
        ordering = ["-created_at", "-id"]

    def __str__(self):
        return f"{self.get_credential_type_display()}: {self.title}"

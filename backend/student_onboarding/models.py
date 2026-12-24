from datetime import date

from django.conf import settings
from django.db import models

from common.models import BaseModel

from .verification import generate_verification_code

#: The age at which this application stops asking for a parent or guardian.
#:
#: Deliberately **one number, set at the higher of the common ones**, and not
#: an attempt to model anybody's law. What counts as a minor, who may consent
#: on their behalf and at what age differ by country and sometimes by state —
#: the catalog's own COH and CN files say so about everything from safeguarding
#: duties to contracts — so a per-country table here would be a claim this
#: codebase cannot stand behind and would get wrong quietly. Eighteen is the
#: threshold at which *we* stop requiring a guardian; a seventeen-year-old in a
#: country that would call them an adult is asked for one anyway, which errs in
#: the only direction that is safe. Nothing stops an applicant over it adding
#: one, and `missing_requirements` says so in words.
AGE_OF_MAJORITY = 18


class StudentOnboarding(BaseModel):
    """One student's application to join Cool Nerdz, reviewed by an admin.

    **Not to be confused with the `onboarding` app** (`OnboardingProgress`),
    which is the pathway questionnaire — a signed-in student answering
    questions so the product can recommend a bundle, with nothing to approve
    and nobody reading it. This is the application that comes *before* that:
    somebody asking to be let in, and a person deciding. The two run in that
    order, and `frontend/.../StudentOnboardingGate` is what keeps them in it —
    the questionnaire ends in a purchase, and an applicant nobody has approved
    yet must not be walked up to a checkout they would be refused at.

    **A row existing is what makes an account need vetting**, exactly as
    `teacher_onboarding.TeacherOnboarding`'s and
    `advisor_onboarding.AdvisorOnboarding`'s do. `users.SignupSerializer`
    creates one for somebody who signed themselves up as a student through the
    public form, and that is the only place one is ever created. Every other
    student holds none and is treated as already vouched for: the ones an
    admin created (`CreateStudentSerializer`), the ones an admin invited
    (`users.invitations`), the ones `seeddata` makes, and the ones who came in
    through Google sign-in, which has no form to ask the question on. That is
    why adding this feature took nothing away from a single student who was
    already learning here, and why `services.get_onboarding` is a lookup that
    404s rather than a `get_or_create` — a lazy create on a student's own GET
    would lock an admin-enrolled student out of a course they had paid for the
    moment they opened a screen.

    **What an applicant has to produce is the point of the application**, and
    for a student it is deliberately not the teacher's four or the advisor's
    six. A teacher is judged on being able to teach a subject and an advisor on
    being safe to put alone with a young person; a student is neither. What a
    reviewer is deciding here is whether this is a real young person, who they
    say they are, with somebody responsible behind them, who has understood how
    people behave in a room full of other people's children. So the evidence is
    seven kinds, one of which has no counterpart on either sibling:

    * **who they are** — a date of birth above all, because it is what decides
      whether a guardian is required, and the rest of the application reads
      differently depending on the answer;
    * **where they study now** (`school_name`, `school_type`, `grade_level`),
      on the catalog's own grade axis so the answer means the same thing here
      and in the curriculum filter;
    * **why they are applying** (`interest_pathway`, `goals`,
      `personal_statement`), which is the part a reviewer reads most closely
      and the only part written in the applicant's own voice;
    * **a parent or guardian** (`StudentGuardian`), *required while the
      applicant is under `AGE_OF_MAJORITY`* — this is the requirement neither
      the teacher nor the advisor application has, and it is the reason this is
      a third application rather than a checkbox on either. For a minor it is
      also where the *identity* evidence lives: the adult ticks a
      confirmation, attaches their own photo ID and writes a line to the
      review team, and the child is asked for no document of their own;
    * **a government ID**, and only from an applicant over
      `AGE_OF_MAJORITY` (`StudentDocument.QUALIFYING_TYPES`) — one document,
      no school paperwork, because a minor has no such ID and the adult
      behind them carries that half;
    * **a video of their own face reading out `verification_code`**, which is
      what ties one recording to this application and, here, is also the only
      thing in it that answers whether the applicant is a young person at all;
    * **two declarations** — that the video and documents are theirs
      (`identity_declaration_accepted`), and the community commitment
      (`conduct_declaration_accepted`), which is this application's
      counterpart of the advisor's safeguarding one and is written from the
      other side of the same relationship.

    **None of this is identity verification and none of it claims to be.** The
    check is a human reviewer holding seven pieces of evidence that have to
    agree with each other, and `services.missing_requirements` refuses a
    submit short of any of them that applies.

    The submitted details are stored here rather than written straight onto
    `users.UserProfile` for the reason both siblings store their own copies: an
    application is **a snapshot an admin judged**, and a student editing their
    profile a month later must not rewrite the thing that was approved.
    """

    class ApplicationStatus(models.TextChoices):
        DRAFT = "DRAFT", "Draft"
        SUBMITTED = "SUBMITTED", "Submitted"
        UNDER_REVIEW = "UNDER_REVIEW", "Under Review"
        CHANGES_REQUESTED = "CHANGES_REQUESTED", "Changes Requested"
        APPROVED = "APPROVED", "Approved"
        REJECTED = "REJECTED", "Rejected"

    class Step(models.TextChoices):
        """Seven, not the siblings' six.

        The number is a property of what is asked for rather than a house
        style: a student application asks for one more kind of thing than an
        advisor's — somebody responsible behind them — and folding the
        guardian into another step would bury the one requirement that makes
        this application different.
        """

        PROFILE = "PROFILE", "About You"
        EDUCATION = "EDUCATION", "School"
        GOALS = "GOALS", "Why You're Applying"
        GUARDIAN = "GUARDIAN", "Parent or Guardian"
        DOCUMENTS = "DOCUMENTS", "Documents"
        VERIFICATION = "VERIFICATION", "Identity & Commitment"
        REVIEW = "REVIEW", "Review & Submit"

    class SchoolType(models.TextChoices):
        """Where the applicant studies, in the shapes young people actually
        answer with.

        `HOMESCHOOL` and `NOT_IN_SCHOOL` are both here on purpose. A catalog
        whose Adult band is career pivots, redundancy and retirement
        (`CN-601`…) has readers who left school decades ago, and the Cool Nerds
        academy publishes for Undergraduate, Graduate School and Adult as well
        as Grades 4–12 — so "which school?" is a question some genuine
        applicants have no answer to, and a list that assumed one would refuse
        them for being the reader the catalog was written for.
        """

        PUBLIC = "PUBLIC", "Public school"
        PRIVATE = "PRIVATE", "Private school"
        CHARTER = "CHARTER", "Charter or magnet school"
        HOMESCHOOL = "HOMESCHOOL", "Homeschooled"
        ONLINE = "ONLINE", "Online school"
        COLLEGE = "COLLEGE", "College or university"
        VOCATIONAL = "VOCATIONAL", "Vocational or technical"
        NOT_IN_SCHOOL = "NOT_IN_SCHOOL", "Not in school right now"
        OTHER = "OTHER", "Something else"

    class Commitment(models.TextChoices):
        """Roughly how much of their week the applicant is offering.

        A band rather than a number of hours, for the reason
        `AdvisorOnboarding.Availability` is one: nobody can promise a figure
        months ahead, and a band is what the question is really asking. It is
        read as context rather than as a bar — a student with an hour a week is
        not a worse applicant, and nothing in `missing_requirements` compares
        the answer against anything.
        """

        LIGHT = "LIGHT", "An hour or two a week"
        REGULAR = "REGULAR", "A few hours a week"
        COMMITTED = "COMMITTED", "Most days"
        FLEXIBLE = "FLEXIBLE", "It changes week to week"

    #: Statuses in which the applicant still owns the application and may edit it.
    EDITABLE_STATUSES = (ApplicationStatus.DRAFT, ApplicationStatus.CHANGES_REQUESTED)
    #: Statuses that are sitting in the admin's queue.
    QUEUED_STATUSES = (ApplicationStatus.SUBMITTED, ApplicationStatus.UNDER_REVIEW)

    user = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="student_onboarding",
        limit_choices_to={"role": "STUDENT"},
    )
    status = models.CharField(
        max_length=20, choices=ApplicationStatus.choices, default=ApplicationStatus.DRAFT
    )
    # Where the applicant had got to in the wizard, so closing the browser and
    # signing in again resumes rather than restarts — the promise
    # `onboarding.OnboardingProgress.step` makes about the questionnaire and
    # both sibling applications make about themselves.
    step = models.CharField(max_length=20, choices=Step.choices, default=Step.PROFILE)

    # --- Step 1: about you ---
    # The single most load-bearing field on the application: `is_minor` reads
    # it, and `missing_requirements` asks for a guardian on the strength of the
    # answer. Nullable because a draft starts empty, required before submit.
    date_of_birth = models.DateField(null=True, blank=True)
    phone_number = models.CharField(max_length=20, blank=True)
    city = models.CharField(max_length=100, blank=True)
    # The two-letter USPS code ("GA"), not the spelled-out name: the browser
    # offers `frontend/src/data/usStates.js`' list and stores its `code`, which
    # is the same thing the store checkout keeps and what the address lookup
    # already resolves a region to. Short so the column cannot quietly become
    # a second place somebody writes a country.
    #
    # Optional, like `city` and unlike `country`: `missing_requirements` asks
    # for the country because what a young person is pointed at about money,
    # school and work turns on it, while a state narrows that and blocks
    # nobody — an application drafted before this field existed must not stop
    # being submittable because a column was added underneath it.
    state = models.CharField(max_length=2, blank=True)
    country = models.CharField(max_length=100, blank=True)
    # Their own words about themselves. Short on purpose compared with a
    # teacher's bio — this may be a nine-year-old writing.
    about = models.TextField(blank=True)

    # --- Step 2: school ---
    school_name = models.CharField(max_length=200, blank=True)
    school_type = models.CharField(max_length=20, choices=SchoolType.choices, blank=True)
    # On `courses.grades`' integer axis (Grade 1-12, then UNDERGRADUATE,
    # GRADUATE_SCHOOL and ADULT), validated in the serializer against
    # `options.VALID_GRADES` rather than by model `choices` — see that module.
    # A SmallIntegerField rather than a positive one because that axis really
    # does run below zero (Pre-K is -1), and a column that could not store the
    # axis would be a column that disagreed with it.
    grade_level = models.SmallIntegerField(null=True, blank=True)
    expected_graduation_year = models.PositiveSmallIntegerField(null=True, blank=True)
    # A sport and position, a subject, an instrument, a business they are
    # trying to start. Free text and optional, because the catalog has six
    # audiences and no list of them would fit the next applicant.
    current_focus = models.CharField(max_length=200, blank=True)

    # --- Step 3: why they are applying ---
    # One of `options.interest_options()` — a published pathway's own name, or
    # "not sure yet". Validated in the serializer so renaming a pathway does
    # not demand a migration of this app; see `options.py`.
    interest_pathway = models.CharField(max_length=255, blank=True)
    # ["Get recruited", "Start a business", ...] — a plain list for the same
    # reason `AdvisorOnboarding.expertise` is one: nothing queries into it.
    goals = models.JSONField(default=list, blank=True)
    # The part a reviewer reads most closely, and the only part of the
    # application in the applicant's own voice.
    personal_statement = models.TextField(blank=True)
    weekly_commitment = models.CharField(
        max_length=20, choices=Commitment.choices, blank=True
    )

    # --- Step 4: parent or guardian (the rows are `StudentGuardian`) ---
    # The applicant's statement that a named adult has read the commitment and
    # agrees to them joining. Stored with its moment, because what it is for is
    # being produced later.
    #
    # **What this is, honestly**: it is the *applicant* saying their guardian
    # agrees, not the guardian signing anything — a checkbox in a browser
    # cannot tell who ticked it, and pretending otherwise would be the one
    # claim this application must not make. What makes it worth having is the
    # guardian's own email beside it, on a row the serializer refuses to let
    # match the applicant's own address: a reviewer can write to a real adult
    # and ask.
    guardian_consent_accepted = models.BooleanField(default=False)
    guardian_consent_accepted_at = models.DateTimeField(null=True, blank=True)

    # --- Step 6: identity and commitment ---
    # The code the applicant reads aloud on camera. Generated when the row is
    # created and never rewritten, so the recording and the application are
    # tied together — see `verification.py`.
    verification_code = models.CharField(max_length=32, default=generate_verification_code)
    verification_video = models.FileField(
        upload_to="student_onboarding/verification/%Y/%m/", blank=True, null=True
    )
    verification_video_name = models.CharField(max_length=255, blank=True)
    verification_video_size = models.PositiveIntegerField(null=True, blank=True)
    identity_declaration_accepted = models.BooleanField(default=False)
    identity_declaration_accepted_at = models.DateTimeField(null=True, blank=True)
    # The community commitment — this application's counterpart of the
    # advisor's safeguarding declaration, written from the other side of the
    # same relationship. Separate from the identity one and required
    # separately, because they are two different things to agree to: one is
    # about who the applicant is, the other about how they will behave around
    # other people's children.
    conduct_declaration_accepted = models.BooleanField(default=False)
    conduct_declaration_accepted_at = models.DateTimeField(null=True, blank=True)

    # --- Automated ID + face gate (Gemini) --------------------------------
    # Front/back must be the same card, and the face scan must match the ID
    # portrait, before a minor's guardian evidence or an adult's own ID path
    # can proceed. Hashes tie the pass to the exact files that were checked.
    identity_match_passed = models.BooleanField(default=False)
    identity_match_same_card = models.BooleanField(default=False)
    identity_match_face = models.BooleanField(default=False)
    identity_match_reason = models.TextField(blank=True)
    identity_match_front_sha256 = models.CharField(max_length=64, blank=True)
    identity_match_back_sha256 = models.CharField(max_length=64, blank=True)
    identity_match_face_sha256 = models.CharField(max_length=64, blank=True)
    identity_match_at = models.DateTimeField(null=True, blank=True)

    # Didit session for an adult applicant. ID photos and the selfie stay in
    # Didit; this row keeps the session id and the decision only.
    didit_session_id = models.CharField(max_length=64, blank=True)
    didit_status = models.CharField(max_length=32, blank=True)
    didit_verified_at = models.DateTimeField(null=True, blank=True)

    # --- Review ---
    submitted_at = models.DateTimeField(null=True, blank=True)
    reviewed_at = models.DateTimeField(null=True, blank=True)
    reviewed_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="reviewed_student_onboardings",
        limit_choices_to={"role": "ADMIN"},
    )
    # Shown to the applicant verbatim, so it is written for them to read — and
    # here it may be read by a child, which is worth an admin remembering.
    review_notes = models.TextField(blank=True)

    class Meta:
        ordering = ["-submitted_at", "-created_at"]
        indexes = [models.Index(fields=["status", "-submitted_at"])]

    def __str__(self):
        return f"Student onboarding of {self.user} ({self.status})"

    @property
    def age(self):
        """How old the applicant is today, or None if they have not said.

        Computed rather than stored, and computed *now* rather than at submit:
        an application drafted over several weeks can cross a birthday, and the
        question a reviewer is answering — does this person need a guardian — is
        a question about today.
        """
        if not self.date_of_birth:
            return None
        today = date.today()
        had_birthday = (today.month, today.day) >= (
            self.date_of_birth.month,
            self.date_of_birth.day,
        )
        return today.year - self.date_of_birth.year - (0 if had_birthday else 1)

    @property
    def is_minor(self):
        """Whether this application must carry a guardian.

        **An unanswered date of birth counts as a minor.** The catalog's own
        reader is frequently a child, so the safe default when we do not know
        is the one that asks for an adult rather than the one that waives the
        requirement — and the date is required before submit anyway, so this
        only ever decides what a half-filled draft's checklist says.
        """
        age = self.age
        return age is None or age < AGE_OF_MAJORITY

    @property
    def is_approved(self):
        return self.status == self.ApplicationStatus.APPROVED

    @property
    def is_editable(self):
        return self.status in self.EDITABLE_STATUSES

    @property
    def is_awaiting_review(self):
        return self.status in self.QUEUED_STATUSES


class StudentGuardian(BaseModel):
    """A parent, guardian or responsible adult behind this applicant.

    **The requirement neither sibling application has**, and the reason this is
    a third application rather than a checkbox on one of theirs. A teacher is
    an adult vouching for themselves and an advisor is an adult being vetted; a
    student may be nine years old, and the question of who is responsible for
    them is not one the applicant can answer alone.

    It is also the only part of a student's application a reviewer can check
    **against somebody who is not the applicant**. A bio, a transcript and a
    video are all things the applicant produced or could have produced; a
    guardian's own email address is an inbox they do not control, which is why
    `email` is required and why
    `serializers.StudentGuardianWriteSerializer` refuses one that matches the
    applicant's own. An application whose "parent" reads at the applicant's own
    address is the one thing in this whole flow that is trivially faked and
    trivially caught.

    `relationship` is asked rather than assumed because the adult responsible
    for a young person is very often not a parent — the catalog's own CN-618
    and CN-620 are written against exactly that assumption — and a reviewer
    reading "Grandparent" or "Carer" is reading a fact rather than an
    irregularity.

    `is_primary` is who the team writes to first. Exactly one row carries it,
    kept that way by `services.set_primary_guardian`, because "contact the
    parent" has to resolve to one address and a list of three equals is a list
    nobody acts on.
    """

    class Relationship(models.TextChoices):
        PARENT = "PARENT", "Parent"
        STEP_PARENT = "STEP_PARENT", "Step-parent"
        GUARDIAN = "GUARDIAN", "Legal guardian"
        GRANDPARENT = "GRANDPARENT", "Grandparent"
        SIBLING = "SIBLING", "Adult sibling"
        CARER = "CARER", "Carer or foster carer"
        OTHER = "OTHER", "Another responsible adult"

    onboarding = models.ForeignKey(
        StudentOnboarding, on_delete=models.CASCADE, related_name="guardians"
    )
    full_name = models.CharField(max_length=200)
    relationship = models.CharField(
        max_length=20, choices=Relationship.choices, default=Relationship.PARENT
    )
    # Required, and the whole reason this row is evidence rather than a note —
    # see the class docstring.
    email = models.EmailField()
    phone_number = models.CharField(max_length=20, blank=True)
    # Whether the applicant lives with them. Asked because a guardian at
    # another address is ordinary (CN-608's co-parenting reader) and a reviewer
    # should not have to guess which an entry is.
    lives_with_student = models.BooleanField(default=True)
    is_primary = models.BooleanField(default=False)

    # --- What the adult themselves produces (Dec 2026) --------------------
    # **For a minor applicant the evidence is the guardian's, not the
    # child's.** A nine-year-old has no government ID and no checkable
    # paperwork of their own, so asking them for a school record proved the
    # thing that mattered least; what a reviewer actually needs to know is
    # that a real, identifiable adult is standing behind this application and
    # knows they are. So the adult ticks the confirmation below, attaches
    # front *and* back of their own photo ID, records a short face video, and
    # writes a line in their own words — `services.missing_requirements`
    # asks a minor's application for all of that and asks it for no student
    # document at all. A reviewer checks the face against the ID; nothing
    # here is matched automatically.
    #
    # Nullable and blank throughout because an adult applicant may add
    # somebody purely to keep them in the loop, and nothing is required of
    # that entry.
    identity_confirmed = models.BooleanField(default=False)
    identity_confirmed_at = models.DateTimeField(null=True, blank=True)
    id_document = models.FileField(
        upload_to="student_onboarding/guardian_ids/%Y/%m/", blank=True, null=True
    )
    id_document_name = models.CharField(max_length=255, blank=True)
    id_document_size = models.PositiveIntegerField(null=True, blank=True)
    # Back of the same ID. Required with the front for a minor's verified
    # adult — a single side is not enough for a reviewer to check the card.
    id_document_back = models.FileField(
        upload_to="student_onboarding/guardian_ids/%Y/%m/", blank=True, null=True
    )
    id_document_back_name = models.CharField(max_length=255, blank=True)
    id_document_back_size = models.PositiveIntegerField(null=True, blank=True)
    # Short face video of the adult. Paired with the ID photos so a reviewer
    # can see that the person on the card is the person in the room. Same
    # upload rules as the application's verification video
    # (`teacher_onboarding.validators.validate_verification_video`).
    face_video = models.FileField(
        upload_to="student_onboarding/guardian_faces/%Y/%m/", blank=True, null=True
    )
    face_video_name = models.CharField(max_length=255, blank=True)
    face_video_size = models.PositiveIntegerField(null=True, blank=True)
    # The adult's own words to the review team. Asked for rather than optional
    # prose for a reason: it is the one part of a minor's application written
    # by somebody the applicant does not control, so a reviewer reading it is
    # reading evidence rather than decoration.
    verification_comment = models.TextField(blank=True)
    # Set when Gemini confirmed same-card + face match for this adult's
    # uploads (copied from the application draft at create time).
    identity_match_passed = models.BooleanField(default=False)
    identity_match_same_card = models.BooleanField(default=False)
    identity_match_face = models.BooleanField(default=False)
    identity_match_reason = models.TextField(blank=True)
    identity_match_at = models.DateTimeField(null=True, blank=True)
    # Didit session for this adult. A parent who already passed can cover
    # another child on the same email without a second paid check.
    didit_session_id = models.CharField(max_length=64, blank=True)
    didit_status = models.CharField(max_length=32, blank=True)
    didit_verified_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        # Who we write to first, first.
        ordering = ["-is_primary", "created_at", "id"]

    def __str__(self):
        return f"{self.full_name} ({self.get_relationship_display()})"

    @property
    def display_name(self):
        """What to call this entry on screen."""
        return self.full_name.strip() or self.get_relationship_display()

    @property
    def has_id_document(self):
        """Whether this adult attached the front of their own photo ID.

        A FileField left alone stores NULL here and an emptied one stores the
        empty string, so both have to be read as "no file" — a check that
        only looked for NULL would count a cleared upload as evidence.
        """
        return bool(self.id_document)

    @property
    def has_id_document_back(self):
        """Whether this adult attached the back of their own photo ID."""
        return bool(self.id_document_back)

    @property
    def has_face_video(self):
        """Whether this adult recorded the short face video."""
        return bool(self.face_video)

    @property
    def is_verified_adult(self):
        """Whether this entry is the piece of evidence a minor's application
        needs: an adult who confirmed it is them, attached front *and* back
        of their ID, and recorded a face video.

        All of it together, because any piece alone proves nothing — a tick
        with no document is a claim, a single side of an ID is incomplete,
        and a face with no ID may not be the person on the card. A reviewer
        still checks that the face and the ID agree; nothing here is matched
        automatically.
        """
        from .didit import didit_configured

        if didit_configured():
            return self.identity_confirmed and self.didit_status == "Approved"
        return (
            self.identity_confirmed
            and self.has_id_document
            and self.has_id_document_back
            and self.has_face_video
            and self.identity_match_passed
        )


class StudentDocument(BaseModel):
    """One document attached to a student's application.

    The file is the point, so there is no "document with no file": the row and
    the upload are created together, and deleting the row is how an applicant
    removes the document.

    **`QUALIFYING_TYPES` is one thing, and only an adult applicant is asked
    for it** (Dec 2026). This used to be proof of enrollment or a transcript,
    asked of every applicant, and that was answering the wrong question twice
    over. What a reviewer is deciding is whether this is a real person who is
    who they say they are — not whether they are enrolled somewhere, which the
    applicant has already told us and which a school record from another
    country proves to nobody here. So an applicant over `AGE_OF_MAJORITY`
    attaches **front and back of a government ID, driver's license or
    passport** (phone photos are fine) and then a face video a reviewer
    checks against that ID — and an applicant under it attaches **nothing
    at all**: a minor has no such document, and the identifiable adult
    behind them carries that half of the evidence instead
    (`StudentGuardian.id_document` / back / face).

    The education types below are kept on the enum rather than dropped
    because applications already hold rows carrying them — deleting a choice
    would leave a reviewer reading a blank label over a real upload — and
    because an applicant with something genuinely worth attaching may still
    do so. None of them is required of anybody.
    """

    class DocumentType(models.TextChoices):
        GOVERNMENT_ID = "GOVERNMENT_ID", "Government ID or driver's license"
        ENROLLMENT = "ENROLLMENT", "Proof of enrollment or school ID"
        TRANSCRIPT = "TRANSCRIPT", "Transcript or report card"
        RECOMMENDATION = "RECOMMENDATION", "Letter of recommendation"
        CERTIFICATE = "CERTIFICATE", "Certificate or award"
        PORTFOLIO = "PORTFOLIO", "Portfolio or work sample"
        OTHER = "OTHER", "Other"

    #: What satisfies an adult applicant's ID requirement. Front *and* back
    #: are required — see `is_complete_id`. A minor is asked for no document
    #: of their own — see the class docstring.
    QUALIFYING_TYPES = (DocumentType.GOVERNMENT_ID,)

    onboarding = models.ForeignKey(
        StudentOnboarding, on_delete=models.CASCADE, related_name="documents"
    )
    document_type = models.CharField(
        max_length=20, choices=DocumentType.choices, default=DocumentType.ENROLLMENT
    )
    title = models.CharField(max_length=200)
    # The school, club or body it came from. Named `institution` rather than
    # `school` because an award or a recommendation often comes from neither.
    institution = models.CharField(max_length=200, blank=True)
    year_awarded = models.PositiveSmallIntegerField(null=True, blank=True)
    # Front of the card (or the photo page of a passport).
    document = models.FileField(upload_to="student_onboarding/documents/%Y/%m/")
    original_name = models.CharField(max_length=255, blank=True)
    file_size = models.PositiveIntegerField(null=True, blank=True)
    # Back of the same card. Required for a qualifying government ID so a
    # reviewer has both sides when they check the face video against it —
    # the same pair a parent uploads on `StudentGuardian`.
    document_back = models.FileField(
        upload_to="student_onboarding/documents/%Y/%m/", blank=True, null=True
    )
    document_back_name = models.CharField(max_length=255, blank=True)
    document_back_size = models.PositiveIntegerField(null=True, blank=True)

    class Meta:
        ordering = ["-created_at", "-id"]

    def __str__(self):
        return f"{self.get_document_type_display()}: {self.title}"

    @property
    def has_document_back(self):
        return bool(self.document_back)

    @property
    def is_complete_id(self):
        """Front and back of a qualifying government ID — what an adult must send."""
        return (
            self.document_type in self.QUALIFYING_TYPES
            and bool(self.document)
            and self.has_document_back
        )

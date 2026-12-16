"""Application lifecycle: draft -> submitted -> reviewed, and what approval unlocks.

Shaped exactly like `teacher_onboarding.services`, which is the module to read
alongside this one: the two applications answer the same questions in the same
order, and keeping the shape identical is what lets one portal gate, one
status query and one review queue pattern serve both.

Everything that decides *whether* an account is vetted lives here, so the
permission class, the serializers, the views and `users.SignupSerializer` all
read the same answer rather than each re-deriving it from a status string.
"""

from django.conf import settings
from django.contrib.auth import get_user_model
from common.mail import send_branded_mail
from django.db import transaction
from django.utils import timezone

from notifications.services import create_notifications_for_users

from .models import AdvisorOnboarding

UserModel = get_user_model()

#: How much an applicant has to write before an admin has anything to judge.
#: Short enough to be one honest paragraph, long enough that "I know about
#: money" doesn't reach the queue.
MIN_BIO_LENGTH = 100
#: Longer than the teacher application's equivalent, and deliberately so: this
#: is the answer that says how somebody would speak to a sixteen-year-old
#: about their contract, their money or their injury, and it is the single
#: thing a reviewer reads most closely.
MIN_ADVISORY_STATEMENT_LENGTH = 120

MAX_BIO_LENGTH = 4000
MAX_ADVISORY_STATEMENT_LENGTH = 2000
MAX_EXPERTISE_ITEMS = 12
MAX_EXPERTISE_LENGTH = 40
MAX_CREDENTIALS = 10
#: Enough to cover somebody with a firm, their own practice and two board
#: seats, without turning the review into a reading exercise.
MAX_PRACTICES = 8


# --------------------------------------------------------------------------
# Who needs reviewing, and who is cleared
# --------------------------------------------------------------------------

def get_onboarding(user):
    """The application for this user, or None if the account never needed one.

    An advisor is a TEACHER-role account (see `AdvisorOnboarding`'s
    docstring), so this asks the same question `teacher_onboarding` does — and
    gives the same answer, None, for every advisor an admin created, invited
    or seeded.
    """
    if not getattr(user, "is_teacher", False):
        return None
    return AdvisorOnboarding.objects.filter(user=user).first()


def start_onboarding_for_signup(user):
    """Creates the DRAFT application that makes a self-signed-up advisor
    subject to review. The only caller is `users.SignupSerializer`.

    **A `SIGNUP` row gates the account**: nothing about this person has been
    checked, so until an admin approves it they hold the application and
    little else. `start_onboarding_for_teacher` below is the other door, and
    the only other place a row is ever created.

    The applicant-facing endpoints look an application up and 404 when there
    isn't one, rather than creating it on demand: `has_unapproved_application`
    reads a gating row's existence as "this account has not been vouched for",
    so a lazy get-or-create would mean an advisor an admin appointed being
    locked out by the act of opening a screen.
    """
    return AdvisorOnboarding.objects.create(
        user=user,
        status=AdvisorOnboarding.ApplicationStatus.DRAFT,
        origin=AdvisorOnboarding.Origin.SIGNUP,
    )


def can_apply_as_advisor(user):
    """Whether this account may open an advisor application from the portal.

    Four things have to be true, and each refuses a different person for its
    own reason:

    * they are a **teacher** — an advisor is a TEACHER-role account carrying
      `is_advisor` (see `AdvisorOnboarding`), so there is no advisor
      application for a student or an admin to fill in;
    * they are **not already an advisor** — the flag is the thing being
      applied for, and offering the form to somebody who holds it would ask
      them to be reviewed for what they already have;
    * they **hold no application already** — the row is a OneToOne and the one
      they have is the one to go back to, whatever state it is in. A rejected
      application is reopened by an admin (CHANGES_REQUESTED), not by starting
      a second one, which is the same rule the teacher queue follows;
    * they are a **vouched-for teacher** (`teacher_onboarding.can_teach`) —
      somebody whose own teaching application has not been decided yet has not
      been checked by anybody, and letting them open a second application
      alongside it would put two undecided applications from one unverified
      account in front of two reviewers.

    Admins are excluded deliberately rather than by accident: they are not
    TEACHER-role accounts, they do not use the Faculty Portal, and
    `can_advise` already lets them through every advisory door.
    """
    if not (user and user.is_authenticated):
        return False
    if not getattr(user, "is_teacher", False):
        return False
    if getattr(user, "is_advisor", False):
        return False
    if AdvisorOnboarding.objects.filter(user=user).exists():
        return False

    # Imported here rather than at module scope for the reason that app
    # imports this one from inside a function: `advisor_onboarding` already
    # depends on `teacher_onboarding`'s validators and verification module, and
    # the two services modules calling each other at import time is a cycle
    # waiting to happen.
    from teacher_onboarding.services import can_teach

    return can_teach(user)


def start_onboarding_for_teacher(user):
    """Opens an advisor application for a teacher who is already here.

    The second of the two places a row is created, and the one whose row
    **gates nothing** (`AdvisorOnboarding.Origin`): this account was vetted as
    a teacher, may be running courses and live classes today, and is asking for
    an additional capability. Approval grants `is_advisor` and that is the
    whole of what changes; a refusal leaves them exactly as they were.

    Returns `None` when the account may not apply, so the view answers with
    its own sentence rather than this module raising for a case that is
    ordinary (an advisor opening the screen out of curiosity).

    The draft is seeded from the profile the teacher already maintains — the
    mirror image of `apply_to_profiles`, which fills an approved advisor's
    empty profile fields from their application. Nothing that counts as
    *evidence* is ever prefilled: the places they practise, the documents, the
    video and both declarations are the application, and they start empty.
    """
    if not can_apply_as_advisor(user):
        return None

    onboarding = AdvisorOnboarding.objects.create(
        user=user,
        status=AdvisorOnboarding.ApplicationStatus.DRAFT,
        origin=AdvisorOnboarding.Origin.EXISTING_TEACHER,
    )
    _prefill_from_profiles(onboarding)
    return onboarding


def _prefill_from_profiles(onboarding):
    """Copies what the teacher has already told us onto a fresh draft.

    Only the editorial half of step one, and only where the application's own
    field is still blank — which, on a row created a line ago, is all of them.
    They still see every value on the step that asked for it and still press
    Save, so an admin is never reading copy the applicant did not look at, and
    `missing_requirements` still judges it: a two-word profile bio does not
    satisfy `MIN_BIO_LENGTH` merely because it was carried over.
    """
    user = onboarding.user
    instructor_profile = getattr(user, "instructor_profile", None)
    user_profile = getattr(user, "profile", None)

    updates = {}
    if instructor_profile is not None:
        if instructor_profile.headline:
            updates["headline"] = instructor_profile.headline[:120]
        if instructor_profile.linkedin_url:
            updates["linkedin_url"] = instructor_profile.linkedin_url
        expertise = [
            str(skill).strip()[:MAX_EXPERTISE_LENGTH]
            for skill in (instructor_profile.skills or [])
            if str(skill).strip()
        ][:MAX_EXPERTISE_ITEMS]
        if expertise:
            updates["expertise"] = expertise
    if user_profile is not None:
        if getattr(user_profile, "bio", ""):
            updates["bio"] = user_profile.bio[:MAX_BIO_LENGTH]
        if getattr(user_profile, "website", ""):
            updates["portfolio_url"] = user_profile.website
        if getattr(user_profile, "country", ""):
            updates["country"] = user_profile.country[:100]

    if not updates:
        return onboarding

    for field, value in updates.items():
        setattr(onboarding, field, value)
    onboarding.save(update_fields=[*updates, "updated_at"])
    return onboarding


def has_unapproved_application(user):
    """True when this account is **held back** by an advisor review.

    Read by `teacher_onboarding.services.can_teach` as well as by this app's
    own permission class, because an advisor applicant is a TEACHER-role
    account and would otherwise fall through that gate — it refuses an account
    holding an unapproved *teacher* application, and somebody who applied as an
    advisor holds none. Course authoring is not something an advisor review
    grants, so it stays shut until this one is decided.

    **Only a gating application counts** (`AdvisorOnboarding.Origin`). A
    teacher already on the platform who applies for an advisory seat keeps
    everything they had while it is read: their courses, their classes, their
    roster and their portal. Counting their upgrade application here would
    make opening the form the thing that stopped them teaching, which is the
    single worst way this feature could go wrong.
    """
    if not (user and user.is_authenticated and getattr(user, "is_teacher", False)):
        return False
    row = (
        AdvisorOnboarding.objects.filter(user=user)
        .values("status", "origin")
        .first()
    )
    if row is None:
        return False
    if row["origin"] != AdvisorOnboarding.Origin.SIGNUP:
        return False
    return row["status"] != AdvisorOnboarding.ApplicationStatus.APPROVED


def can_advise(user):
    """True when this user may act as an advisor.

    Admins always can. A TEACHER-role account can when it carries
    `is_advisor` — which is what every other advisory surface already means by
    the word — and when it is not sitting behind an undecided application of
    its own. The second clause is belt and braces rather than the gate, and
    that is why it is still correct now that it ignores upgrade applications:
    `is_advisor` is what actually decides, and an unapproved applicant of
    either kind has never had it turned on, because `apply_to_profiles` is the
    only thing here that ever sets it.
    """
    if not (user and user.is_authenticated):
        return False
    if user.is_admin:
        return True
    if not user.is_teacher:
        return False
    if has_unapproved_application(user):
        return False
    return bool(user.is_advisor)


def access_state(user):
    """The small payload the portal gates on, for any signed-in user.

    Two different questions, deliberately answered separately — the shape
    `teacher_onboarding.services.access_state` returns, so one hook and one
    gate pattern serve both applications:

    * `can_access_portal` — may they *see* the Faculty Portal. True unless the
      application is still waiting on them (DRAFT or CHANGES_REQUESTED), in
      which case the wizard takes the screen instead. Once it is submitted
      they are let in and the portal carries a banner saying where the review
      has got to, because parking somebody on a read-only page with nothing to
      do and nowhere to go is not a review step, it is a dead end.
    * `is_approved` — may they actually *do* anything that needs vetting.

    **Both of those describe a gating application only.** An existing teacher's
    upgrade application answers them exactly as an account with no application
    answers them — portal open, nothing required, nothing refused — because
    that is the truth about it (`AdvisorOnboarding.Origin`). What that teacher's
    portal needs instead are the four facts underneath, which no gate reads:

    * `has_application` / `status` / `origin` — whether there is an
      application to go back to, and where it has got to. The rail entry and
      the application screen are built from these.
    * `can_apply` — whether this account may *start* one, which is the question
      a teacher who has never applied is asking (`can_apply_as_advisor`).
    * `is_advisor` — the server's own copy of the flag, so the browser's
      session can be brought into line the moment approval grants it rather
      than at the next sign-in.
    """
    onboarding = get_onboarding(user)
    if onboarding is None:
        return {
            "requires_onboarding": False,
            "status": None,
            "needs_action": False,
            "can_access_portal": True,
            "is_approved": True,
            "has_application": False,
            "origin": None,
            "can_apply": can_apply_as_advisor(user),
            "is_advisor": bool(getattr(user, "is_advisor", False)),
        }

    # An upgrade application gates nothing, so every one of the four gating
    # answers is the one an account with no application at all gets. The
    # portal reads those; the four facts underneath are what the Faculty
    # Portal's own advisor-application screen and its rail entry read, and
    # they describe the row whichever kind it is.
    gating = onboarding.is_gating
    return {
        "requires_onboarding": gating,
        "status": onboarding.status,
        "needs_action": gating and onboarding.is_editable,
        "can_access_portal": (not gating) or (not onboarding.is_editable),
        "is_approved": (not gating) or onboarding.is_approved,
        "has_application": True,
        "origin": onboarding.origin,
        # One application per account, so somebody holding one never starts
        # another — a rejected one is reopened by an admin, not replaced.
        "can_apply": False,
        "is_advisor": bool(getattr(user, "is_advisor", False)),
    }


# --------------------------------------------------------------------------
# Completeness
# --------------------------------------------------------------------------

def missing_requirements(onboarding):
    """Everything still standing between this application and the queue.

    Returned to the applicant as the review step's checklist *and* used to
    refuse the submit, so the screen can never offer a submit the server
    rejects.

    The last five entries are the verification requirements (see
    `AdvisorOnboarding`'s docstring): somewhere they practise now, at least
    one supporting document, a video of their face reading this application's
    own code, their declaration that both are theirs, and the safeguarding
    declaration. A reviewer holding only some of those is being asked to take
    the rest on trust — and the last one is the one a teacher is never asked
    for, because an advisor meets a young person alone.

    Document types are not gated for now: any successfully uploaded supported
    file counts. The old licence-or-resume rule can return later without
    changing the rest of this checklist.
    """
    missing = []

    headline = (onboarding.headline or "").strip()
    bio = (onboarding.bio or "").strip()
    current_role = (onboarding.current_role or "").strip()
    current_organization = (onboarding.current_organization or "").strip()
    country = (onboarding.country or "").strip()
    advisory_category = (onboarding.advisory_category or "").strip()
    advisory_statement = (onboarding.advisory_statement or "").strip()
    expertise = onboarding.expertise or []

    if not headline:
        missing.append("Add a professional headline.")
    if len(bio) < MIN_BIO_LENGTH:
        missing.append(f"Write a bio of at least {MIN_BIO_LENGTH} characters.")
    if not current_role:
        missing.append("Say what your current role is.")
    if not current_organization:
        missing.append("Name the organisation you are at now.")
    if not country:
        # Asked of all three applications, and required on all three for the
        # same reason: it is what a reviewer reads a queue by, and what the
        # team needs before they ring anybody. The state beside it narrows the
        # answer and is deliberately optional.
        missing.append("Say which country you are in.")
    if onboarding.years_of_experience is None:
        missing.append("State your years of professional experience.")

    if not advisory_category:
        missing.append("Choose the speciality you are applying to advise on.")
    if not [item for item in expertise if str(item).strip()]:
        missing.append("Add at least one topic you can advise on.")
    if len(advisory_statement) < MIN_ADVISORY_STATEMENT_LENGTH:
        missing.append(
            "Describe how you would advise a young person in at least "
            f"{MIN_ADVISORY_STATEMENT_LENGTH} characters."
        )
    if not onboarding.availability:
        missing.append("Say roughly how much time you can give.")

    practices = list(onboarding.practices.all())
    if not practices:
        missing.append(
            "Add at least one place you practice — your firm, your own practice, "
            "or wherever you are working now."
        )
    elif not any(practice.is_current for practice in practices):
        # They listed somewhere, but every entry is in the past. The question
        # the application asks is where they practise *now*, so this is a real
        # gap rather than a tidier way of saying the same thing.
        missing.append("Mark at least one of those as somewhere you are now.")

    if not onboarding.credentials.exists():
        missing.append("Upload at least one supporting document.")
    if not onboarding.verification_video:
        missing.append(
            "Record and upload your verification video, saying the code on screen."
        )
    if not onboarding.identity_declaration_accepted:
        missing.append("Confirm the declaration that the video and documents are yours.")
    if not onboarding.safeguarding_declaration_accepted:
        missing.append("Read and accept the safeguarding commitment.")

    # Behind `EMAIL_VERIFICATION_REQUIRED`, exactly as the teacher
    # application has it and for the same reasons — see
    # `teacher_onboarding.services.missing_requirements` and the setting.
    if settings.EMAIL_VERIFICATION_REQUIRED and not onboarding.user.is_verified:
        missing.append(
            "Confirm your email address — we sent you a link when you signed up."
        )

    return missing


def verification_video_url(onboarding, request=None):
    """The uploaded verification video, as something the review panel can play.

    There is deliberately no link alternative here, unlike `public_video_url`:
    a URL points at something hosted elsewhere and already recorded, and the
    whole of what makes this video evidence is that it was recorded for this
    application and contains its code.
    """
    if not onboarding.verification_video:
        return None
    try:
        url = onboarding.verification_video.url
    except (ValueError, OSError):
        # A row that names a file the storage can no longer resolve must not
        # turn every save/fetch of the application into a 500.
        return None
    return request.build_absolute_uri(url) if request else url


# --------------------------------------------------------------------------
# Transitions
# --------------------------------------------------------------------------

@transaction.atomic
def submit_onboarding(onboarding):
    """Moves a complete application into the admin queue and tells the admins.

    Atomic for the same reason `student_concerns.flag_student_concern` is: an
    application must never be sitting in the queue with nobody told about it.
    """
    onboarding.status = AdvisorOnboarding.ApplicationStatus.SUBMITTED
    onboarding.step = AdvisorOnboarding.Step.REVIEW
    onboarding.submitted_at = timezone.now()
    # A resubmission answers the previous decision, so the old notes stop
    # applying the moment it goes back in the queue.
    onboarding.review_notes = ""
    onboarding.reviewed_at = None
    onboarding.reviewed_by = None
    onboarding.save(
        update_fields=[
            "status",
            "step",
            "submitted_at",
            "review_notes",
            "reviewed_at",
            "reviewed_by",
            "updated_at",
        ]
    )
    _notify_admins_of_submission(onboarding)
    _confirm_submission_to_advisor(onboarding)
    return onboarding


@transaction.atomic
def review_onboarding(onboarding, *, admin, status, notes=""):
    """Records an admin's decision and, on approval, opens the account up.

    **A rejection may also close the account** — see
    `removes_account_on_rejection`, which is the one place the three
    applications genuinely differ on this. The decision is recorded first and
    the account removed last, so the mail the applicant receives is the mail
    any other decision would have sent.
    """
    removing = status == AdvisorOnboarding.ApplicationStatus.REJECTED and (
        removes_account_on_rejection(onboarding)
    )

    onboarding.status = status
    onboarding.review_notes = notes
    onboarding.reviewed_at = timezone.now()
    onboarding.reviewed_by = admin
    if status == AdvisorOnboarding.ApplicationStatus.CHANGES_REQUESTED:
        # Send them back to the first step so the application reopens where it
        # is edited rather than on the review screen they just left.
        onboarding.step = AdvisorOnboarding.Step.PROFILE
    onboarding.save(
        update_fields=["status", "review_notes", "reviewed_at", "reviewed_by", "step", "updated_at"]
    )

    if onboarding.is_approved:
        apply_to_profiles(onboarding)

    # Before the delete, and deliberately: the address and the notes are read
    # out of rows that may be about to go, and the mail itself is queued
    # `on_commit` from those values, so it still arrives.
    _notify_advisor_of_decision(onboarding, account_removed=removing)

    if removing:
        remove_rejected_account(onboarding)
    return onboarding


def removes_account_on_rejection(onboarding):
    """Whether rejecting this application takes the account with it.

    **Only a `SIGNUP` application**, and this is where the upgrade case earns
    its separate origin a second time. For a signup the account exists for no
    reason other than the application: refusing it and leaving the account
    standing leaves somebody signed in holding nothing, and leaves their
    licence, their resume and a video of their face in a database that now has
    no use for any of them — so the account goes, and a rejection is
    **final**, because the row an admin would reopen goes with it. Anything an
    applicant could fix is sent back with `CHANGES_REQUESTED` instead.

    For an `EXISTING_TEACHER` upgrade it is the exact opposite, and deleting
    there would be the worst bug in this app: that account was vetted as a
    teacher, may be running courses, a roster and live classes today, and
    asked only for an **additional** capability. A refusal leaves them
    precisely where they started — which is the whole promise `Origin` makes —
    so the row stays, REJECTED and reopenable, and nothing about their account
    changes at all.

    `is_gating` is the same question every gate in this app and the one in
    `teacher_onboarding` already asks, so the rule is read from one place
    rather than re-derived from the origin here.
    """
    return onboarding.is_gating


def remove_rejected_account(onboarding):
    """Deletes the refused applicant's account, and this application with it.

    Only ever reached for a `SIGNUP` application — see
    `removes_account_on_rejection`.

    The application, its practices and its credentials all hang off the user
    by CASCADE, so deleting the user is the whole of the database half. The
    files are not: Django deletes rows and leaves their uploads on disk, so
    the verification video and every document are removed by hand first — the
    same thing `delete_credential` does one row at a time.

    `onboarding` is left marked rather than silently stale, because the caller
    is still holding it to answer the request that asked for the decision.
    """
    user = onboarding.user

    if onboarding.verification_video:
        onboarding.verification_video.delete(save=False)
    for credential in onboarding.credentials.all():
        if credential.document:
            credential.document.delete(save=False)

    user.delete()
    onboarding.account_removed = True
    return onboarding


def apply_to_profiles(onboarding):
    """Turns the account into an advisor, and fills in the empty parts of
    their public profile.

    **This is the only place `is_advisor` is ever set from this app**, and it
    is what approval actually grants: a TEACHER-role account carrying that
    flag is what every advisory surface in the codebase already means by an
    advisor — the student portal's picker, the homepage's inbox routing, the
    meeting endpoints and the portal's own advisor tab
    (`advisor.permissions.IsActiveAdvisor`,
    `advisor.meetings.human_advisors`). Nothing else here grants it, which is
    why an unapproved applicant can never appear in front of a student.

    **Only profile fields that are still empty are filled.** The application
    is a snapshot taken at review time, and an applicant who edited their
    public profile while they waited meant that edit — this is a head start on
    filling the profile in, never an overwrite of one. `is_advisor` is the one
    thing written unconditionally, because it is the decision rather than a
    detail.

    The verification video deliberately doesn't travel. It is evidence an
    admin judged, not a trailer: it exists so a reviewer could see the
    applicant's face and hear this application's code, and `public_video_url`
    — the link they optionally gave to a video of themselves speaking — is the
    one that belongs on a public profile. `InstructorProfile.intro_video_url`
    is a URL field pointing at something hosted elsewhere, which a path into
    our own media directory is not in any case.
    """
    from instructors.models import InstructorProfile
    from users.models import UserProfile

    user = onboarding.user

    if not user.is_advisor:
        user.is_advisor = True
        user.save(update_fields=["is_advisor", "updated_at"])

    instructor_profile, _ = InstructorProfile.objects.get_or_create(user=user)
    instructor_updates = {}
    if not instructor_profile.headline and onboarding.headline:
        instructor_updates["headline"] = onboarding.headline
    if not instructor_profile.linkedin_url and onboarding.linkedin_url:
        instructor_updates["linkedin_url"] = onboarding.linkedin_url
    if not instructor_profile.intro_video_url and onboarding.public_video_url:
        instructor_updates["intro_video_url"] = onboarding.public_video_url
    if not instructor_profile.skills:
        # The speciality leads, because that is the seat they were approved
        # for and the chip `AdvisorPicker` shows first; their own topics
        # follow. Built here rather than copied straight from `expertise` so
        # an approved advisor's card says what the council says about them.
        skills = []
        if onboarding.advisory_category:
            skills.append(onboarding.advisory_category)
        skills.extend(
            topic for topic in onboarding.expertise if topic not in skills
        )
        if skills:
            instructor_updates["skills"] = skills
    if instructor_updates:
        for field, value in instructor_updates.items():
            setattr(instructor_profile, field, value)
        instructor_profile.save(update_fields=list(instructor_updates))

    user_profile, _ = UserProfile.objects.get_or_create(user=user)
    profile_updates = {}
    if not user_profile.bio and onboarding.bio:
        profile_updates["bio"] = onboarding.bio
    if not user_profile.website and onboarding.portfolio_url:
        profile_updates["website"] = onboarding.portfolio_url
    # `UserProfile` keeps a country and no state, so only the country travels
    # — the same half of the answer both sibling applications copy across, and
    # under the same still-empty rule.
    if not user_profile.country and onboarding.country:
        profile_updates["country"] = onboarding.country
    if profile_updates:
        for field, value in profile_updates.items():
            setattr(user_profile, field, value)
        user_profile.save(update_fields=list(profile_updates))

    return instructor_profile


def delete_credential(credential):
    """Removes the row and the file behind it — an applicant deleting a
    document means the document, not just its label."""
    credential.document.delete(save=False)
    credential.delete()


def delete_practice(practice):
    """Removes one place-they-practise entry. Nothing but the row to clean up,
    unlike a credential — kept beside it so the views read the same way."""
    practice.delete()


# --------------------------------------------------------------------------
# Telling people
# --------------------------------------------------------------------------

def _notify_admins_of_submission(onboarding):
    admin_ids = UserModel.objects.filter(
        role=UserModel.Roles.ADMIN, account_status=UserModel.AccountStatus.ACTIVE
    ).values_list("id", flat=True)

    create_notifications_for_users(
        admin_ids,
        verb="ADVISOR_ONBOARDING_SUBMITTED",
        title=f"Advisor application from {onboarding.user.name or onboarding.user.email}",
        message=(
            f"{onboarding.user.name or onboarding.user.email} applied to join the "
            "advisory council."
        ),
        related_object_type="advisor_onboarding",
        related_object_id=onboarding.id,
    )


#: Subject + opening line per decision. The applicant reads `review_notes`
#: underneath, which is why none of these tries to explain the decision
#: itself — the admin already wrote that part.
#:
#: UNDER_REVIEW is in here as well, for the reason the teacher application
#: mails it: it is not a decision, but from the applicant's side it is the only
#: signal between "sent" and a verdict that may be days away, and silence in
#: that gap is what makes people write in to ask whether anything was received.
_DECISION_EMAILS = {
    AdvisorOnboarding.ApplicationStatus.UNDER_REVIEW: (
        "Your Cool Nerdz advisor application is being reviewed",
        "Someone on the review team has picked up your application and is reading it now. "
        "Nothing further is needed from you.",
    ),
    AdvisorOnboarding.ApplicationStatus.APPROVED: (
        "Welcome to the Cool Nerdz advisory council",
        "Your advisor application has been approved. Students can now find you on the "
        "advisor roster, ask you questions and request meetings — set your availability "
        "in your portal so they have times to book.",
    ),
    AdvisorOnboarding.ApplicationStatus.CHANGES_REQUESTED: (
        "Changes requested on your Cool Nerdz advisor application",
        "Your advisor application needs a few changes before it can be approved.",
    ),
    AdvisorOnboarding.ApplicationStatus.REJECTED: (
        "An update on your Cool Nerdz advisor application",
        "Your advisor application was not approved.",
    ),
}


def _confirm_submission_to_advisor(onboarding):
    """The receipt for an application that has just gone into the queue.

    An applicant who has just pressed Submit has no way of knowing it landed —
    the portal opens either way — so this is the one mail that says it did, and
    names the address every later message about it will go to.
    """
    subject = "We've received your Cool Nerdz advisor application"
    opening = (
        "Thanks — your advisor application is with the review team. A person reads "
        "every one, so this is not instant; we'll email you the moment there is a "
        "decision, and you'll find it in your portal too."
    )

    create_notifications_for_users(
        [onboarding.user_id],
        verb="ADVISOR_ONBOARDING_RECEIVED",
        title=subject,
        message=opening,
        related_object_type="advisor_onboarding",
        related_object_id=onboarding.id,
    )

    recipient = onboarding.user.email
    transaction.on_commit(
        lambda: send_branded_mail(
            subject=subject,
            recipient_list=[recipient],
            heading="Application received",
            paragraphs=[
                opening,
                "You can't edit the application while it's being reviewed. If "
                "something needs changing, the team can send it back to you.",
            ],
            action_url=f"{settings.FRONTEND_URL}/teacherportal",
            action_label="Open your portal",
            fail_silently=True,
        )
    )


#: The last line of the one email a refused *signup* applicant gets, in place
#: of the "open your portal" link every other decision ends on. It says the
#: account is gone before they discover it by failing to sign in, and it says
#: they may apply again — the email address is free the moment the account
#: goes, so that is true rather than a kindness. A refused upgrade never sees
#: it: that teacher's portal is exactly where it was.
ACCOUNT_CLOSED_NOTICE = (
    "We've closed the account that was created with this application, so there "
    "is nothing left to sign in to. You're welcome to apply again with the same "
    "email address."
)


def _notify_advisor_of_decision(onboarding, *, account_removed=False):
    decision = _DECISION_EMAILS.get(onboarding.status)
    if decision is None:
        # Every status an admin can record is in the table above; anything
        # else reaching here is a transition nobody has written copy for, and
        # saying nothing is better than saying the wrong thing.
        return

    subject, opening = decision
    if not account_removed:
        # No in-app notice when the account is going: the bell it would ring
        # belongs to a row the cascade removes moments later, and there is
        # nobody left who could sign in and read it. The email is the whole of
        # what a refused applicant gets, which is why it carries the notes.
        create_notifications_for_users(
            [onboarding.user_id],
            verb=f"ADVISOR_ONBOARDING_{onboarding.status}",
            title=subject,
            message=opening,
            related_object_type="advisor_onboarding",
            related_object_id=onboarding.id,
        )

    paragraphs = [opening]
    if onboarding.review_notes.strip():
        paragraphs.append(
            f"Notes from the review team:\n{onboarding.review_notes.strip()}"
        )
    # Telling somebody to open a portal they can no longer sign in to is the
    # one thing this mail must not do.
    action_url = None
    action_label = None
    if account_removed:
        paragraphs.append(ACCOUNT_CLOSED_NOTICE)
    else:
        action_url = f"{settings.FRONTEND_URL}/teacherportal"
        action_label = "Open your portal"

    recipient = onboarding.user.email
    # on_commit so nothing is announced that a later failure rolls back —
    # `class_sessions` mails its recordings the same way.
    transaction.on_commit(
        lambda: send_branded_mail(
            subject=subject,
            recipient_list=[recipient],
            heading=subject,
            paragraphs=paragraphs,
            action_url=action_url,
            action_label=action_label,
            fail_silently=True,
        )
    )

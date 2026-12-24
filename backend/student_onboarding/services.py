"""Application lifecycle: draft -> submitted -> reviewed, and what approval unlocks.

Shaped exactly like `teacher_onboarding.services` and
`advisor_onboarding.services`, which are the modules to read alongside this
one: the three applications answer the same questions in the same order, and
keeping the shape identical is what lets one portal-gate pattern, one status
query and one review-queue layout serve all three.

Everything that decides *whether* an account is vetted lives here, so the
permission class, the serializers, the views and `users.SignupSerializer` all
read the same answer rather than each re-deriving it from a status string.
"""

from django.conf import settings
from django.contrib.auth import get_user_model
from common.mail import send_branded_mail
from django.db import transaction
from django.utils import timezone

from common.phone import (  # noqa: F401  (re-exported; see PHONE_NUMBER_DIGITS below)
    PHONE_NUMBER_DIGITS,
    US_COUNTRY_CODE,
    normalize_phone_number,
)
from notifications.services import create_notifications_for_users

from .models import AGE_OF_MAJORITY, StudentDocument, StudentOnboarding

UserModel = get_user_model()

#: How much an applicant has to write about themselves before an admin has
#: anything to judge. Deliberately **shorter than either sibling's** (a
#: teacher's is 100, an advisor's bio the same): this may be a nine-year-old
#: writing, and a length bar set by what an adult professional would produce
#: would refuse the applicants the Cool Nerds academy exists for.
MIN_ABOUT_LENGTH = 60
#: How long a phone number has to be, in digits, once everything that is not
#: one has been stripped out (Dec 2026).
#:
#: **Eleven, which is a US number with its country code on the front**
#: (+1 404-555-0137). This is a US programme whose team rings one roster from
#: one country — the same product decision `common.dates` makes about the
#: clock — so a number that cannot be dialled from here is the error this
#: catches, not a foreign number being refused. Checked only when something
#: was typed: the field is optional throughout, because plenty of the
#: applicants this catalog is written for have no phone of their own and the
#: guardian's number is the one the team would actually ring.
#:
#: **Nobody is ever asked to supply that leading `1`.** The browser renders
#: `+1` beside the box, takes ten digits and no more, and assembles the
#: stored string (`frontend/src/lib/phone.js`,
#: `components/ui/PhoneNumberField.jsx`). This is the same rule
#: counted from the other end, and it is what stands between the database and
#: a hand-built request — a form cannot be the enforcement, because it is not
#: the only way in.
#:
#: Re-exported from `common.phone`, which owns the rule now that the store
#: checkout collects a number under it too — one definition rather than two
#: fields on one site disagreeing about what a phone number is. The names stay
#: importable from here because this app's serializers and its prose have
#: always pointed at them.

MAX_ABOUT_LENGTH = 2000
MAX_PERSONAL_STATEMENT_LENGTH = 2000
MAX_GOALS = 8
MAX_GOAL_LENGTH = 60
MAX_DOCUMENTS = 10
#: Two parents, a step-parent and a carer covers the families this has to
#: cover without turning a reviewer's job into a reading exercise.
MAX_GUARDIANS = 4

#: The earliest a school year could sensibly be named, and how far ahead one
#: may be. Shared by the application's `expected_graduation_year` and a
#: document's `year_awarded`, because they are the same kind of answer.
MIN_YEAR = 1950
#: A grade-one pupil is a decade off graduating, so "next year" is nowhere near
#: enough headroom here — unlike a credential's year, which is a thing that has
#: already happened.
MAX_GRADUATION_YEARS_AHEAD = 15


# --------------------------------------------------------------------------
# Who needs reviewing, and who is cleared
# --------------------------------------------------------------------------

def get_onboarding(user):
    """The application for this user, or None if the account never needed one.

    Returns None for every student an admin created, invited or seeded, and
    for everybody who is not a student at all — see `StudentOnboarding`'s
    docstring for why that is the whole design rather than a convenience.
    """
    if not getattr(user, "is_student", False):
        return None
    return StudentOnboarding.objects.filter(user=user).first()


def start_onboarding_for_signup(user):
    """Creates the DRAFT application that makes a self-signed-up student
    subject to review. The only caller is `users.SignupSerializer`.

    **This is deliberately the only place a row is ever created.** The
    applicant-facing endpoints look an application up and 404 when there isn't
    one, rather than creating it on demand: `has_unapproved_application` reads
    the row's existence as "this account has not been vouched for", so a lazy
    get-or-create would mean a student an admin enrolled being shut out of a
    course they had already paid for by the act of opening a screen.
    """
    return StudentOnboarding.objects.create(
        user=user, status=StudentOnboarding.ApplicationStatus.DRAFT
    )


def has_unapproved_application(user):
    """True when this account is waiting on a student review."""
    if not (user and user.is_authenticated and getattr(user, "is_student", False)):
        return False
    status = (
        StudentOnboarding.objects.filter(user=user)
        .values_list("status", flat=True)
        .first()
    )
    return status is not None and status != StudentOnboarding.ApplicationStatus.APPROVED


def can_learn(user):
    """True when this user may join the programme — enrol in a course or buy a
    pathway.

    **This is the student application's single door**, and it is one door for
    the reason `teacher_onboarding.can_teach` guards exactly one: every other
    student-facing write already requires an enrolment, so acquiring one is
    the only place an unapproved account can become a participant. It is
    composed as `(IsAdmin | IsApprovedStudent)` on `enrollments`'
    `CoursePurchaseView`, `pathways`' `PathwayCheckoutView`, and
    `memberships`' `MembershipCheckoutView` — the doors that grant a student
    a place on a course.

    Admins always can. Anybody who is not a student is unaffected — a teacher
    has no business at a student checkout and is already refused there by
    `IsStudent`, so this must not be the thing that answers them. And a
    student holding no application can, which is every student who was already
    here.
    """
    if not (user and user.is_authenticated):
        return False
    if user.is_admin:
        return True
    if not user.is_student:
        return False
    return not has_unapproved_application(user)


def access_state(user):
    """The small payload the portal gates on, for any signed-in user.

    Two different questions, deliberately answered separately — the shape both
    siblings' `access_state` returns, so one hook and one gate pattern serve
    all three applications:

    * `can_access_portal` — may they *see* their portal. True unless the
      application is still waiting on them (DRAFT or CHANGES_REQUESTED), in
      which case the wizard takes the screen instead. Once it is submitted
      they are let in and the portal carries a banner saying where the review
      has got to, because parking somebody on a read-only page with nothing to
      do and nowhere to go is not a review step, it is a dead end.
    * `is_approved` — may they actually *do* anything that needs vetting.
    """
    onboarding = get_onboarding(user)
    if onboarding is None:
        return {
            "requires_onboarding": False,
            "status": None,
            "needs_action": False,
            "can_access_portal": True,
            "is_approved": True,
        }
    return {
        "requires_onboarding": True,
        "status": onboarding.status,
        "needs_action": onboarding.is_editable,
        "can_access_portal": not onboarding.is_editable,
        "is_approved": onboarding.is_approved,
    }


# --------------------------------------------------------------------------
# Completeness
# --------------------------------------------------------------------------

def missing_requirements(onboarding):
    """Everything still standing between this application and the queue.

    Returned to the applicant as the review step's checklist *and* used to
    refuse the submit, so the screen can never offer a submit the server
    rejects.

    **The guardian entries are the only conditional requirement in any of the
    three applications**, and the condition is the applicant's own age: a
    fifteen-year-old must name an adult, an adult applicant is invited to and
    never made to. `StudentOnboarding.is_minor` treats an unanswered date of
    birth as a minor, so a half-filled draft is told to expect the question
    rather than discovering it after filling everything else in.

    **That same age decides which half of the identity evidence is asked
    for, and the two are mutually exclusive** (Dec 2026): an adult attaches
    a government ID of their own and is asked for no guardian, while a
    minor attaches no document at all and the adult behind them carries it
    — see `verified_guardians` and `StudentDocument`'s docstring.
    """
    missing = []

    if onboarding.date_of_birth is None:
        missing.append("Add your date of birth.")
    if len(onboarding.about.strip()) < MIN_ABOUT_LENGTH:
        missing.append(
            f"Tell us about yourself in at least {MIN_ABOUT_LENGTH} characters."
        )
    if not onboarding.country.strip():
        missing.append("Say which country you are in.")

    if onboarding.grade_level is None:
        missing.append("Choose the grade or level you are at.")
    if not onboarding.school_type:
        missing.append("Say what kind of school you are at.")
    if (
        onboarding.school_type != StudentOnboarding.SchoolType.NOT_IN_SCHOOL
        and not onboarding.school_name.strip()
    ):
        # Asked of everybody who says they are at one, and of nobody who says
        # they are not — a catalog whose Adult band is written for people
        # decades out of school has applicants for whom "which school?" has no
        # honest answer.
        missing.append("Name the school you are at.")

    if not onboarding.interest_pathway.strip():
        missing.append("Choose what you are hoping to work on.")
    if not [goal for goal in onboarding.goals if str(goal).strip()]:
        missing.append("Add at least one goal.")
    if not onboarding.personal_statement.strip():
        # A chosen reason rather than an essay since Dec 2026 — the question
        # is a dropdown now, so what is checked is that one was picked.
        missing.append("Say why you are applying.")
    if not onboarding.weekly_commitment:
        missing.append("Say roughly how much time you can give each week.")

    # **Which half of the evidence an application carries turns on the
    # applicant's age, and the two are mutually exclusive** (Dec 2026). A
    # minor has no government ID and nothing checkable of their own, so the
    # identifiable adult behind them carries that half and the child is asked
    # for no document at all; an adult carries it themselves and is asked for
    # no guardian. Asking both of either applicant collected paperwork that
    # answered nothing.
    from .didit import APPROVED, didit_configured

    use_didit = didit_configured()
    if onboarding.is_minor:
        if not onboarding.guardians.exists():
            missing.append(
                "Add a parent or guardian — everyone under "
                f"{AGE_OF_MAJORITY} needs one on their application."
            )
        elif not verified_guardians(onboarding).exists():
            missing.append(
                "Ask your parent or guardian to verify their ID with Didit. "
                "Children are not asked for an ID."
                if use_didit
                else (
                    "Ask your parent or guardian to tick the confirmation, upload "
                    "front and back of the same ID, record a face scan that matches "
                    "the ID photo, and pass the identity check."
                )
            )
        if not onboarding.guardian_consent_accepted:
            missing.append(
                "Confirm that your parent or guardian has read the commitment and "
                "agrees to you joining."
            )
    elif use_didit:
        if onboarding.didit_status != APPROVED:
            missing.append(
                "Complete ID verification with your phone or webcam. "
                "Photograph your ID, then take a selfie."
            )
    elif not qualifying_id_documents(onboarding).exists():
        missing.append(
            "Upload clear photos of the front and back of your government ID, "
            "driver's license or passport."
        )
    elif not onboarding.is_minor and not onboarding.identity_match_passed:
        missing.append(
            "Complete the identity check — front and back must be the same ID, "
            "and your face scan must match the photo on that ID."
        )

    if not onboarding.verification_video and not (use_didit and not onboarding.is_minor):
        missing.append(
            "Record and upload a short face video of yourself (saying the code "
            "on screen) so it can be checked against your ID."
            if not onboarding.is_minor
            else "Record and upload your verification video, saying the code on screen."
        )
    if not onboarding.identity_declaration_accepted:
        missing.append("Confirm the declaration that the video and documents are yours.")
    if not onboarding.conduct_declaration_accepted:
        missing.append("Read and accept the community commitment.")

    # Behind `EMAIL_VERIFICATION_REQUIRED`, exactly as both sibling
    # applications have it and for the same reasons — see
    # `teacher_onboarding.services.missing_requirements` and the setting.
    #
    # Worth one extra note here: a minor's address is frequently a parent's,
    # and `_recipients` mails the guardians as well, so the decision reaches
    # somebody either way. That is a reason the gate matters less on this
    # application, never a reason to send to an address nobody has proved.
    if settings.EMAIL_VERIFICATION_REQUIRED and not onboarding.user.is_verified:
        missing.append(
            "Confirm your email address — we sent you a link when you signed up."
        )

    return missing


def verified_guardians(onboarding):
    """The guardian entries that are evidence rather than a contact detail.

    The adult ticked the confirmation, attached front *and* back of their
    photo ID, and recorded a face video — because any piece alone proves
    nothing: a tick with no document is a claim, one side of an ID is
    incomplete, and a face with no ID may not be the person on the card. A
    FileField left alone stores NULL and an emptied one stores the empty
    string, so both are excluded; a filter that only looked for NULL would
    count a cleared upload as evidence.
    """
    from .didit import APPROVED, didit_configured

    guardians = onboarding.guardians.filter(identity_confirmed=True)
    if didit_configured():
        return guardians.filter(didit_status=APPROVED)
    return (
        guardians.exclude(id_document="")
        .exclude(id_document__isnull=True)
        .exclude(id_document_back="")
        .exclude(id_document_back__isnull=True)
        .exclude(face_video="")
        .exclude(face_video__isnull=True)
        .filter(identity_match_passed=True)
    )


def qualifying_id_documents(onboarding):
    """Adult ID evidence: a government ID with *both* sides attached.

    Front alone is not enough - the client asks for front and back of a
    license or passport (phone photos), then a face video checked against
    that card. FileField empty-string / NULL exclusions match
    `verified_guardians`.
    """
    return (
        onboarding.documents.filter(
            document_type__in=StudentDocument.QUALIFYING_TYPES
        )
        .exclude(document="")
        .exclude(document__isnull=True)
        .exclude(document_back="")
        .exclude(document_back__isnull=True)
    )


def verification_video_url(onboarding, request=None):
    """The uploaded verification video, as something the review panel can play.

    There is deliberately no link alternative: a URL points at something hosted
    elsewhere and already recorded, and the whole of what makes this video
    evidence is that it was recorded for this application and contains its
    code.
    """
    if not onboarding.verification_video:
        return None
    url = onboarding.verification_video.url
    return request.build_absolute_uri(url) if request else url


# --------------------------------------------------------------------------
# Guardians
# --------------------------------------------------------------------------

@transaction.atomic
def set_primary_guardian(guardian):
    """Makes `guardian` the one the team writes to first, and the only one.

    "Contact the parent" has to resolve to one address, so exactly one row on
    an application carries the flag. Called after a create that asked for it
    and after an update that set it; `add_guardian` makes the first entry
    primary by itself, so an application never ends up with several guardians
    and nobody to write to.
    """
    guardian.onboarding.guardians.exclude(pk=guardian.pk).filter(
        is_primary=True
    ).update(is_primary=False)
    if not guardian.is_primary:
        guardian.is_primary = True
        guardian.save(update_fields=["is_primary", "updated_at"])
    return guardian


def ensure_primary_guardian(onboarding):
    """Makes sure an application with guardians has exactly one to write to.

    An application left with guardians but **no** primary is worse than one
    with no guardians at all: a reviewer sees a filled section and acts on it,
    and "contact the parent" resolves to nobody. Two ordinary edits can get
    there — removing the primary, and clearing the flag on the only row
    carrying it — so this is called after both rather than being special-cased
    in one of them.

    The successor is the first row in `StudentGuardian.Meta.ordering`, which is
    the oldest entry: the adult the applicant named first.
    """
    if onboarding.guardians.filter(is_primary=True).exists():
        return None
    successor = onboarding.guardians.first()
    return set_primary_guardian(successor) if successor is not None else None


def delete_guardian(guardian):
    """Removes one guardian, handing the primary flag on if it was theirs.

    The ID and face video go with the row, for the reason `delete_document`
    deletes the file behind a document: removing an entry means removing
    photographs of somebody's driver's license and a clip of their face, not
    just the label over them.
    """
    onboarding = guardian.onboarding
    if guardian.id_document:
        guardian.id_document.delete(save=False)
    if guardian.id_document_back:
        guardian.id_document_back.delete(save=False)
    if guardian.face_video:
        guardian.face_video.delete(save=False)
    guardian.delete()
    ensure_primary_guardian(onboarding)


def delete_document(document):
    """Removes the row and the file(s) behind it - an applicant deleting a
    document means the document, not just its label."""
    if document.document:
        document.document.delete(save=False)
    if document.document_back:
        document.document_back.delete(save=False)
    document.delete()


# --------------------------------------------------------------------------
# Transitions
# --------------------------------------------------------------------------

@transaction.atomic
def submit_onboarding(onboarding):
    """Moves a complete application into the admin queue and tells the admins.

    Atomic for the same reason `student_concerns.flag_student_concern` is: an
    application must never be sitting in the queue with nobody told about it.
    """
    onboarding.status = StudentOnboarding.ApplicationStatus.SUBMITTED
    onboarding.step = StudentOnboarding.Step.REVIEW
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
    _confirm_submission_to_student(onboarding)
    return onboarding


@transaction.atomic
def review_onboarding(onboarding, *, admin, status, notes=""):
    """Records an admin's decision and, on approval, opens the account up.

    **A rejection also closes the account** — see
    `removes_account_on_rejection` for why, and for what that costs. The
    decision is recorded first and the account removed last, so the mail the
    applicant and their guardians receive is the mail any other decision would
    have sent; what changes is that there is nothing left for them to open.
    """
    removing = status == StudentOnboarding.ApplicationStatus.REJECTED and (
        removes_account_on_rejection(onboarding)
    )

    onboarding.status = status
    onboarding.review_notes = notes
    onboarding.reviewed_at = timezone.now()
    onboarding.reviewed_by = admin
    if status == StudentOnboarding.ApplicationStatus.CHANGES_REQUESTED:
        # Send them back to the first step so the application reopens where it
        # is edited rather than on the review screen they just left.
        onboarding.step = StudentOnboarding.Step.PROFILE
    onboarding.save(
        update_fields=["status", "review_notes", "reviewed_at", "reviewed_by", "step", "updated_at"]
    )

    if onboarding.is_approved:
        apply_to_profiles(onboarding)

    # Before the delete, and deliberately: the addresses, the guardians and
    # the notes are all read out of rows that are about to go, and the mail
    # itself is queued `on_commit` from those values, so it still arrives.
    _notify_student_of_decision(onboarding, account_removed=removing)

    if removing:
        remove_rejected_account(onboarding)
    return onboarding


def removes_account_on_rejection(onboarding):
    """Whether rejecting this application takes the account with it.

    **Always, for a student.** A `StudentOnboarding` row is only ever created
    by `users.SignupSerializer` (`start_onboarding_for_signup`), so the
    account exists for no reason other than this application — a student an
    admin created, invited, seeded or who came in through Google holds no row
    and never reaches this code. Refusing the application and leaving the
    account standing leaves somebody signed in holding nothing, listed in
    Admin -> Students as an active learner they are not, and leaves their
    name, email, date of birth, their guardian's photo ID and a video of a
    child's face in a database that now has no use for any of them.

    The cost is real and is why `CHANGES_REQUESTED` exists: a rejection is
    **final**, because the row an admin would reopen goes with the account.
    Anything an applicant could fix is sent back rather than refused, and both
    the admin dialog and the applicant's email say so.

    It is a function rather than a constant because
    `advisor_onboarding.removes_account_on_rejection` genuinely has to answer
    "sometimes" — a teacher already here who applies to advise keeps the
    account they already had — and the three apps are read side by side.
    """
    return True


def remove_rejected_account(onboarding):
    """Deletes the refused applicant's account, and this application with it.

    The application, its guardians and its documents all hang off the user by
    CASCADE, so deleting the user is the whole of the database half. The files
    are not: Django deletes rows and leaves their uploads on disk, so the
    video, the documents and the adult's ID are removed by hand first — the
    same thing `delete_document` and `delete_guardian` do one row at a time.

    `onboarding` is left marked rather than silently stale, because the caller
    is still holding it to answer the request that asked for the decision.
    """
    user = onboarding.user

    if onboarding.verification_video:
        onboarding.verification_video.delete(save=False)
    for document in onboarding.documents.all():
        if document.document:
            document.document.delete(save=False)
        if document.document_back:
            document.document_back.delete(save=False)
    for guardian in onboarding.guardians.all():
        if guardian.id_document:
            guardian.id_document.delete(save=False)
        if guardian.id_document_back:
            guardian.id_document_back.delete(save=False)
        if guardian.face_video:
            guardian.face_video.delete(save=False)

    user.delete()
    onboarding.account_removed = True
    return onboarding


def apply_to_profiles(onboarding):
    """Fills in the empty parts of the student's own profile on approval.

    Unlike either sibling there is **no flag to grant here**: what approval
    unlocks is simply that the application is no longer unapproved, which is
    what `can_learn` reads. A student is a STUDENT-role account before and
    after; nothing about their account changes except that the door at the
    checkout opens.

    **Only profile fields that are still empty are filled.** The application is
    a snapshot taken at review time, and an applicant who edited their profile
    while they waited meant that edit — this is a head start on filling the
    profile in, never an overwrite of one.

    The verification video deliberately doesn't travel anywhere. It is
    evidence an admin judged, and it is a recording of somebody who may be a
    child: it stays on the application, behind the admin queue, and no part of
    the product ever renders it to another student.
    """
    from users.models import UserProfile

    user = onboarding.user
    profile, _ = UserProfile.objects.get_or_create(user=user)

    updates = {}
    if not profile.bio and onboarding.about:
        updates["bio"] = onboarding.about
    if profile.date_of_birth is None and onboarding.date_of_birth:
        updates["date_of_birth"] = onboarding.date_of_birth
    if not profile.phone_number and onboarding.phone_number:
        updates["phone_number"] = onboarding.phone_number
    if not profile.city and onboarding.city:
        updates["city"] = onboarding.city
    if not profile.country and onboarding.country:
        updates["country"] = onboarding.country

    if updates:
        for field, value in updates.items():
            setattr(profile, field, value)
        profile.save(update_fields=list(updates))

    return profile


# --------------------------------------------------------------------------
# Telling people
# --------------------------------------------------------------------------

def _notify_admins_of_submission(onboarding):
    admin_ids = UserModel.objects.filter(
        role=UserModel.Roles.ADMIN, account_status=UserModel.AccountStatus.ACTIVE
    ).values_list("id", flat=True)

    create_notifications_for_users(
        admin_ids,
        verb="STUDENT_ONBOARDING_SUBMITTED",
        title=f"Student application from {onboarding.user.name or onboarding.user.email}",
        message=(
            f"{onboarding.user.name or onboarding.user.email} applied to join "
            "Cool Nerdz."
        ),
        related_object_type="student_onboarding",
        related_object_id=onboarding.id,
    )


#: Subject + opening line per decision. The applicant reads `review_notes`
#: underneath, which is why none of these tries to explain the decision
#: itself — the admin already wrote that part.
#:
#: Written plainly, in short sentences, because the reader may be a child and
#: may well be reading it with a parent beside them. UNDER_REVIEW is in here
#: for the reason both siblings mail it: it is not a decision, but from the
#: applicant's side it is the only signal between "sent" and a verdict that
#: may be days away, and silence in that gap is what makes people write in to
#: ask whether anything arrived.
_DECISION_EMAILS = {
    StudentOnboarding.ApplicationStatus.UNDER_REVIEW: (
        "Someone is reading your Cool Nerdz application",
        "Your application has been picked up and somebody on the team is reading it "
        "now. You don't need to do anything.",
    ),
    StudentOnboarding.ApplicationStatus.APPROVED: (
        "You're in — welcome to Cool Nerdz",
        "Your application has been approved. Sign in and you'll be asked a few "
        "questions about what you want to work on, and then your first pathway is "
        "ready to start.",
    ),
    StudentOnboarding.ApplicationStatus.CHANGES_REQUESTED: (
        "We need a couple of things on your Cool Nerdz application",
        "Your application is open again so you can change a few things. The notes "
        "below say what we need.",
    ),
    StudentOnboarding.ApplicationStatus.REJECTED: (
        "An update on your Cool Nerdz application",
        "Your application wasn't approved this time.",
    ),
}


#: The last line of the one email a refused applicant gets, in place of the
#: "open your portal" link every other decision ends on. It says the account
#: is gone before they discover it by failing to sign in, and it says they may
#: apply again — the email address is free the moment the account goes, so
#: that is true rather than a kindness.
ACCOUNT_CLOSED_NOTICE = (
    "We've closed the account that was created with this application, so there "
    "is nothing left to sign in to. If things change, you and your parent or "
    "guardian are welcome to apply again with the same email address."
)


def _recipients(onboarding):
    """Who a message about this application goes to.

    **The applicant, and their guardians.** This is the one place the three
    applications genuinely differ in who is told, and it is not a nicety: a
    thirteen-year-old's inbox is frequently not read, a decision about whether
    a child joins a programme is a decision their parent is entitled to see,
    and the guardian gave us their address for exactly this. Deduplicated and
    case-folded, because a family sharing an address is ordinary and nobody
    should get the same mail twice.
    """
    addresses = [onboarding.user.email]
    addresses.extend(
        onboarding.guardians.exclude(email="").values_list("email", flat=True)
    )

    seen = set()
    unique = []
    for address in addresses:
        key = (address or "").strip().lower()
        if not key or key in seen:
            continue
        seen.add(key)
        unique.append(address.strip())
    return unique


def _confirm_submission_to_student(onboarding):
    """The receipt for an application that has just gone into the queue.

    An applicant who has just pressed Submit has no way of knowing it landed —
    the portal opens either way — so this is the one mail that says it did.
    """
    subject = "We've got your Cool Nerdz application"
    opening = (
        "Thanks — your application is with the review team. Reviewing it takes "
        "a little time, so this isn't instant. We'll email you as soon as "
        "there's a decision, and you'll find it in your portal too."
    )

    create_notifications_for_users(
        [onboarding.user_id],
        verb="STUDENT_ONBOARDING_RECEIVED",
        title=subject,
        message=opening,
        related_object_type="student_onboarding",
        related_object_id=onboarding.id,
    )

    recipients = _recipients(onboarding)
    transaction.on_commit(
        lambda: send_branded_mail(
            subject=subject,
            recipient_list=recipients,
            heading="Application received",
            paragraphs=[
                opening,
                "You can't change the application while it's being reviewed. If "
                "something needs fixing, the team can send it back to you.",
            ],
            action_url=f"{settings.FRONTEND_URL}/studentportal",
            action_label="Open your portal",
            fail_silently=True,
        )
    )


def _notify_student_of_decision(onboarding, *, account_removed=False):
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
            verb=f"STUDENT_ONBOARDING_{onboarding.status}",
            title=subject,
            message=opening,
            related_object_type="student_onboarding",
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
        action_url = f"{settings.FRONTEND_URL}/studentportal"
        action_label = "Open your portal"

    recipients = _recipients(onboarding)
    # on_commit so nothing is announced that a later failure rolls back —
    # `class_sessions` mails its recordings the same way.
    transaction.on_commit(
        lambda: send_branded_mail(
            subject=subject,
            recipient_list=recipients,
            heading=subject,
            paragraphs=paragraphs,
            action_url=action_url,
            action_label=action_label,
            fail_silently=True,
        )
    )

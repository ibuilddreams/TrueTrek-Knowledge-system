"""Application lifecycle: draft -> submitted -> reviewed, and what approval unlocks.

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

from .models import TeacherOnboarding

UserModel = get_user_model()

#: How much an applicant has to write before an admin has anything to judge.
#: Short enough to be one honest paragraph, long enough that "I like teaching"
#: doesn't reach the queue.
MIN_BIO_LENGTH = 100
MIN_TEACHING_STATEMENT_LENGTH = 80

MAX_BIO_LENGTH = 4000
MAX_TEACHING_STATEMENT_LENGTH = 2000
MAX_EXPERTISE_ITEMS = 12
MAX_EXPERTISE_LENGTH = 40
MAX_CREDENTIALS = 10
#: Enough to cover somebody who teaches on three platforms and at a school,
#: without turning the review into a reading exercise.
MAX_TEACHING_PLATFORMS = 8


# --------------------------------------------------------------------------
# Who needs reviewing, and who is cleared
# --------------------------------------------------------------------------

def get_onboarding(user):
    """The application for this user, or None if the account never needed one."""
    if not getattr(user, "is_teacher", False):
        return None
    return TeacherOnboarding.objects.filter(user=user).first()


def start_onboarding_for_signup(user):
    """Creates the DRAFT application that makes a self-signed-up teacher
    subject to review. The only caller is `users.SignupSerializer`.

    **This is deliberately the only place a row is ever created.** The
    teacher-facing endpoints look an application up and 404 when there isn't
    one, rather than creating it on demand: `can_teach` reads the row's
    existence as "this account has not been vouched for", so a lazy
    get-or-create would mean a teacher an admin hired being locked out of
    their own courses by the act of opening a screen.
    """
    return TeacherOnboarding.objects.create(
        user=user, status=TeacherOnboarding.ApplicationStatus.DRAFT
    )


def can_teach(user):
    """True when this user may author courses.

    Admins always can. A teacher can unless they hold an application that has
    not been approved — which is to say: having no application at all means an
    admin vouched for the account directly, so nothing is gated.

    **An advisor applicant is checked here too**, and that is not a detail. An
    advisor is a TEACHER-role account carrying `is_advisor`
    (`advisor_onboarding.AdvisorOnboarding`), so somebody who signed up through
    the public form as an advisor holds no *teacher* application and would
    otherwise sail through this gate on the strength of holding nothing. Their
    own application has not been read yet, and being vetted as an advisor is
    not what authoring courses rests on in any case, so course creation stays
    shut until it is decided.

    An *approved* advisor is deliberately not refused: they then look exactly
    like every advisor an admin appointed or `seeddata` created, all of whom
    have always been able to author courses, and singling out the ones who
    applied through the form would be two kinds of advisor with two sets of
    rights.
    """
    if not (user and user.is_authenticated):
        return False
    if user.is_admin:
        return True
    if not user.is_teacher:
        return False

    # Imported here rather than at module scope: `advisor_onboarding` imports
    # this app's validators and verification module, and importing it back at
    # module load is a cycle waiting to happen.
    from advisor_onboarding.services import has_unapproved_application

    if has_unapproved_application(user):
        return False

    status = (
        TeacherOnboarding.objects.filter(user=user)
        .values_list("status", flat=True)
        .first()
    )
    return status is None or status == TeacherOnboarding.ApplicationStatus.APPROVED


def access_state(user):
    """The small payload the portal gates on, for any signed-in user.

    Two different questions, deliberately answered separately:

    * `can_access_portal` — may they *see* the Faculty Portal. True unless the
      application is still waiting on them (DRAFT or CHANGES_REQUESTED), in
      which case the wizard takes the screen instead. Once it is submitted
      they are let in and the portal carries a banner saying where the review
      has got to, because parking somebody on a read-only page with nothing to
      do and nowhere to go is not a review step, it is a dead end.
    * `is_approved` — may they actually *do* anything that needs vetting. That
      is what `can_teach` and `IsApprovedTeacher` enforce on the server, and
      seeing the portal has never been what granted it.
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

    Returned to the teacher as the review step's checklist *and* used to
    refuse the submit, so the screen can never offer a submit the server
    rejects.

    The last four entries are the verification requirements, and they are
    four rather than one on purpose (see `TeacherOnboarding`'s docstring):
    somewhere they teach now, at least one supporting document, a video of
    their face reading this application's own code, and their declaration
    that both are theirs. A reviewer holding only one of those is being asked
    to take the rest on trust.

    Document types are not gated for now: any successfully uploaded supported
    file counts. The old degree-or-resume rule can return later without
    changing the rest of this checklist.
    """
    missing = []

    headline = (onboarding.headline or "").strip()
    bio = (onboarding.bio or "").strip()
    country = (onboarding.country or "").strip()
    teaching_statement = (onboarding.teaching_statement or "").strip()
    expertise = onboarding.expertise or []

    if not headline:
        missing.append("Add a professional headline.")
    if len(bio) < MIN_BIO_LENGTH:
        missing.append(f"Write a bio of at least {MIN_BIO_LENGTH} characters.")
    if not country:
        # Asked of all three applications, and required on all three for the
        # same reason: it is what a reviewer reads a queue by, and what the
        # team needs before they ring anybody. The state beside it narrows the
        # answer and is deliberately optional.
        missing.append("Say which country you are in.")
    if not onboarding.highest_qualification:
        missing.append("Choose your highest qualification.")
    if onboarding.years_of_experience is None:
        missing.append("State your years of teaching experience.")
    if not [item for item in expertise if str(item).strip()]:
        missing.append("Add at least one subject you can teach.")
    if len(teaching_statement) < MIN_TEACHING_STATEMENT_LENGTH:
        missing.append(
            f"Describe your teaching approach in at least {MIN_TEACHING_STATEMENT_LENGTH} characters."
        )

    platforms = list(onboarding.teaching_platforms.all())
    if not platforms:
        missing.append(
            "Add at least one place you teach — your Udemy profile, a school, "
            "or wherever you are teaching now."
        )
    elif not any(platform.is_current for platform in platforms):
        # They listed somewhere, but every entry is in the past. The question
        # the application asks is where they teach *now*, so this is a real
        # gap rather than a tidier way of saying the same thing.
        missing.append("Mark at least one of those as somewhere you teach right now.")

    if not onboarding.credentials.exists():
        missing.append("Upload at least one supporting document.")
    if not onboarding.verification_video:
        missing.append(
            "Record and upload your verification video, saying the code on screen."
        )
    if not onboarding.identity_declaration_accepted:
        missing.append("Confirm the declaration that the video and documents are yours.")

    # Last in the list and first in importance. The decision on this
    # application is delivered by email, so an address nobody has proved is an
    # application whose answer may go nowhere — and an application whose whole
    # subject is "is this person who they say they are" cannot rest on a
    # contact detail that was only ever typed. `users.verification` is what
    # sets the flag; the link to set it is one click from Profile & settings.
    #
    # **Behind `EMAIL_VERIFICATION_REQUIRED`**, which all three applications
    # read, and which is now the *only* thing that switch governs: signing up
    # issues a session and signing in never consults it, so this is where an
    # unproved address first costs anybody anything. The link itself is
    # always sent; a deployment whose mailer is down turns the setting off,
    # because a gate is dishonest wherever mail cannot reach the applicant.
    # See that setting for the whole of the reasoning.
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
    onboarding.status = TeacherOnboarding.ApplicationStatus.SUBMITTED
    onboarding.step = TeacherOnboarding.Step.REVIEW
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
    _confirm_submission_to_teacher(onboarding)
    return onboarding


@transaction.atomic
def review_onboarding(onboarding, *, admin, status, notes=""):
    """Records an admin's decision and, on approval, opens the account up.

    **A rejection also closes the account** — see
    `removes_account_on_rejection` for why, and for what that costs. The
    decision is recorded first and the account removed last, so the mail the
    applicant receives is the mail any other decision would have sent; what
    changes is that there is nothing left for them to open.
    """
    removing = status == TeacherOnboarding.ApplicationStatus.REJECTED and (
        removes_account_on_rejection(onboarding)
    )

    onboarding.status = status
    onboarding.review_notes = notes
    onboarding.reviewed_at = timezone.now()
    onboarding.reviewed_by = admin
    if status == TeacherOnboarding.ApplicationStatus.CHANGES_REQUESTED:
        # Send them back to the first step so the application reopens where it
        # is edited rather than on the review screen they just left.
        onboarding.step = TeacherOnboarding.Step.PROFILE
    onboarding.save(
        update_fields=["status", "review_notes", "reviewed_at", "reviewed_by", "step", "updated_at"]
    )

    if onboarding.is_approved:
        apply_to_profiles(onboarding)

    # Before the delete, and deliberately: the address and the notes are read
    # out of rows that are about to go, and the mail itself is queued
    # `on_commit` from those values, so it still arrives.
    _notify_teacher_of_decision(onboarding, account_removed=removing)

    if removing:
        remove_rejected_account(onboarding)
    return onboarding


def removes_account_on_rejection(onboarding):
    """Whether rejecting this application takes the account with it.

    **Always, for a teacher.** A `TeacherOnboarding` row is only ever created
    by `users.SignupSerializer` (`start_onboarding_for_signup`) — that is this
    app's central rule, the one that means holding a row is what makes an
    account need vetting — so the account exists for no reason other than this
    application. A teacher an admin created, invited or seeded holds no row
    and never reaches this code. Refusing the application and leaving the
    account standing leaves somebody signed in holding nothing, listed in
    Admin -> Teachers as faculty they are not, and leaves their resume, their
    certificates and a video of their face in a database that now has no use
    for any of them.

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

    The application, its teaching places and its credentials all hang off the
    user by CASCADE, so deleting the user is the whole of the database half.
    The files are not: Django deletes rows and leaves their uploads on disk,
    so the verification video and every document are removed by hand first —
    the same thing `delete_credential` does one row at a time.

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
    """Copies the approved application onto the teacher's real profiles.

    **Only fields that are still empty are filled.** The application is a
    snapshot taken at review time, and a teacher who edited their public
    profile while they waited meant that edit — this is a head start on
    filling the profile in, never an overwrite of one.

    The verification video deliberately doesn't travel. It is evidence an
    admin judged, not a trailer: it exists so a reviewer could see the
    applicant's face and hear this application's code, and `public_video_url`
    — the link they optionally gave to a video of themselves teaching — is the
    one that belongs on a public profile. `InstructorProfile.intro_video_url`
    is a URL field pointing at something hosted elsewhere, which a path into
    our own media directory is not in any case.
    """
    from instructors.models import InstructorProfile
    from users.models import UserProfile

    user = onboarding.user

    instructor_profile, _ = InstructorProfile.objects.get_or_create(user=user)
    instructor_updates = {}
    if not instructor_profile.headline and onboarding.headline:
        instructor_updates["headline"] = onboarding.headline
    if not instructor_profile.linkedin_url and onboarding.linkedin_url:
        instructor_updates["linkedin_url"] = onboarding.linkedin_url
    if not instructor_profile.intro_video_url and onboarding.public_video_url:
        instructor_updates["intro_video_url"] = onboarding.public_video_url
    if not instructor_profile.skills and onboarding.expertise:
        instructor_updates["skills"] = list(onboarding.expertise)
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
    # — the same half of the answer `student_onboarding.apply_to_profiles`
    # copies across, and under the same still-empty rule.
    if not user_profile.country and onboarding.country:
        profile_updates["country"] = onboarding.country
    if profile_updates:
        for field, value in profile_updates.items():
            setattr(user_profile, field, value)
        user_profile.save(update_fields=list(profile_updates))

    return instructor_profile


def delete_credential(credential):
    """Removes the row and the file behind it — a teacher deleting a document
    means the document, not just its label."""
    credential.document.delete(save=False)
    credential.delete()


def delete_teaching_platform(platform):
    """Removes one place-they-teach entry. Nothing but the row to clean up,
    unlike a credential — kept beside it so the views read the same way."""
    platform.delete()


# --------------------------------------------------------------------------
# Telling people
# --------------------------------------------------------------------------

def _notify_admins_of_submission(onboarding):
    admin_ids = UserModel.objects.filter(
        role=UserModel.Roles.ADMIN, account_status=UserModel.AccountStatus.ACTIVE
    ).values_list("id", flat=True)

    create_notifications_for_users(
        admin_ids,
        verb="TEACHER_ONBOARDING_SUBMITTED",
        title=f"Teacher application from {onboarding.user.name or onboarding.user.email}",
        message=(
            f"{onboarding.user.name or onboarding.user.email} submitted a teacher "
            "application for review."
        ),
        related_object_type="teacher_onboarding",
        related_object_id=onboarding.id,
    )


#: Subject + opening line per decision. The teacher reads `review_notes`
#: underneath, which is why none of these tries to explain the decision
#: itself — the admin already wrote that part.
#:
#: UNDER_REVIEW is in here as well, and that is a change of mind worth naming:
#: it is not a decision, so this used to stay silent on the grounds that
#: telling somebody their file had been opened was noise. From the applicant's
#: side it is not noise — it is the only signal between "sent" and a verdict
#: that may be days away, and silence in that gap is what makes people write
#: in to ask whether anything was received. `TeacherOnboardingDetailModal`
#: says so on the option, so an admin picking an application up knows a mail
#: goes out.
_DECISION_EMAILS = {
    TeacherOnboarding.ApplicationStatus.UNDER_REVIEW: (
        "Your Cool Nerds teacher application is being reviewed",
        "Someone on the review team has picked up your application and is reading it now. "
        "Nothing further is needed from you.",
    ),
    TeacherOnboarding.ApplicationStatus.APPROVED: (
        "Your Cool Nerds teacher application is approved",
        "Your teacher application has been approved — you can now create and manage courses.",
    ),
    TeacherOnboarding.ApplicationStatus.CHANGES_REQUESTED: (
        "Changes requested on your Cool Nerds teacher application",
        "Your teacher application needs a few changes before it can be approved.",
    ),
    TeacherOnboarding.ApplicationStatus.REJECTED: (
        "An update on your Cool Nerds teacher application",
        "Your teacher application was not approved.",
    ),
}


def _confirm_submission_to_teacher(onboarding):
    """The receipt for an application that has just gone into the queue.

    An applicant who has just pressed Submit has no way of knowing it landed —
    the portal opens either way — so this is the one mail that says it did, and
    names the address every later message about it will go to.
    """
    subject = "We've received your Cool Nerds teacher application"
    opening = (
        "Thanks — your teacher application is with the review team. A person reads "
        "every one, so this is not instant; we'll email you the moment there is a "
        "decision, and you'll find it in your portal too."
    )

    create_notifications_for_users(
        [onboarding.user_id],
        verb="TEACHER_ONBOARDING_RECEIVED",
        title=subject,
        message=opening,
        related_object_type="teacher_onboarding",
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


#: The last line of the one email a refused applicant gets, in place of the
#: "open your portal" link every other decision ends on. It says the account
#: is gone before they discover it by failing to sign in, and it says they may
#: apply again — the email address is free the moment the account goes, so
#: that is true rather than a kindness.
ACCOUNT_CLOSED_NOTICE = (
    "We've closed the account that was created with this application, so there "
    "is nothing left to sign in to. You're welcome to apply again with the same "
    "email address."
)


def _notify_teacher_of_decision(onboarding, *, account_removed=False):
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
            verb=f"TEACHER_ONBOARDING_{onboarding.status}",
            title=subject,
            message=opening,
            related_object_type="teacher_onboarding",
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

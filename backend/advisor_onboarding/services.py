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
from django.core.mail import send_mail
from django.db import transaction
from django.utils import timezone

from notifications.services import create_notifications_for_users

from .models import AdvisorCredential, AdvisorOnboarding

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

    **This is deliberately the only place a row is ever created.** The
    applicant-facing endpoints look an application up and 404 when there isn't
    one, rather than creating it on demand: `has_unapproved_application` reads
    the row's existence as "this account has not been vouched for", so a lazy
    get-or-create would mean an advisor an admin appointed being locked out by
    the act of opening a screen.
    """
    return AdvisorOnboarding.objects.create(
        user=user, status=AdvisorOnboarding.ApplicationStatus.DRAFT
    )


def has_unapproved_application(user):
    """True when this account is waiting on an advisor review.

    Read by `teacher_onboarding.services.can_teach` as well as by this app's
    own permission class, because an advisor applicant is a TEACHER-role
    account and would otherwise fall through that gate — it refuses an account
    holding an unapproved *teacher* application, and somebody who applied as an
    advisor holds none. Course authoring is not something an advisor review
    grants, so it stays shut until this one is decided.
    """
    if not (user and user.is_authenticated and getattr(user, "is_teacher", False)):
        return False
    status = (
        AdvisorOnboarding.objects.filter(user=user)
        .values_list("status", flat=True)
        .first()
    )
    return status is not None and status != AdvisorOnboarding.ApplicationStatus.APPROVED


def can_advise(user):
    """True when this user may act as an advisor.

    Admins always can. A TEACHER-role account can when it carries
    `is_advisor` — which is what every other advisory surface already means by
    the word — and when it is not sitting behind an undecided application of
    its own. The second clause is belt and braces rather than the gate: an
    unapproved applicant has never had `is_advisor` turned on, because
    `apply_to_profiles` is the only thing here that ever sets it.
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

    The last five entries are the verification requirements (see
    `AdvisorOnboarding`'s docstring): somewhere they practise now, a licence
    *or* a resume, a video of their face reading this application's own code,
    their declaration that both are theirs, and the safeguarding declaration.
    A reviewer holding only some of those is being asked to take the rest on
    trust — and the last one is the one a teacher is never asked for, because
    an advisor meets a young person alone.
    """
    missing = []

    if not onboarding.headline.strip():
        missing.append("Add a professional headline.")
    if len(onboarding.bio.strip()) < MIN_BIO_LENGTH:
        missing.append(f"Write a bio of at least {MIN_BIO_LENGTH} characters.")
    if not onboarding.current_role.strip():
        missing.append("Say what your current role is.")
    if not onboarding.current_organization.strip():
        missing.append("Name the organisation you are at now.")
    if onboarding.years_of_experience is None:
        missing.append("State your years of professional experience.")

    if not onboarding.advisory_category.strip():
        missing.append("Choose the speciality you are applying to advise on.")
    if not [item for item in onboarding.expertise if str(item).strip()]:
        missing.append("Add at least one topic you can advise on.")
    if len(onboarding.advisory_statement.strip()) < MIN_ADVISORY_STATEMENT_LENGTH:
        missing.append(
            "Describe how you would advise a young person in at least "
            f"{MIN_ADVISORY_STATEMENT_LENGTH} characters."
        )
    if not onboarding.availability:
        missing.append("Say roughly how much time you can give.")

    practices = list(onboarding.practices.all())
    if not practices:
        missing.append(
            "Add at least one place you practise — your firm, your own practice, "
            "or wherever you are working now."
        )
    elif not any(practice.is_current for practice in practices):
        # They listed somewhere, but every entry is in the past. The question
        # the application asks is where they practise *now*, so this is a real
        # gap rather than a tidier way of saying the same thing.
        missing.append("Mark at least one of those as somewhere you are now.")

    if not onboarding.credentials.filter(
        credential_type__in=AdvisorCredential.QUALIFYING_TYPES
    ).exists():
        missing.append("Upload your professional licence or your resume.")
    if not onboarding.verification_video:
        missing.append(
            "Record and upload your verification video, saying the code on screen."
        )
    if not onboarding.identity_declaration_accepted:
        missing.append("Confirm the declaration that the video and documents are yours.")
    if not onboarding.safeguarding_declaration_accepted:
        missing.append("Read and accept the safeguarding commitment.")

    # --- EMAIL VERIFICATION DISABLED (Dec 2026) ---------------------------
    # Off together with the signup email that would clear it, exactly as the
    # teacher application has it — leaving this on while nothing can be
    # delivered traps every applicant behind a requirement they have no way to
    # satisfy. The two are one switch:
    #     grep -rn "EMAIL VERIFICATION DISABLED" backend frontend/src
    #
    # if not onboarding.user.is_verified:
    #     missing.append(
    #         "Confirm your email address — we sent you a link when you signed up."
    #     )
    # ----------------------------------------------------------------------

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
    url = onboarding.verification_video.url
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
    """Records an admin's decision and, on approval, opens the account up."""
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

    _notify_advisor_of_decision(onboarding)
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
    body = "\n\n".join(
        [
            opening,
            "You can't edit the application while it's being reviewed. If something "
            "needs changing, the team can send it back to you.",
            f"Open your portal: {settings.FRONTEND_URL}/teacherportal",
        ]
    )
    transaction.on_commit(
        lambda: send_mail(
            subject=subject,
            message=body,
            from_email=settings.DEFAULT_FROM_EMAIL,
            recipient_list=[recipient],
            fail_silently=True,
        )
    )


def _notify_advisor_of_decision(onboarding):
    decision = _DECISION_EMAILS.get(onboarding.status)
    if decision is None:
        # Every status an admin can record is in the table above; anything
        # else reaching here is a transition nobody has written copy for, and
        # saying nothing is better than saying the wrong thing.
        return

    subject, opening = decision
    create_notifications_for_users(
        [onboarding.user_id],
        verb=f"ADVISOR_ONBOARDING_{onboarding.status}",
        title=subject,
        message=opening,
        related_object_type="advisor_onboarding",
        related_object_id=onboarding.id,
    )

    body = [opening]
    if onboarding.review_notes.strip():
        body.append(f"Notes from the review team:\n{onboarding.review_notes.strip()}")
    body.append(f"Open your portal: {settings.FRONTEND_URL}/teacherportal")

    recipient = onboarding.user.email
    # on_commit so nothing is announced that a later failure rolls back —
    # `class_sessions` mails its recordings the same way.
    transaction.on_commit(
        lambda: send_mail(
            subject=subject,
            message="\n\n".join(body),
            from_email=settings.DEFAULT_FROM_EMAIL,
            recipient_list=[recipient],
            fail_silently=True,
        )
    )

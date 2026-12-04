"""Upserting the advisory council's accounts, and storing their portraits.

Lifted out of `seeddata` so that **one** implementation serves both the full
seed and `manage.py syncadvisors`, which is the same reason
`advisor/availability_defaults.py` exists: the roster changes whenever the
client corrects a name, confirms a category or sends a photograph, and a full
reseed is a much larger thing to run for one table. Two copies of this would
drift the first time one of them was edited.

It lives here, beside `_advisor_defs` and `seeddata`, rather than in the
`advisor` app, because it reads files the seed ships (`_assets/advisor_images`)
— the same arrangement as the course thumbnails and the product photographs.
`advisor/council.py` is still the roster itself and still live app code, since
the homepage's inquiry endpoint resolves slugs against it.

The roster is **real people**, which is what the four rules in `sync_council`
are about. Read them before changing anything here.
"""

from django.contrib.auth import get_user_model
from django.core.files.base import ContentFile
from django.core.files.storage import default_storage

from advisor.availability_defaults import ensure_default_availability
from instructors.models import InstructorProfile
from users.models import UserProfile

from ._advisor_defs import (
    ADVISOR_DEFS,
    advisor_email,
    advisor_headline,
    advisor_skills,
    image_file_names,
    is_seeded_advisor_avatar,
    legacy_advisor_emails,
    media_path,
    source_path,
)

User = get_user_model()


def store_portraits(on_missing=None):
    """Copy the shipped advisory-council portraits into MEDIA_ROOT.

    Shaped exactly like `seeddata._store_course_images`, and shipped rather
    than downloaded for the same reason: a seed on a server with no outbound
    network still ends with a roster that has faces. An advisor whose file is
    missing from the working tree seeds without an avatar and renders their
    initials, which is what `AdvisorAvatar` is built to do — a missing
    photograph is a blemish, never a reason to abort.

    `on_missing` is called with the list of absent file names rather than
    printed here, so the caller owns its own output style (the seed writes a
    styled warning; the standalone command writes its own).

    Returns {file name: stored media name}.
    """
    stored = {}
    missing = []

    for file_name in image_file_names():
        target = media_path(file_name)
        if default_storage.exists(target):
            stored[file_name] = target
            continue

        source = source_path(file_name)
        if not source.exists():
            missing.append(file_name)
            continue

        with source.open("rb") as handle:
            stored[file_name] = default_storage.save(target, ContentFile(handle.read()))

    if missing and on_missing is not None:
        on_missing(missing)
    return stored


def sync_council(images=None):
    """The Cool Nerdz advisory council, as accounts the portal can list.

    The student portal's "Talk to a person" roster is every active teacher an
    admin flagged `is_advisor` (`messaging.services.advisor_queryset`, the
    single definition the picker and the Q&A thread both read), so putting the
    council in front of students means putting them in that queryset — there
    is no second table of advisors and there should not be one. The public
    homepage is served from `frontend/src/data/advisoryCouncil.js` instead,
    because it is static; `_advisor_defs` documents why the list exists in both
    places and `courses/tests/test_advisor_seed.py` keeps the two in step.

    Four rules, each of which exists because these are real people:

    * **Created with an unusable password**, never `DEFAULT_PASSWORD`. A
      seeded roster is a roster, not a set of credentials to somebody's real
      identity; an advisor who is going to use the portal is invited through
      `users.invitations`, which is the path that lets them choose a password.
    * **Nothing on an existing account is overwritten except the two fields
      this command owns.** A name an admin corrected, an email they replaced
      with the real one, a password the advisor set and an `account_status`
      they changed all survive, exactly as every other upsert in `seeddata`
      preserves admin edits. The one exception is a name arriving with a
      rename — see `move_off_a_legacy_address`.
    * **`is_advisor` is only ever turned on.** An admin who un-flagged
      somebody meant it, and flipping it back would quietly return a person to
      a roster they had been taken off. The same goes for `account_status`: a
      suspended advisor stays suspended.
    * **The portrait is written on a reseed as well as on create**, for the
      reason `_assign_course_thumbnail` is — an environment seeded before a
      photograph arrived would otherwise hold that advisor blank forever — but
      only while the stored avatar is absent or one of ours
      (`is_seeded_advisor_avatar`), so an upload through the portal is left
      alone.

    `images` is `store_portraits()`'s mapping, or None/{} when the caller is
    skipping assets — in which case accounts are upserted and no avatar is
    touched.

    Returns (created, flagged, renamed).
    """
    images = images or {}
    created_count = 0
    updated_count = 0
    renamed_count = 0

    for definition in ADVISOR_DEFS:
        email = advisor_email(definition["slug"])
        renamed_count += move_off_a_legacy_address(definition, email)
        advisor, created = User.objects.get_or_create(
            email=email,
            defaults={
                "username": email,
                "first_name": definition["first_name"],
                "last_name": definition["last_name"],
                "role": User.Roles.TEACHER,
                "is_verified": True,
                "is_advisor": True,
            },
        )

        if created:
            # Deliberately not DEFAULT_PASSWORD: see the docstring.
            advisor.set_unusable_password()
            advisor.save(update_fields=["password"])
            created_count += 1
        elif not advisor.is_advisor:
            advisor.is_advisor = True
            advisor.save(update_fields=["is_advisor", "updated_at"])
            updated_count += 1

        file_name = definition.get("image")
        stored = images.get(file_name) if file_name else None
        profile, _ = UserProfile.objects.get_or_create(user=advisor)
        if stored and avatar_is_ours(profile) and profile.avatar.name != stored:
            profile.avatar = stored
            profile.save(update_fields=["avatar"])

        InstructorProfile.objects.update_or_create(
            user=advisor,
            defaults={
                "headline": advisor_headline(definition),
                "skills": advisor_skills(definition),
            },
        )

        # A fifth rule, and the reason students could not book any of them: an
        # advisor is bookable only while `available_slots` can cut a slot out
        # of their `AdvisorAvailability` windows, and a seeded account arrives
        # with none — so the whole roster showed as "Questions only". The
        # default week is created **only for an advisor who has no calendar at
        # all**, so one who narrowed their hours, or cleared them to stop
        # taking meetings, keeps exactly what they chose across every run. See
        # `advisor/availability_defaults.py`.
        ensure_default_availability(advisor)

    return created_count, updated_count, renamed_count


def move_off_a_legacy_address(definition, email):
    """Carry one advisor's existing account over to its current address.

    The upsert is keyed on email, so changing `ADVISOR_EMAIL_DOMAIN` — or
    replacing a placeholder with the real address the client supplied — would
    otherwise leave the old account behind, holding the questions people had
    sent that advisor, while a second, empty account appeared beside it under
    the new address. Renaming keeps the primary key, so every
    `AdvisorInquiry`, `AdvisorMeeting` and notification pointing at them
    follows along with no FK to rewrite.

    Nothing happens once an environment has been synced, and nothing happens
    if the current address is already taken: an admin who typed the real
    address in by hand owns that account, and a rename would collide with it
    on the unique constraint. Returns 1 if it moved one.
    """
    if User.objects.filter(email__iexact=email).exists():
        return 0

    for legacy in legacy_advisor_emails(definition["slug"]):
        existing = User.objects.filter(email__iexact=legacy).first()
        if existing is None:
            continue
        existing.email = email
        # `username` was set to the address at creation and is unique too, so
        # it moves with it — but only while it still *is* the old address, in
        # case somebody set a real username on the account.
        fields = ["email", "updated_at"]
        if (existing.username or "").lower() == legacy.lower():
            existing.username = email
            fields.append("username")
        # The name travels with the account on this one path, and only here.
        # An address becomes legacy because the roster changed, and one reason
        # it changes is that the client corrected how an advisor's name is
        # spelled — leaving the old spelling on the account would have the
        # portal's picker and the homepage naming the same person
        # differently, which is exactly the drift `test_advisor_seed` exists
        # to catch. Everywhere else the rule still holds: a name on an account
        # already at its current address is never rewritten.
        if existing.first_name != definition["first_name"]:
            existing.first_name = definition["first_name"]
            fields.append("first_name")
        if existing.last_name != definition["last_name"]:
            existing.last_name = definition["last_name"]
            fields.append("last_name")
        existing.save(update_fields=fields)
        return 1

    return 0


def avatar_is_ours(profile):
    """Whether this module may write the profile's avatar.

    True when there is none, or when the one there was put there by a previous
    run. A photograph uploaded through the portal lands directly in `avatars/`
    and is left exactly as it is.
    """
    current = profile.avatar.name if profile.avatar else ""
    return not current or is_seeded_advisor_avatar(current)

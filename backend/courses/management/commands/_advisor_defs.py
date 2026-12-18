"""Where the advisory council's shipped portraits live, for `syncadvisors`.

The roster itself is `advisor.council` — live app code, because the homepage's
inquiry endpoint resolves slugs against it too and a slug must not mean one
advisor there and another here. This module is only the roster's asset half:
which file belongs to whom, where it is copied to inside MEDIA_ROOT, and how to
tell one of ours from a photograph somebody uploaded through the portal.
"""

from pathlib import Path

from advisor.council import (  # noqa: F401  (re-exported for `_advisor_roster`)
    ADVISOR_DEFS,
    ADVISOR_EMAIL_DOMAIN,
    HEADLINE_WITHOUT_CATEGORY,
    HEADLINE_WITH_CATEGORY,
    advisor_email,
    advisor_headline,
    advisor_name,
    advisor_skills,
    legacy_advisor_emails,
)

#: Where the shipped portraits live: in the repository rather than downloaded,
#: so a run on a server with no outbound network still ends with a roster that
#: has faces.
ASSET_DIR = Path(__file__).resolve().parent / "_assets" / "advisor_images"

#: Where a seeded portrait is stored inside MEDIA_ROOT. Its own folder under
#: `avatars/`, so `is_seeded_advisor_avatar` can tell one of ours from a photo
#: an advisor or an admin uploaded through the portal (which lands directly in
#: `avatars/`) and never overwrite the latter.
MEDIA_PREFIX = "avatars/advisors"


def image_file_names():
    """Every portrait this module can ask for, in a stable order."""
    return [d["image"] for d in ADVISOR_DEFS if d.get("image")]


def source_path(file_name):
    """The shipped file behind `file_name`."""
    return ASSET_DIR / file_name


def media_path(file_name):
    """Where `file_name` lives inside MEDIA_ROOT once stored."""
    return f"{MEDIA_PREFIX}/{file_name}"


def is_seeded_advisor_avatar(name):
    """True for an avatar this module put on an advisor.

    `UserProfile.avatar` is also writable from the portal, which uploads to
    `avatars/` directly. Only a name under our own folder may be replaced on a
    reseed — anything else is somebody's own photograph.
    """
    return bool(name) and str(name).startswith(f"{MEDIA_PREFIX}/")

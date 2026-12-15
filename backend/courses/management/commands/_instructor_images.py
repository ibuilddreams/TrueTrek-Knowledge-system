"""The seeded faculty's portraits: which photograph each demo teacher gets.

Like `_course_images.py` and the advisory council's portraits, these are
**shipped in the repository** (`_assets/instructor_images/`, with provenance
and licensing in its CREDITS.md) rather than downloaded at seed time, so a
seed run behind a firewall still ends with a faculty that has faces.

They replaced `https://i.pravatar.cc/400?img=N`, which was fetched per run and
handed out by list position. Two things were wrong with that beyond the
network dependency, and both of them showed: the photographs were unposed
snapshots rather than anything a teacher would put on a profile, and because
position decided who got which, a man's photograph regularly landed on a
woman's name.

So a portrait is mapped to a teacher **by name**, not by position. The mapping
follows the first name's gender only; nothing is read off a surname, which
says nothing about what somebody looks like. Every one of these teachers is
invented and so is their biography — see CREDITS.md, which also carries the
rule that none of these files may ever be used for a real person.
"""

from pathlib import Path

from django.utils.text import slugify

ASSET_DIR = Path(__file__).resolve().parent / "_assets" / "instructor_images"

# Where a seeded portrait is stored inside MEDIA_ROOT. `avatars/` is also where
# a teacher's own upload goes (`UserProfile.avatar`), so the names carry a
# `seed-instructor-` prefix and `is_seeded_avatar` is what tells the two apart.
MEDIA_PREFIX = "avatars"
FILE_PREFIX = "seed-instructor-"


def file_name_for(first_name, last_name):
    """The shipped file that belongs to this teacher."""
    return f"{slugify(f'{first_name} {last_name}')}.jpg"


def image_file_names():
    """Every portrait shipped here, in a stable order."""
    return sorted(path.name for path in ASSET_DIR.glob("*.jpg"))


def source_path(file_name):
    """The shipped file behind `file_name`."""
    return ASSET_DIR / file_name


def media_path(file_name):
    """Where `file_name` lives inside MEDIA_ROOT once stored."""
    return f"{MEDIA_PREFIX}/{FILE_PREFIX}{file_name}"


def is_seeded_avatar(name):
    """True for a photograph this module put on a teacher.

    `UserProfile.avatar` is also written from the portal, where a teacher
    uploads their own photograph into the same `avatars/` folder. Only a name
    this command wrote may be replaced on a reseed; anything else is somebody's
    own upload and is left exactly where it is.
    """
    return bool(name) and str(name).startswith(f"{MEDIA_PREFIX}/{FILE_PREFIX}")

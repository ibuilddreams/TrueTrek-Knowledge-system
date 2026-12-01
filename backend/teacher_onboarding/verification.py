"""The one-time code an applicant reads out in their verification video.

A video of somebody's face proves very little on its own: a clip downloaded
from a public profile shows a face just as well as a recording made for us,
which is the whole reason this application asks for documents *and* a video
rather than treating either as identity verification by itself.

The code is what ties one recording to one application. It is generated when
the application row is created, shown to the applicant on the verification
step and to the reviewer beside the video, and the reviewer's job is simply to
hear it said. A clip that was recorded for something else cannot contain it.

Deliberately short, spoken rather than spelled, and built from words that are
unambiguous over a phone microphone — no digits that sound alike read aloud
(nothing is asked for twice), and no word that could be heard as another.
"""

import secrets

#: Two syllables each, no homophones, nothing that sounds like another entry.
#: Said once into a phone camera, each of these survives a bad microphone.
CODE_WORDS = (
    "ANCHOR",
    "BEACON",
    "CANYON",
    "COMPASS",
    "DELTA",
    "EMBER",
    "FALCON",
    "GARNET",
    "HARBOR",
    "INDIGO",
    "JUNIPER",
    "KESTREL",
    "LANTERN",
    "MERIDIAN",
    "NOVA",
    "ORCHARD",
    "PRISM",
    "QUARRY",
    "RIVER",
    "SUMMIT",
    "TANGENT",
    "UMBER",
    "VERTEX",
    "WILLOW",
)

#: A four-digit tail, so two applicants drawing the same word still read out
#: different codes. `secrets` rather than `random` because the point of the
#: code is that it could not have been guessed before the application existed.
_MIN_NUMBER = 1000
_MAX_NUMBER = 9999


def generate_verification_code():
    """A fresh code, e.g. ``HARBOR-4821``.

    Referenced as a field default, so it must stay importable from this exact
    path — a migration stores the import path, not the function.
    """
    word = secrets.choice(CODE_WORDS)
    number = secrets.randbelow(_MAX_NUMBER - _MIN_NUMBER + 1) + _MIN_NUMBER
    return f"{word}-{number}"

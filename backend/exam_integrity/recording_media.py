"""What the browser is allowed to send, and what we store it as.

The browser's own `MediaRecorder.mimeType` carries its codecs with it —
`video/webm;codecs=vp9,opus` — and the parameters are the browser's business,
not ours: what this server needs to know is the container, so it can refuse
anything it could not play back and pick a file extension. Normalising here
rather than at the call site is the same split `class_sessions.notes_audio`
makes, for the same reason — one place decides, and the view stays about
permissions.
"""

from .constants import RECORDING_MEDIA_TYPES

#: What the recorder should try, best first. Served to the browser inside
#: `services.exam_capture_config` so the two cannot drift: this server has to
#: accept whatever comes back.
PREFERRED_MIME_TYPES = [
    "video/webm;codecs=vp9",
    "video/webm;codecs=vp8",
    "video/webm",
    "video/mp4",
]


class UnsupportedRecordingType(ValueError):
    """The browser sent a container this server will not store."""


def base_type(content_type):
    """`video/webm;codecs=vp9` → `video/webm`, lower-cased and trimmed."""
    return (content_type or "").split(";")[0].strip().lower()


def resolve(content_type):
    """`(stored media type, file extension)`, or raises.

    A missing content type is treated as WebM rather than refused: every
    browser that implements `getDisplayMedia` records WebM, Safari's MP4
    being the one exception and it does set the header. Guessing here costs
    a mislabelled file in a case that should not arise; refusing costs a
    student their exam.
    """
    base = base_type(content_type)
    if not base:
        return "video/webm", RECORDING_MEDIA_TYPES["video/webm"]
    extension = RECORDING_MEDIA_TYPES.get(base)
    if extension is None:
        raise UnsupportedRecordingType(
            f"{base or 'that file'} isn't a video format this server stores."
        )
    return base, extension

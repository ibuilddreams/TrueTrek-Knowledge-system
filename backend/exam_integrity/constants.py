"""The numbers and vocabulary the whole feature is written against.

Kept in one module because three of them are a **contract with the browser**:
the recorder's segment length, its bitrate and the size this server will
accept have to agree, and two files holding two versions of the same number
is how a recording starts being refused at the door halfway through an exam.
`exam_capture_config` serves these to the client for exactly that reason, so
the browser is told what to record rather than guessing.
"""

#: What the browser records the screen in, in seconds. Longer than the class
#: recorder's slice because an exam is quieter work and a sitting is rarely
#: more than an hour — but still short enough that a crashed tab loses a
#: minute of evidence rather than the whole paper.
RECORDING_SEGMENT_SECONDS = 60

#: Deliberately low. This is a record of *what was on the screen*, read by a
#: person deciding whether somebody cheated — not something anybody watches
#: for pleasure. A readable 5fps capture of a question and a cursor costs a
#: fraction of what a smooth one does, and the difference over a 300-student
#: cohort is the difference between a feature that ships and a storage bill
#: nobody signed off.
RECORDING_VIDEO_BITRATE = 250_000
RECORDING_FRAME_RATE = 5

#: The largest single segment this server will store. A minute at the bitrate
#: above is well under 3 MB; the headroom is for a browser that ignores the
#: bitrate hint, which several do.
RECORDING_SEGMENT_MAX_MB = 25

#: A blob this small is an empty container header and nothing else — what a
#: recorder stopped in the same second it started produces. Mirrors
#: `class_sessions/notes_audio.MIN_SEGMENT_BYTES`, for the same reason.
MIN_SEGMENT_BYTES = 1024

#: What the browser is allowed to send us, mapped to the extension we store
#: it under. Anything else is refused at the door rather than stored and
#: found unplayable when somebody is appealing a mark.
RECORDING_MEDIA_TYPES = {
    "video/webm": "webm",
    "video/mp4": "mp4",
    "video/x-matroska": "mkv",
}

#: How long after an exam ends a recording segment may still arrive. The
#: browser flushes its last slice as the paper is submitted, and that upload
#: is racing the submit request — refusing it would throw away the minutes
#: most worth having.
SEGMENT_GRACE_SECONDS = 180

#: How many violations a student may collect before their guardians are told.
#: One stray ⌘C is a slip; a pattern is a conversation somebody needs to
#: have. Overridable per quiz.
DEFAULT_WARNING_THRESHOLD = 3

#: 0 means "never end the paper by itself", and it is the default on purpose.
#: Ending somebody's exam automatically is a punishment handed out by a
#: heuristic that cannot tell a cheat from a misfiring laptop, and the cost
#: of being wrong falls entirely on the student. A teacher who wants it sets
#: it deliberately.
DEFAULT_AUTO_SUBMIT_THRESHOLD = 0

#: How long a guardian's consent link stays good for.
GUARDIAN_CONSENT_LINK_DAYS = 14

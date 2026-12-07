"""Upload rules for a student's application documents.

**The teacher application's rules, imported rather than restated**, for the
reason `advisor_onboarding.validators` imports them: what a file may be is
decided by one thing — whether the reviewer's screen can render it — and that
is the same screen, reading the same kinds of document, for all three
applications. `teacher_onboarding.validators` owns the lists and the reasoning
(why Word is accepted here but refused by `brand_validator`, why the legacy
binary `.doc` is taken anyway, why the video limit is sized by what a phone
records rather than by how long the clip should be); restating them would be
two lists that have to move together and will not.

That last one matters more here than anywhere else: a student records their
verification video on a phone, usually the only camera they have, and a limit
set by how long the clip *ought* to be would refuse the clips young people
actually record.

`student_onboarding` → `teacher_onboarding` is a one-way edge, the direction
`advisor_onboarding` already runs. Nothing in `teacher_onboarding` imports
from here.

These are serializer-field validators and are never named in a migration, so
re-exporting them costs nothing a future move would have to undo — unlike
`verification.generate_verification_code`, which is a field default and
therefore has its own module here.
"""

from teacher_onboarding.validators import (  # noqa: F401  (re-exported)
    ALLOWED_DOCUMENT_TYPES,
    ALLOWED_VIDEO_TYPES,
    MAX_DOCUMENT_SIZE_MB,
    MAX_VIDEO_SIZE_MB,
    validate_credential_document,
    validate_verification_video,
)

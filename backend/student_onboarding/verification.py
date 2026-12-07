"""The one-time code a student applicant reads out in their verification video.

Exactly the teacher and advisor applications' check, and deliberately the
*same* code words: `teacher_onboarding.verification` owns the list, and this
module is a thin re-export so the three applications cannot drift into three
vocabularies of spoken codes.

It is a module of its own rather than an import written at the point of use
because `StudentOnboarding.verification_code` names this function as a field
default, and **a migration stores the import path**. Pointing the field
straight at `teacher_onboarding.verification.generate_verification_code` would
write that app's path into this app's migration, so removing or moving the
teacher application later would break a migration belonging to a different
feature. One stable path per app is what keeps the three independent.

Why a code at all, and why it matters *more* here than on either sibling: a
video of somebody's face proves very little on its own, because a clip
downloaded from a public profile shows a face just as well as a recording made
for us. The code is generated when the application row is created, so a
recording containing it can only have been made after the application existed
and for it. On a teacher's or an advisor's application that answers "is this
the person whose documents these are". On a student's it also answers the
question this programme actually has to ask — **is the applicant a young
person at all**, rather than an adult asking to be put in a cohort full of
minors. That is the whole reason a student records one.
"""

from teacher_onboarding.verification import (  # noqa: F401  (re-exported)
    CODE_WORDS,
    generate_verification_code as _generate_teacher_code,
)


def generate_verification_code():
    """A fresh code, e.g. ``HARBOR-4821``.

    Referenced as a field default, so it must stay importable from this exact
    path — see the module docstring.
    """
    return _generate_teacher_code()

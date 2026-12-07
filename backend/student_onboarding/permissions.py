from rest_framework.permissions import BasePermission

from .services import can_learn


class IsApprovedStudent(BasePermission):
    """A student whose account is cleared to join the programme.

    Lives here rather than in `users.permissions` because approval is this
    app's concept, exactly as `teacher_onboarding.permissions.IsApprovedTeacher`
    and `advisor_onboarding.permissions.IsApprovedAdvisor` do. It is **not** a
    replacement for `users.permissions.IsStudent`, which asks the narrower
    question (is this account a student at all); this one adds "and is not
    sitting behind an undecided application of its own", which only an account
    created through the public signup form can ever be.

    Compose it as `(IsAdmin | IsApprovedStudent)` wherever joining the
    programme is fenced, so admins — who enrol students by hand from the admin
    portal — are unaffected.
    """

    message = (
        "Your application is still being reviewed. "
        "You'll be able to join courses as soon as it has been approved."
    )

    def has_permission(self, request, view):
        return can_learn(request.user)

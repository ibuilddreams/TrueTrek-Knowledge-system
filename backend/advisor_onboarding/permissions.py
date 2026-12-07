from rest_framework.permissions import BasePermission

from .services import can_advise


class IsApprovedAdvisor(BasePermission):
    """An advisor whose account is cleared to meet students.

    Lives here rather than in `users.permissions` because approval is this
    app's concept, exactly as `teacher_onboarding.permissions.IsApprovedTeacher`
    does. It is **not** a replacement for `advisor.permissions.IsActiveAdvisor`,
    which guards the live advisory endpoints and asks a narrower question (is
    this account flagged and still active); this one adds "and is not sitting
    behind an undecided application of its own", which only an account created
    through the public signup form can ever be.

    Compose it as `(IsAdmin | IsApprovedAdvisor)` wherever an advisory write
    needs to be fenced, so admins are unaffected.
    """

    message = (
        "Your advisor application is still under review. "
        "You'll be able to take meetings as soon as it has been approved."
    )

    def has_permission(self, request, view):
        return can_advise(request.user)

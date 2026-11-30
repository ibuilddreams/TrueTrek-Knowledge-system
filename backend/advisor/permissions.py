from rest_framework.permissions import BasePermission

from users.models import CustomUser


class IsActiveAdvisor(BasePermission):
    """A teacher an admin has flagged `is_advisor`, whose account still works.

    The same three conditions `meetings.human_advisors` filters on, read in
    one place so the picker and these endpoints can never disagree about who
    an advisor is. It guards only the advisor's *own* surfaces (their
    availability, responding to a request); which meetings they can see is
    decided by identity in `meetings.visible_meetings`, not by this.
    """

    message = "Only an advisor can do this."

    def has_permission(self, request, view):
        user = request.user
        return bool(
            user
            and user.is_authenticated
            and user.role == CustomUser.Roles.TEACHER
            and user.is_advisor
            and user.account_status == CustomUser.AccountStatus.ACTIVE
        )

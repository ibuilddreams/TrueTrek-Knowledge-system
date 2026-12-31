from rest_framework.permissions import BasePermission

from courses.services import is_course_instructor


class IsExamReviewer(BasePermission):
    """Who may read somebody else's sitting: an admin, or a teacher of the
    course the paper belongs to.

    Resolved per object rather than per request, because "a teacher" is not
    the question — a teacher of *this* course is, and the codebase already
    answers that one way (`courses.services.is_course_instructor`, which the
    content apps' own `IsCourseInstructorOrAdmin` classes are all built on).
    A proctoring log is a record of a named child's desktop, so the rule is
    the narrow one.
    """

    message = "You can't review this exam."

    def has_permission(self, request, view):
        user = request.user
        return bool(
            user
            and user.is_authenticated
            and (user.is_admin or user.is_teacher)
        )

    def has_object_permission(self, request, view, obj):
        user = request.user
        if user.is_admin:
            return True
        course = getattr(getattr(obj, "quiz", None), "course", None)
        return bool(course and is_course_instructor(user, course))

from rest_framework.permissions import BasePermission

from .rooms import Room
from .services import can_access


class CanAccessRoom(BasePermission):
    """A War Room is open to admin, the instructors behind it, and the
    students who hold it — an ACTIVE course enrollment for a course room, an
    ACTIVE pathway enrollment for a pathway room. See warroom.services."""

    def has_permission(self, request, view):
        user = request.user
        if not user or not user.is_authenticated:
            return False

        room = view.get_room()
        if room is None:
            return True  # let the view 404 on a missing course/pathway

        return can_access(user, room)

    def has_object_permission(self, request, view, obj):
        # `obj` is a RoomMessage, which carries exactly one of the two FKs.
        return can_access(request.user, Room(obj.scope, obj.course or obj.pathway))

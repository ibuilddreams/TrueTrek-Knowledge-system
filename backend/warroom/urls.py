from django.urls import path

from .rooms import RoomScope
from .views import RoomListView, RoomMessageDetailView, RoomMessageListCreateView

urlpatterns = [
    path("rooms/", RoomListView.as_view(), name="warroom-room-list"),
    # A room is identified by its *pair* — which kind of subject, and which
    # row — because a course and a pathway can share a primary key, so the
    # scope is a path segment rather than something guessed from the id.
    path(
        "rooms/courses/<int:room_id>/messages/",
        RoomMessageListCreateView.as_view(scope=RoomScope.COURSE),
        name="warroom-course-message-list-create",
    ),
    path(
        "rooms/courses/<int:room_id>/messages/<int:message_id>/",
        RoomMessageDetailView.as_view(scope=RoomScope.COURSE),
        name="warroom-course-message-detail",
    ),
    path(
        "rooms/pathways/<int:room_id>/messages/",
        RoomMessageListCreateView.as_view(scope=RoomScope.PATHWAY),
        name="warroom-pathway-message-list-create",
    ),
    path(
        "rooms/pathways/<int:room_id>/messages/<int:message_id>/",
        RoomMessageDetailView.as_view(scope=RoomScope.PATHWAY),
        name="warroom-pathway-message-detail",
    ),
    # The URLs course rooms had before pathway rooms existed, kept working:
    # `<int:room_id>` can never match the "courses"/"pathways" segment above,
    # so the two shapes coexist.
    path(
        "rooms/<int:room_id>/messages/",
        RoomMessageListCreateView.as_view(scope=RoomScope.COURSE),
        name="warroom-message-list-create",
    ),
    path(
        "rooms/<int:room_id>/messages/<int:message_id>/",
        RoomMessageDetailView.as_view(scope=RoomScope.COURSE),
        name="warroom-message-detail",
    ),
]

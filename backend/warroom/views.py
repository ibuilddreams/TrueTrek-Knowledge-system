from rest_framework import generics
from rest_framework.parsers import FormParser, JSONParser, MultiPartParser
from rest_framework.permissions import IsAuthenticated

from common.pagination import Pagination
from common.response import error_response, success_response
from messaging.validators import validate_message_attachment

from .models import RoomMessage
from .permissions import CanAccessRoom
from .rooms import RoomScope
from .serializers import (
    EditRoomMessageSerializer,
    RoomMessageSerializer,
    RoomSerializer,
    SendRoomMessageSerializer,
)
from .services import (
    RoomMessageDeleteError,
    RoomMessageEditError,
    delete_room_message,
    edit_room_message,
    get_my_rooms,
    get_room,
    get_room_messages,
    send_room_message,
)
from .throttling import RoomMessageSendThrottle


class RoomListView(generics.ListAPIView):
    """Every War Room the current user may open — the pathways they bought
    (or instruct inside, or administer) first, then their courses.

    The list is a plain Python list of `warroom.rooms.Room` rather than a
    queryset, because it spans two tables; `Pagination` is page-number based
    and pages a sequence just as happily.
    """

    serializer_class = RoomSerializer
    permission_classes = [IsAuthenticated]
    pagination_class = Pagination

    def get_queryset(self):
        return get_my_rooms(self.request.user)

    def list(self, request, *args, **kwargs):
        rooms = self.get_queryset()
        page = self.paginate_queryset(rooms)
        serializer = self.get_serializer(page, many=True, context={"request": request})
        paginated_data = self.paginator.get_paginated_response(serializer.data).data
        return success_response(paginated_data, message="Rooms fetched successfully")


class RoomScopedView(generics.GenericAPIView):
    """Shared plumbing for the two message views: resolve which room the URL
    names, and say so in the 404 when it names nothing."""

    # Set per URL (see warroom.urls) — a room is a scope plus an id, never an
    # id on its own.
    scope = RoomScope.COURSE

    def get_room(self):
        return get_room(self.scope, self.kwargs["room_id"])

    def room_not_found_response(self):
        return error_response(
            message=f"{RoomScope.LABELS[self.scope]} does not exist.", status_code=404
        )


class RoomMessageListCreateView(RoomScopedView, generics.ListCreateAPIView):
    permission_classes = [CanAccessRoom]
    pagination_class = Pagination
    # Plain text sends use JSON; sends with an attachment use multipart.
    parser_classes = [JSONParser, MultiPartParser, FormParser]

    def get_throttles(self):
        if self.request.method == "POST":
            return [RoomMessageSendThrottle()]
        return []

    def get_serializer_class(self):
        if self.request.method == "POST":
            return SendRoomMessageSerializer
        return RoomMessageSerializer

    def list(self, request, *args, **kwargs):
        room = self.get_room()
        if room is None:
            return self.room_not_found_response()

        page = self.paginate_queryset(get_room_messages(room))
        serializer = self.get_serializer(page, many=True, context={"request": request})
        paginated_data = self.paginator.get_paginated_response(serializer.data).data
        return success_response(paginated_data, message="Messages fetched successfully")

    def create(self, request, *args, **kwargs):
        room = self.get_room()
        if room is None:
            return self.room_not_found_response()

        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        attachment = serializer.validated_data.get("attachment")
        attachment_category = validate_message_attachment(attachment) if attachment else None

        message = send_room_message(
            room,
            request.user,
            body=serializer.validated_data.get("body", ""),
            attachment=attachment,
            attachment_category=attachment_category,
        )

        return success_response(
            RoomMessageSerializer(message, context={"request": request}).data,
            message="Message sent successfully",
            status_code=201,
        )


class RoomMessageDetailView(RoomScopedView):
    http_method_names = ["patch", "delete", "head", "options"]
    permission_classes = [CanAccessRoom]
    serializer_class = EditRoomMessageSerializer

    def _get_message(self, room):
        return RoomMessage.objects.filter(
            pk=self.kwargs["message_id"], **room.message_filter
        ).first()

    def _resolve(self, request):
        """(room, message, error_response) — the two 404s both verbs share."""
        room = self.get_room()
        if room is None:
            return None, None, self.room_not_found_response()
        message = self._get_message(room)
        if message is None:
            return room, None, error_response(message="Message does not exist.", status_code=404)
        self.check_object_permissions(request, message)
        return room, message, None

    def patch(self, request, *args, **kwargs):
        _room, message, error = self._resolve(request)
        if error is not None:
            return error

        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        try:
            message = edit_room_message(message, request.user, serializer.validated_data["body"])
        except RoomMessageEditError as exc:
            return error_response(message=str(exc), status_code=403)

        return success_response(
            RoomMessageSerializer(message, context={"request": request}).data,
            message="Message updated successfully",
        )

    def delete(self, request, *args, **kwargs):
        _room, message, error = self._resolve(request)
        if error is not None:
            return error

        try:
            message = delete_room_message(message, request.user)
        except RoomMessageDeleteError as exc:
            return error_response(message=str(exc), status_code=403)

        return success_response(
            RoomMessageSerializer(message, context={"request": request}).data,
            message="Message deleted successfully",
        )

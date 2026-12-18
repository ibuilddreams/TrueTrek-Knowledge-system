from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.views import APIView

from common.response import error_response, success_response
from student_onboarding.permissions import IsApprovedStudent
from users.permissions import IsStudent

from .catalog import serialize_catalog
from .serializers import MembershipCheckoutSerializer, MembershipSerializer
from .services import (
    MembershipCheckoutError,
    cancel_membership,
    checkout_membership,
    get_current_membership,
)


class MembershipCatalogView(APIView):
    permission_classes = [AllowAny]

    def get(self, request):
        return success_response(
            serialize_catalog(), message="Membership plans fetched successfully"
        )


class MyMembershipView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        membership = get_current_membership(request.user)
        data = MembershipSerializer(membership).data if membership else None
        return success_response(data, message="Membership fetched successfully")


class MembershipCheckoutView(APIView):
    permission_classes = [IsStudent, IsApprovedStudent]

    def post(self, request):
        serializer = MembershipCheckoutSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        try:
            membership = checkout_membership(
                request.user,
                serializer.validated_data["plan"],
                serializer.validated_data["interval"],
            )
        except MembershipCheckoutError as exc:
            return error_response(message=str(exc), status_code=400)
        return success_response(
            MembershipSerializer(membership).data,
            message="Payment successful — your membership is ready.",
        )


class MembershipCancelView(APIView):
    permission_classes = [IsStudent]

    def post(self, request):
        try:
            membership = cancel_membership(request.user)
        except MembershipCheckoutError as exc:
            return error_response(message=str(exc), status_code=400)
        return success_response(
            MembershipSerializer(membership).data,
            message="Membership cancelled. Access stays until the current period ends.",
        )

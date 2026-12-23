from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.views import APIView

from common.response import error_response, success_response
from payments.gating import refuse_if_gateway_enforced
from student_onboarding.permissions import IsApprovedStudent
from users.permissions import IsStudent

from .catalog import serialize_catalog
from .serializers import MembershipCheckoutSerializer, MembershipSerializer
from .models import Membership
from .services import (
    MembershipCheckoutError,
    cancel_membership,
    checkout_membership,
    pause_membership,
    resume_membership,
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
        membership = Membership.objects.filter(user=request.user).first()
        if membership is not None:
            from .services import sync_membership_access

            sync_membership_access(request.user, membership)
            membership.refresh_from_db()
        data = MembershipSerializer(membership).data if membership else None
        return success_response(data, message="Membership fetched successfully")


class MembershipCheckoutView(APIView):
    permission_classes = [IsStudent, IsApprovedStudent]

    def post(self, request):
        # Payment comes first now. `payments` opens a Stripe Checkout
        # Session and calls the service below once the money has
        # actually arrived, so this endpoint — which grants outright —
        # refuses while a real gateway is configured.
        refusal = refuse_if_gateway_enforced()
        if refusal is not None:
            return refusal

        serializer = MembershipCheckoutSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        try:
            membership = checkout_membership(
                request.user,
                serializer.validated_data["plan"],
                serializer.validated_data["interval"],
                sponsor_code=serializer.validated_data.get("sponsor_code") or None,
            )
        except MembershipCheckoutError as exc:
            return error_response(message=str(exc), status_code=400)
        return success_response(
            MembershipSerializer(membership).data,
            message="Payment successful — your membership is ready.",
        )


class MembershipPauseView(APIView):
    permission_classes = [IsStudent]

    def post(self, request):
        try:
            membership = pause_membership(request.user)
        except MembershipCheckoutError as exc:
            return error_response(message=str(exc), status_code=400)
        return success_response(
            MembershipSerializer(membership).data,
            message="Membership paused. Access stays until you resume or the period ends.",
        )


class MembershipResumeView(APIView):
    permission_classes = [IsStudent]

    def post(self, request):
        try:
            membership = resume_membership(request.user)
        except MembershipCheckoutError as exc:
            return error_response(message=str(exc), status_code=400)
        return success_response(
            MembershipSerializer(membership).data,
            message="Membership resumed.",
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

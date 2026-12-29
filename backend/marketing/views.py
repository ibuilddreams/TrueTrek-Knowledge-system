from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.views import APIView

from common.response import error_response, success_response
from users.permissions import IsAdmin, IsStudent

from .models import SeasonalSprint, SponsorCode
from .retention import (
    _drill_payload,
    calendar_payload,
    diagnostic_payload,
    impact_snapshot,
    invite_graduating_families,
    refresher_question,
    save_coach_contact,
    save_pathway_cart,
    save_weekly_hours,
    submit_diagnostic,
    submit_refresher,
    trial_lesson_payload,
)
from .models import MarketingSetting
from .serializers import (
    SeasonalSprintSerializer,
    SponsorCodeSerializer,
    SponsorCodeWriteSerializer,
)
from .services import (
    MarketingError,
    attach_referral,
    marketing_snapshot,
    preview_referral_pass,
    referral_code_for,
)


class MyMarketingView(APIView):
    permission_classes = [IsAuthenticated, IsStudent]

    def get(self, request):
        referral_code_for(request.user)
        return success_response(
            marketing_snapshot(request.user),
            message="Marketing offers fetched successfully",
        )


class CheckReferralView(APIView):
    permission_classes = [IsAuthenticated, IsStudent]

    def post(self, request):
        try:
            payload = preview_referral_pass(
                request.user,
                request.data.get("course_id"),
                request.data.get("code"),
            )
        except MarketingError as exc:
            return error_response(message=str(exc), status_code=400)
        return success_response(payload, message="Referral code is valid.")


class AttachReferralView(APIView):
    permission_classes = [IsAuthenticated, IsStudent]

    def post(self, request):
        try:
            attach_referral(request.user, request.data.get("code"))
        except MarketingError as exc:
            return error_response(message=str(exc), status_code=400)
        return success_response(
            marketing_snapshot(request.user),
            message="Referral code saved.",
        )


class PathwayCartView(APIView):
    permission_classes = [IsAuthenticated, IsStudent]

    def post(self, request):
        save_pathway_cart(request.user, request.data.get("pathway_ids") or [])
        return success_response(
            marketing_snapshot(request.user),
            message="Pathway cart saved.",
        )


class TrialLessonView(APIView):
    permission_classes = [IsAuthenticated, IsStudent]

    def get(self, request):
        payload = trial_lesson_payload(request.user)
        if payload is None:
            return error_response(message="No trial lesson is open.", status_code=404)
        return success_response(payload, message="Trial lesson fetched successfully")


class ActivationCalendarView(APIView):
    permission_classes = [IsAuthenticated, IsStudent]

    def get(self, request):
        return success_response(
            calendar_payload(request.user),
            message="Calendar reminder ready",
        )


class ActiveSprintView(APIView):
    permission_classes = [AllowAny]

    def get(self, request):
        from .retention import active_sprint

        sprint = active_sprint()
        return success_response(
            SeasonalSprintSerializer(sprint).data if sprint else None,
            message="Seasonal sprint fetched successfully",
        )


class SponsorCodeListCreateView(APIView):
    permission_classes = [IsAdmin]

    def get(self, request):
        rows = SponsorCode.objects.all()
        return success_response(
            SponsorCodeSerializer(rows, many=True).data,
            message="Sponsor codes fetched successfully",
        )

    def post(self, request):
        serializer = SponsorCodeWriteSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        sponsor = serializer.save(created_by=request.user)
        return success_response(
            SponsorCodeSerializer(sponsor).data,
            message="Sponsor code created successfully",
            status_code=201,
        )


class SeasonalSprintListCreateView(APIView):
    permission_classes = [IsAdmin]

    def get(self, request):
        rows = SeasonalSprint.objects.all()
        return success_response(
            SeasonalSprintSerializer(rows, many=True).data,
            message="Seasonal sprints fetched successfully",
        )

    def post(self, request):
        serializer = SeasonalSprintSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        sprint = serializer.save()
        from .retention import schedule_sprint_session

        schedule_sprint_session(sprint)
        sprint.refresh_from_db()
        return success_response(
            SeasonalSprintSerializer(sprint).data,
            message="Seasonal sprint created successfully",
            status_code=201,
        )


class ImpactSnapshotView(APIView):
    permission_classes = [IsAdmin]

    def get(self, request):
        return success_response(
            impact_snapshot(),
            message="Impact snapshot fetched successfully",
        )


class CoachContactView(APIView):
    permission_classes = [IsAuthenticated, IsStudent]

    def post(self, request):
        email = (request.data.get("coach_email") or "").strip()
        if email:
            from django.core.exceptions import ValidationError
            from django.core.validators import validate_email

            try:
                validate_email(email)
            except ValidationError:
                return error_response(message="Enter a valid coach email.", status_code=400)
        contact = save_coach_contact(
            request.user,
            request.data.get("coach_name"),
            email,
        )
        return success_response(
            {"coach_name": contact.coach_name, "coach_email": contact.coach_email},
            message="Coach contact saved.",
        )


class WeeklyTargetView(APIView):
    permission_classes = [IsAuthenticated, IsStudent]

    def post(self, request):
        plan = save_weekly_hours(request.user, request.data.get("weekly_hours"))
        if plan is None:
            return error_response(
                message="Enter your weekly target as a number of hours.",
                status_code=400,
            )
        return success_response(
            {"weekly_hours": plan.weekly_hours, "weekly_target": plan.weekly_target},
            message="Weekly target saved.",
        )


class DiagnosticView(APIView):
    permission_classes = [IsAuthenticated, IsStudent]

    def get(self, request):
        return success_response(
            diagnostic_payload(request.user),
            message="Diagnostic fetched successfully",
        )

    def post(self, request):
        plan = submit_diagnostic(request.user, request.data.get("option_id"))
        if plan is None:
            return error_response(message="Choose one diagnostic answer.", status_code=400)
        payload = diagnostic_payload(request.user) or {}
        payload["day1_drill_on"] = plan.day1_drill_on
        payload["weekly_target"] = plan.weekly_target
        return success_response(
            payload,
            message="Diagnostic saved. Day 1 Daily Drill is assigned.",
        )


class RefresherView(APIView):
    permission_classes = [IsAuthenticated, IsStudent]

    def get(self, request):
        payload = _drill_payload(refresher_question()) or {}
        session = None
        from .retention import next_live_session

        upcoming = next_live_session()
        if upcoming:
            session = {"id": upcoming.id, "title": upcoming.title, "scheduled_at": upcoming.scheduled_at}
        payload["live_session"] = session
        payload["minutes"] = 10
        return success_response(payload, message="Refresher drill fetched successfully")

    def post(self, request):
        attempt = submit_refresher(request.user, request.data.get("option_id"))
        if attempt is None:
            return error_response(message="Choose one refresher answer.", status_code=400)
        return success_response({"completed": True}, message="Refresher drill saved.")


class ReferrerCreditView(APIView):
    permission_classes = [IsAdmin]

    def get(self, request):
        setting = MarketingSetting.load()
        return success_response(
            {"referrer_credit_amount": setting.referrer_credit_amount},
            message="Referrer credit fetched successfully",
        )

    def post(self, request):
        from decimal import Decimal, InvalidOperation

        raw = request.data.get("referrer_credit_amount")
        setting = MarketingSetting.load()
        if raw in (None, ""):
            setting.referrer_credit_amount = None
        else:
            try:
                amount = Decimal(str(raw))
            except (InvalidOperation, TypeError, ValueError):
                return error_response(message="Enter the referrer credit amount.", status_code=400)
            if amount <= 0:
                return error_response(message="Referrer credit must be greater than zero.", status_code=400)
            setting.referrer_credit_amount = amount
        setting.save(update_fields=["referrer_credit_amount", "updated_at"])
        return success_response(
            {
                "referrer_credit_amount": (
                    str(setting.referrer_credit_amount)
                    if setting.referrer_credit_amount is not None
                    else None
                )
            },
            message="Referrer credit saved.",
        )


class AllAccessInviteView(APIView):
    permission_classes = [IsAdmin]

    def post(self, request):
        sent = invite_graduating_families()
        return success_response(
            {"sent": sent},
            message="Team Access invites sent.",
        )

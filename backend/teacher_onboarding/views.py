from django.db.models import Count, Q
from rest_framework import generics
from rest_framework.permissions import IsAuthenticated

from common.pagination import Pagination
from common.response import error_response, success_response
from users.permissions import IsAdmin, IsTeacher

from .models import TeacherCredential, TeacherOnboarding, TeachingPlatform
from .serializers import (
    AdminTeacherOnboardingListSerializer,
    TeacherCredentialCreateSerializer,
    TeacherOnboardingReviewSerializer,
    TeacherOnboardingSerializer,
    TeacherOnboardingUpdateSerializer,
    TeachingPlatformWriteSerializer,
)
from .services import (
    MAX_CREDENTIALS,
    MAX_TEACHING_PLATFORMS,
    access_state,
    delete_credential,
    delete_teaching_platform,
    get_onboarding,
    missing_requirements,
    review_onboarding,
    submit_onboarding,
)

NOT_EDITABLE_MESSAGE = (
    "Your application is with the review team and can't be edited right now."
)
# A teacher an admin created holds no application and needs none, so every
# teacher-facing endpoint here answers them with this rather than quietly
# creating one — holding a row is what `services.can_teach` gates on.
NO_APPLICATION_MESSAGE = "There is no teacher application for this account."


def _no_application():
    return error_response(message=NO_APPLICATION_MESSAGE, status_code=404)


class TeacherOnboardingAccessView(generics.GenericAPIView):
    """What the portal gates on: does this account need an approved
    application, and does it have one?

    Deliberately `IsAuthenticated` rather than `IsTeacher` — every portal asks
    this on load, and a student or admin getting a clean "nothing required"
    is a better answer than a 403 they then have to interpret.
    """

    permission_classes = [IsAuthenticated]
    serializer_class = TeacherOnboardingSerializer  # for schema generation only

    def get(self, request):
        return success_response(
            access_state(request.user), message="Onboarding status fetched successfully"
        )


class MyTeacherOnboardingView(generics.GenericAPIView):
    """The teacher's own application, saved a step at a time.

    404s for a teacher who has none — see NO_APPLICATION_MESSAGE above."""

    permission_classes = [IsTeacher]

    def get_serializer_class(self):
        if self.request.method == "PATCH":
            return TeacherOnboardingUpdateSerializer
        return TeacherOnboardingSerializer

    def get_object(self):
        return get_onboarding(self.request.user)

    def get(self, request):
        onboarding = self.get_object()
        if onboarding is None:
            return _no_application()
        return success_response(
            TeacherOnboardingSerializer(onboarding, context=self.get_serializer_context()).data,
            message="Application fetched successfully",
        )

    def patch(self, request):
        onboarding = self.get_object()
        if onboarding is None:
            return _no_application()
        if not onboarding.is_editable:
            return error_response(message=NOT_EDITABLE_MESSAGE, status_code=400)

        serializer = self.get_serializer(onboarding, data=request.data, partial=True)
        serializer.is_valid(raise_exception=True)
        updated = serializer.save()
        return success_response(
            TeacherOnboardingSerializer(updated, context=self.get_serializer_context()).data,
            message="Application saved successfully",
        )


class TeacherOnboardingSubmitView(generics.GenericAPIView):
    """Hands a complete application to the admins."""

    permission_classes = [IsTeacher]
    serializer_class = TeacherOnboardingSerializer

    def post(self, request):
        onboarding = get_onboarding(request.user)
        if onboarding is None:
            return _no_application()
        if not onboarding.is_editable:
            return error_response(
                message="This application has already been submitted.", status_code=400
            )

        missing = missing_requirements(onboarding)
        if missing:
            # The same list the review step shows as a checklist, so a submit
            # the server refuses is one the screen already flagged.
            return error_response(
                message="Your application isn't complete yet. " + " ".join(missing),
                status_code=400,
            )

        submitted = submit_onboarding(onboarding)
        return success_response(
            TeacherOnboardingSerializer(submitted, context=self.get_serializer_context()).data,
            message="Application submitted for review",
        )


class MyTeachingPlatformListCreateView(generics.GenericAPIView):
    """Where the current teacher says they teach — Udemy, a school, anywhere.

    Shaped exactly like the credential endpoints below rather than folded into
    the application PATCH, for the same reason those are separate: each entry
    is its own row with its own validation, and a wizard step that adds one at
    a time has nothing for the step save to batch.
    """

    permission_classes = [IsTeacher]
    serializer_class = TeachingPlatformWriteSerializer

    def get_serializer_context(self):
        context = super().get_serializer_context()
        # The duplicate check needs to know whose application this is, and a
        # create has no instance to read it from.
        context["onboarding"] = getattr(self, "onboarding", None)
        return context

    def post(self, request):
        onboarding = get_onboarding(request.user)
        if onboarding is None:
            return _no_application()
        if not onboarding.is_editable:
            return error_response(message=NOT_EDITABLE_MESSAGE, status_code=400)
        if onboarding.teaching_platforms.count() >= MAX_TEACHING_PLATFORMS:
            return error_response(
                message=f"You can add up to {MAX_TEACHING_PLATFORMS} places.",
                status_code=400,
            )

        self.onboarding = onboarding
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        platform = serializer.save(onboarding=onboarding)
        return success_response(
            serializer.to_representation(platform),
            message="Added successfully",
            status_code=201,
        )


class MyTeachingPlatformDetailView(generics.GenericAPIView):
    """Editing or removing one of those entries. Another teacher's row is a
    404, never a 403 — the same rule the custom-pathway endpoints follow."""

    permission_classes = [IsTeacher]
    serializer_class = TeachingPlatformWriteSerializer

    def get_queryset(self):
        return TeachingPlatform.objects.filter(
            onboarding__user=self.request.user
        ).select_related("onboarding")

    def _get_editable(self, pk):
        """The row, plus the refusal to use instead of it."""
        platform = self.get_queryset().filter(pk=pk).first()
        if platform is None:
            return None, error_response(message="Entry not found.", status_code=404)
        if not platform.onboarding.is_editable:
            return None, error_response(message=NOT_EDITABLE_MESSAGE, status_code=400)
        return platform, None

    def patch(self, request, pk):
        platform, refusal = self._get_editable(pk)
        if refusal is not None:
            return refusal

        serializer = self.get_serializer(platform, data=request.data, partial=True)
        serializer.is_valid(raise_exception=True)
        updated = serializer.save()
        return success_response(
            serializer.to_representation(updated), message="Saved successfully"
        )

    def delete(self, request, pk):
        platform, refusal = self._get_editable(pk)
        if refusal is not None:
            return refusal

        delete_teaching_platform(platform)
        return success_response(None, message="Removed successfully")


class MyTeacherCredentialListCreateView(generics.GenericAPIView):
    """Degrees, resumes and other documents on the teacher's own application."""

    permission_classes = [IsTeacher]
    serializer_class = TeacherCredentialCreateSerializer

    def post(self, request):
        onboarding = get_onboarding(request.user)
        if onboarding is None:
            return _no_application()
        if not onboarding.is_editable:
            return error_response(message=NOT_EDITABLE_MESSAGE, status_code=400)
        if onboarding.credentials.count() >= MAX_CREDENTIALS:
            return error_response(
                message=f"You can attach up to {MAX_CREDENTIALS} documents.", status_code=400
            )

        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        credential = serializer.save(onboarding=onboarding)
        return success_response(
            serializer.to_representation(credential),
            message="Document uploaded successfully",
            status_code=201,
        )


class MyTeacherCredentialDetailView(generics.GenericAPIView):
    """Editing or removing a document from the current teacher's own
    application. Another teacher's document is a 404, never a 403 — the same
    rule the custom-pathway endpoints follow."""

    permission_classes = [IsTeacher]
    serializer_class = TeacherCredentialCreateSerializer

    def get_queryset(self):
        return TeacherCredential.objects.filter(
            onboarding__user=self.request.user
        ).select_related("onboarding")

    def _get_editable(self, pk):
        credential = self.get_queryset().filter(pk=pk).first()
        if credential is None:
            return None, error_response(message="Document not found.", status_code=404)
        if not credential.onboarding.is_editable:
            return None, error_response(message=NOT_EDITABLE_MESSAGE, status_code=400)
        return credential, None

    def patch(self, request, pk):
        # Same shape as teaching-platform edit: fix a mistake without deleting
        # the row and creating it again from scratch.
        credential, refusal = self._get_editable(pk)
        if refusal is not None:
            return refusal

        serializer = self.get_serializer(credential, data=request.data, partial=True)
        serializer.is_valid(raise_exception=True)
        updated = serializer.save()
        return success_response(
            serializer.to_representation(updated), message="Document updated successfully"
        )

    def delete(self, request, pk):
        credential, refusal = self._get_editable(pk)
        if refusal is not None:
            return refusal

        delete_credential(credential)
        return success_response(None, message="Document removed successfully")


class AdminTeacherOnboardingListView(generics.ListAPIView):
    """The review queue."""

    permission_classes = [IsAdmin]
    pagination_class = Pagination
    serializer_class = AdminTeacherOnboardingListSerializer

    def get_queryset(self):
        queryset = TeacherOnboarding.objects.select_related("user", "reviewed_by").annotate(
            # `distinct=True` on both: two counts over two different joins
            # multiply each other's rows, so without it an application with
            # three documents and two platforms reports six of each.
            credentials_count=Count("credentials", distinct=True),
            teaching_platforms_count=Count("teaching_platforms", distinct=True),
        )

        params = self.request.query_params

        # A comma-separated list as well as a single value, because two of the
        # admin queue's tabs cover more than one status — "Awaiting review" is
        # SUBMITTED plus UNDER_REVIEW, and "Still drafting" is DRAFT plus
        # CHANGES_REQUESTED. Filtering those client-side would mean merging two
        # paginated responses, which cannot be paged correctly. A single value
        # still behaves exactly as it did.
        status_filter = params.get("status")
        if status_filter:
            statuses = [s.strip().upper() for s in status_filter.split(",") if s.strip()]
            if statuses:
                queryset = queryset.filter(status__in=statuses)

        search = params.get("search")
        if search:
            queryset = queryset.filter(
                Q(user__name__icontains=search)
                | Q(user__email__icontains=search)
                | Q(user__username__icontains=search)
                | Q(headline__icontains=search)
            )

        # Waiting applications first, then the most recently submitted — the
        # queue's own axis, not the model's Meta ordering, exactly as
        # `quests.AdminQuestSubmissionsView` re-orders for its feed.
        return queryset.order_by("-submitted_at", "-updated_at")

    def list(self, request, *args, **kwargs):
        queryset = self.filter_queryset(self.get_queryset())
        page = self.paginate_queryset(queryset)
        serializer = self.get_serializer(page, many=True)
        paginated_data = self.paginator.get_paginated_response(serializer.data).data
        return success_response(paginated_data, message="Applications fetched successfully")


class AdminTeacherOnboardingSummaryView(generics.GenericAPIView):
    """Counts per status for the queue header — one query rather than the
    table trying to total a paginated list it can only see one page of."""

    permission_classes = [IsAdmin]
    serializer_class = AdminTeacherOnboardingListSerializer  # schema only

    def get(self, request):
        counts = {
            row["status"]: row["total"]
            for row in TeacherOnboarding.objects.values("status").annotate(total=Count("id"))
        }
        data = {
            status.value: counts.get(status.value, 0)
            for status in TeacherOnboarding.ApplicationStatus
        }
        data["AWAITING_REVIEW"] = sum(
            counts.get(status.value, 0) for status in TeacherOnboarding.QUEUED_STATUSES
        )
        data["TOTAL"] = sum(counts.values())
        return success_response(data, message="Summary fetched successfully")


class AdminTeacherOnboardingDetailView(generics.GenericAPIView):
    """One application in full, and the decision on it."""

    permission_classes = [IsAdmin]

    def get_serializer_class(self):
        if self.request.method == "PATCH":
            return TeacherOnboardingReviewSerializer
        return TeacherOnboardingSerializer

    def get_queryset(self):
        return TeacherOnboarding.objects.select_related("user", "reviewed_by").prefetch_related(
            "credentials", "teaching_platforms"
        )

    def get_object(self, pk):
        return self.get_queryset().filter(pk=pk).first()

    def get(self, request, pk):
        onboarding = self.get_object(pk)
        if onboarding is None:
            return error_response(message="Application not found.", status_code=404)
        return success_response(
            TeacherOnboardingSerializer(onboarding, context=self.get_serializer_context()).data,
            message="Application fetched successfully",
        )

    def patch(self, request, pk):
        onboarding = self.get_object(pk)
        if onboarding is None:
            return error_response(message="Application not found.", status_code=404)

        serializer = self.get_serializer(onboarding, data=request.data, partial=True)
        serializer.is_valid(raise_exception=True)
        reviewed = review_onboarding(
            onboarding,
            admin=request.user,
            status=serializer.validated_data["status"],
            notes=serializer.validated_data.get("review_notes", ""),
        )
        # A rejection that closed the account leaves nothing to serialize —
        # the application went with the user by cascade — so the answer is the
        # message alone. The admin screen closes the dialog and reloads the
        # queue on any success, and the row is simply no longer in it.
        if getattr(reviewed, "account_removed", False):
            return success_response(
                None,
                message="Application rejected and the account removed.",
            )

        return success_response(
            TeacherOnboardingSerializer(reviewed, context=self.get_serializer_context()).data,
            message="Application updated successfully",
        )

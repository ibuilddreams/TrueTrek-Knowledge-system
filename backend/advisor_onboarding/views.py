from django.db import IntegrityError
from django.db.models import Count, Q
from rest_framework import generics
from rest_framework.permissions import IsAuthenticated

from common.pagination import Pagination
from common.response import error_response, success_response
from users.permissions import IsAdmin, IsTeacher

from .categories import ADVISORY_CATEGORIES
from .models import AdvisorCredential, AdvisorOnboarding, AdvisorPractice
from .serializers import (
    AdminAdvisorOnboardingListSerializer,
    AdvisorCredentialCreateSerializer,
    AdvisorOnboardingReviewSerializer,
    AdvisorOnboardingSerializer,
    AdvisorOnboardingUpdateSerializer,
    AdvisorPracticeWriteSerializer,
)
from .services import (
    MAX_CREDENTIALS,
    MAX_PRACTICES,
    access_state,
    can_apply_as_advisor,
    delete_credential,
    delete_practice,
    get_onboarding,
    missing_requirements,
    review_onboarding,
    start_onboarding_for_teacher,
    submit_onboarding,
)

NOT_EDITABLE_MESSAGE = (
    "Your application is with the review team and can't be edited right now."
)
# An advisor an admin appointed holds no application and needs none, so every
# applicant-facing endpoint here answers them with this rather than quietly
# creating one — holding a row is what the gate reads.
NO_APPLICATION_MESSAGE = "There is no advisor application for this account."


def _no_application():
    return error_response(message=NO_APPLICATION_MESSAGE, status_code=404)


class AdvisorOnboardingAccessView(generics.GenericAPIView):
    """What the portal gates on: does this account need an approved advisor
    application, and does it have one?

    Deliberately `IsAuthenticated` rather than `IsTeacher` — every portal asks
    this on load, and a student or admin getting a clean "nothing required" is
    a better answer than a 403 they then have to interpret. It is the same
    contract `teacher_onboarding`'s status endpoint answers, so one hook shape
    serves both.
    """

    permission_classes = [IsAuthenticated]
    serializer_class = AdvisorOnboardingSerializer  # for schema generation only

    def get(self, request):
        return success_response(
            access_state(request.user), message="Onboarding status fetched successfully"
        )


class AdvisoryCategoryListView(generics.GenericAPIView):
    """The specialities an application may be submitted under.

    Served rather than hard-coded in the browser because the list is
    *derived from the live council roster* (`categories.py`): a seat added to
    `advisor.council.ADVISOR_DEFS` has to become applicable without a frontend
    release, or the dropdown and the rail disagree about what the council is.

    Open to any signed-in user: it is a list of topic names, the same ones the
    public homepage already prints beside each advisor.
    """

    permission_classes = [IsAuthenticated]
    serializer_class = AdvisorOnboardingSerializer  # for schema generation only

    def get(self, request):
        return success_response(
            {"categories": ADVISORY_CATEGORIES},
            message="Advisory specialities fetched successfully",
        )


class MyAdvisorOnboardingView(generics.GenericAPIView):
    """The applicant's own application, saved a step at a time.

    404s for an account that has none — see NO_APPLICATION_MESSAGE above."""

    permission_classes = [IsTeacher]

    def get_serializer_class(self):
        if self.request.method == "PATCH":
            return AdvisorOnboardingUpdateSerializer
        return AdvisorOnboardingSerializer

    def get_object(self):
        return get_onboarding(self.request.user)

    def get(self, request):
        onboarding = self.get_object()
        if onboarding is None:
            return _no_application()
        return success_response(
            AdvisorOnboardingSerializer(onboarding, context=self.get_serializer_context()).data,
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
            AdvisorOnboardingSerializer(updated, context=self.get_serializer_context()).data,
            message="Application saved successfully",
        )


class AdvisorOnboardingStartView(generics.GenericAPIView):
    """Opens an advisor application for a teacher who is already here.

    The portal's own door into this app, and the counterpart of
    `users.SignupSerializer` creating one for somebody who signed up as an
    advisor. It exists because the two kinds of applicant arrive from opposite
    directions: the signup form hands an unvetted account an application it
    must pass, while this hands a vetted teacher an application that adds to
    what they already have and takes nothing away if it is refused
    (`AdvisorOnboarding.Origin`).

    **Creating the row is the only thing this does**, and it is idempotent in
    the way that matters: an account that already holds an application is
    handed that one back rather than refused, so a double-tapped button, a
    retried request and a second tab all land on the same draft. Everything
    after this is the wizard's existing `/me/` endpoints, unchanged.
    """

    permission_classes = [IsTeacher]
    serializer_class = AdvisorOnboardingSerializer

    def post(self, request):
        existing = get_onboarding(request.user)
        if existing is not None:
            return success_response(
                AdvisorOnboardingSerializer(
                    existing, context=self.get_serializer_context()
                ).data,
                message="You already have an advisor application.",
            )

        if not can_apply_as_advisor(request.user):
            # Which of the two it is matters to the person reading it: one is
            # "you already have this" and the other is "finish the application
            # you are already in". Anything else that reaches here is a
            # teacher account whose own application has not been decided.
            if getattr(request.user, "is_advisor", False):
                message = (
                    "You are already on the advisory council — there is nothing "
                    "to apply for."
                )
            else:
                message = (
                    "Your teaching application needs to be approved before you "
                    "can apply to advise."
                )
            return error_response(message=message, status_code=400)

        try:
            onboarding = start_onboarding_for_teacher(request.user)
        except IntegrityError:
            # Two requests raced the OneToOne — a double-tapped button or a
            # second tab. The row one of them wrote is the right answer, so
            # this is the same reply the check at the top of this method
            # would have given a moment later.
            onboarding = get_onboarding(request.user)

        if onboarding is None:
            return error_response(
                message="Unable to start your advisor application.", status_code=400
            )

        return success_response(
            AdvisorOnboardingSerializer(
                onboarding, context=self.get_serializer_context()
            ).data,
            message="Advisor application started",
            status_code=201,
        )


class AdvisorOnboardingSubmitView(generics.GenericAPIView):
    """Hands a complete application to the admins."""

    permission_classes = [IsTeacher]
    serializer_class = AdvisorOnboardingSerializer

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
            AdvisorOnboardingSerializer(submitted, context=self.get_serializer_context()).data,
            message="Application submitted for review",
        )


class MyAdvisorPracticeListCreateView(generics.GenericAPIView):
    """Where the current applicant says they practise.

    Shaped exactly like the credential endpoints below rather than folded into
    the application PATCH, for the same reason those are separate: each entry
    is its own row with its own validation, and a wizard step that adds one at
    a time has nothing for the step save to batch.
    """

    permission_classes = [IsTeacher]
    serializer_class = AdvisorPracticeWriteSerializer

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
        if onboarding.practices.count() >= MAX_PRACTICES:
            return error_response(
                message=f"You can add up to {MAX_PRACTICES} places.", status_code=400
            )

        self.onboarding = onboarding
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        practice = serializer.save(onboarding=onboarding)
        return success_response(
            serializer.to_representation(practice),
            message="Added successfully",
            status_code=201,
        )


class MyAdvisorPracticeDetailView(generics.GenericAPIView):
    """Editing or removing one of those entries. Another applicant's row is a
    404, never a 403 — the same rule the custom-pathway endpoints follow."""

    permission_classes = [IsTeacher]
    serializer_class = AdvisorPracticeWriteSerializer

    def get_queryset(self):
        return AdvisorPractice.objects.filter(
            onboarding__user=self.request.user
        ).select_related("onboarding")

    def _get_editable(self, pk):
        """The row, plus the refusal to use instead of it."""
        practice = self.get_queryset().filter(pk=pk).first()
        if practice is None:
            return None, error_response(message="Entry not found.", status_code=404)
        if not practice.onboarding.is_editable:
            return None, error_response(message=NOT_EDITABLE_MESSAGE, status_code=400)
        return practice, None

    def patch(self, request, pk):
        practice, refusal = self._get_editable(pk)
        if refusal is not None:
            return refusal

        serializer = self.get_serializer(practice, data=request.data, partial=True)
        serializer.is_valid(raise_exception=True)
        updated = serializer.save()
        return success_response(
            serializer.to_representation(updated), message="Saved successfully"
        )

    def delete(self, request, pk):
        practice, refusal = self._get_editable(pk)
        if refusal is not None:
            return refusal

        delete_practice(practice)
        return success_response(None, message="Removed successfully")


class MyAdvisorCredentialListCreateView(generics.GenericAPIView):
    """Licences, resumes and other documents on the applicant's own application."""

    permission_classes = [IsTeacher]
    serializer_class = AdvisorCredentialCreateSerializer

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


class MyAdvisorCredentialDetailView(generics.GenericAPIView):
    """Editing or removing a document from the current applicant's own
    application. Another applicant's document is a 404, never a 403."""

    permission_classes = [IsTeacher]
    serializer_class = AdvisorCredentialCreateSerializer

    def get_queryset(self):
        return AdvisorCredential.objects.filter(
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


class AdminAdvisorOnboardingListView(generics.ListAPIView):
    """The review queue."""

    permission_classes = [IsAdmin]
    pagination_class = Pagination
    serializer_class = AdminAdvisorOnboardingListSerializer

    def get_queryset(self):
        queryset = AdvisorOnboarding.objects.select_related("user", "reviewed_by").annotate(
            # `distinct=True` on both: two counts over two different joins
            # multiply each other's rows, so without it an application with
            # three documents and two practices reports six of each.
            credentials_count=Count("credentials", distinct=True),
            practices_count=Count("practices", distinct=True),
        )

        params = self.request.query_params

        # A comma-separated list as well as a single value, because two of the
        # admin queue's tabs cover more than one status — "Awaiting review" is
        # SUBMITTED plus UNDER_REVIEW, and "Still drafting" is DRAFT plus
        # CHANGES_REQUESTED. Filtering those client-side would mean merging two
        # paginated responses, which cannot be paged correctly.
        status_filter = params.get("status")
        if status_filter:
            statuses = [s.strip().upper() for s in status_filter.split(",") if s.strip()]
            if statuses:
                queryset = queryset.filter(status__in=statuses)

        category = params.get("category")
        if category:
            queryset = queryset.filter(advisory_category__iexact=category.strip())

        search = params.get("search")
        if search:
            queryset = queryset.filter(
                Q(user__name__icontains=search)
                | Q(user__email__icontains=search)
                | Q(user__username__icontains=search)
                | Q(headline__icontains=search)
                | Q(advisory_category__icontains=search)
                | Q(current_organization__icontains=search)
            )

        # Waiting applications first, then the most recently submitted — the
        # queue's own axis, not the model's Meta ordering.
        return queryset.order_by("-submitted_at", "-updated_at")

    def list(self, request, *args, **kwargs):
        queryset = self.filter_queryset(self.get_queryset())
        page = self.paginate_queryset(queryset)
        serializer = self.get_serializer(page, many=True)
        paginated_data = self.paginator.get_paginated_response(serializer.data).data
        return success_response(paginated_data, message="Applications fetched successfully")


class AdminAdvisorOnboardingSummaryView(generics.GenericAPIView):
    """Counts per status for the queue header — one query rather than the
    table trying to total a paginated list it can only see one page of."""

    permission_classes = [IsAdmin]
    serializer_class = AdminAdvisorOnboardingListSerializer  # schema only

    def get(self, request):
        counts = {
            row["status"]: row["total"]
            for row in AdvisorOnboarding.objects.values("status").annotate(total=Count("id"))
        }
        data = {
            status.value: counts.get(status.value, 0)
            for status in AdvisorOnboarding.ApplicationStatus
        }
        data["AWAITING_REVIEW"] = sum(
            counts.get(status.value, 0) for status in AdvisorOnboarding.QUEUED_STATUSES
        )
        data["TOTAL"] = sum(counts.values())
        return success_response(data, message="Summary fetched successfully")


class AdminAdvisorOnboardingDetailView(generics.GenericAPIView):
    """One application in full, and the decision on it."""

    permission_classes = [IsAdmin]

    def get_serializer_class(self):
        if self.request.method == "PATCH":
            return AdvisorOnboardingReviewSerializer
        return AdvisorOnboardingSerializer

    def get_queryset(self):
        return AdvisorOnboarding.objects.select_related("user", "reviewed_by").prefetch_related(
            "credentials", "practices"
        )

    def get_object(self, pk):
        return self.get_queryset().filter(pk=pk).first()

    def get(self, request, pk):
        onboarding = self.get_object(pk)
        if onboarding is None:
            return error_response(message="Application not found.", status_code=404)
        return success_response(
            AdvisorOnboardingSerializer(onboarding, context=self.get_serializer_context()).data,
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
            AdvisorOnboardingSerializer(reviewed, context=self.get_serializer_context()).data,
            message="Application updated successfully",
        )

from django.db.models import Count, Q
from rest_framework import generics
from rest_framework.permissions import IsAuthenticated

from common.pagination import Pagination
from common.response import error_response, success_response
from users.permissions import IsAdmin, IsStudent

from .models import StudentDocument, StudentGuardian, StudentOnboarding
from .options import grade_options, interest_options
from .serializers import (
    AdminStudentOnboardingListSerializer,
    StudentDocumentCreateSerializer,
    StudentGuardianWriteSerializer,
    StudentOnboardingReviewSerializer,
    StudentOnboardingSerializer,
    StudentOnboardingUpdateSerializer,
)
from ai_courses.providers.base import (
    ProviderError,
    ProviderQuotaError,
    ProviderTransportError,
)

from .identity_verify import (
    apply_match_to_onboarding,
    apply_same_card_to_onboarding,
    pending_same_card_covers,
    verify_id_and_face,
    verify_id_same_card,
)
from .didit import (
    DiditError,
    apply_status,
    create_session,
    decision_status,
    didit_configured,
    fetch_decision,
    find_target_for_session,
    reuse_approved_parent,
    webhook_signature_valid,
)
from .services import (
    MAX_DOCUMENTS,
    MAX_GUARDIANS,
    access_state,
    delete_document,
    delete_guardian,
    ensure_primary_guardian,
    get_onboarding,
    missing_requirements,
    qualifying_id_documents,
    review_onboarding,
    set_primary_guardian,
    submit_onboarding,
)

NOT_EDITABLE_MESSAGE = (
    "Your application is with the review team and can't be edited right now."
)
# A student an admin created, invited or seeded holds no application and needs
# none, so every applicant-facing endpoint here answers them with this rather
# than quietly creating one — holding a row is what the gate reads.
NO_APPLICATION_MESSAGE = "There is no student application for this account."


def _no_application():
    return error_response(message=NO_APPLICATION_MESSAGE, status_code=404)


class StudentOnboardingAccessView(generics.GenericAPIView):
    """What the portal gates on: does this account need an approved student
    application, and does it have one?

    Deliberately `IsAuthenticated` rather than `IsStudent` — every portal asks
    this on load, and a teacher or admin getting a clean "nothing required" is
    a better answer than a 403 they then have to interpret. It is the same
    contract both siblings' status endpoints answer, so one hook shape serves
    all three.
    """

    permission_classes = [IsAuthenticated]
    serializer_class = StudentOnboardingSerializer  # for schema generation only

    def get(self, request):
        return success_response(
            access_state(request.user), message="Onboarding status fetched successfully"
        )


class StudentOnboardingOptionsView(generics.GenericAPIView):
    """The two lists the application's form is built from.

    Served rather than hard-coded in the browser because both are *derived
    from live data* (`options.py`): the pathways are the published catalog's
    own names, so one the client publishes becomes applicable without a
    frontend release, and the grades are `courses.grades`' axis, so a
    student's answer and a course's range are the same integers.

    One endpoint rather than two because they are read together, by one step
    each of the same wizard, on the same page load.

    Open to any signed-in user: the pathway names are already on the public
    catalog and the grade labels are on the public curriculum filter.
    """

    permission_classes = [IsAuthenticated]
    serializer_class = StudentOnboardingSerializer  # for schema generation only

    def get(self, request):
        return success_response(
            {"interests": interest_options(), "grades": grade_options()},
            message="Application options fetched successfully",
        )


class MyStudentOnboardingView(generics.GenericAPIView):
    """The applicant's own application, saved a step at a time.

    404s for an account that has none — see NO_APPLICATION_MESSAGE above."""

    permission_classes = [IsStudent]

    def get_serializer_class(self):
        if self.request.method == "PATCH":
            return StudentOnboardingUpdateSerializer
        return StudentOnboardingSerializer

    def get_object(self):
        return get_onboarding(self.request.user)

    def get(self, request):
        onboarding = self.get_object()
        if onboarding is None:
            return _no_application()
        return success_response(
            StudentOnboardingSerializer(onboarding, context=self.get_serializer_context()).data,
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
            StudentOnboardingSerializer(updated, context=self.get_serializer_context()).data,
            message="Application saved successfully",
        )


class StudentOnboardingSubmitView(generics.GenericAPIView):
    """Hands a complete application to the admins."""

    permission_classes = [IsStudent]
    serializer_class = StudentOnboardingSerializer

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
            StudentOnboardingSerializer(submitted, context=self.get_serializer_context()).data,
            message="Application submitted for review",
        )


class MyStudentIdentityVerifyView(generics.GenericAPIView):
    """Gemini identity gate in two phases.

    1) Sides only — multipart `id_document` + `id_document_back` (no face).
       Confirms front+back are the same physical card. On success the camera
       may open; continue / Add stay blocked until phase 2.
    2) Full check — same ID fields plus `face_image` or `face_video`. Confirms
       the live face matches the portrait on the ID front.

    Adults may omit re-uploading ID files and reuse the stored qualifying pair.
    """

    permission_classes = [IsStudent]

    def post(self, request):
        onboarding = get_onboarding(request.user)
        if onboarding is None:
            return _no_application()
        if not onboarding.is_editable:
            return error_response(message=NOT_EDITABLE_MESSAGE, status_code=400)

        id_front = request.FILES.get("id_document")
        id_back = request.FILES.get("id_document_back")
        face = request.FILES.get("face_image") or request.FILES.get("face_video")
        sides_only = str(request.data.get("check") or "").strip().lower() in {
            "same_card",
            "sides",
            "id_sides",
        }

        # Adult path may omit re-uploading ID files and reuse the stored pair.
        if (not id_front or not id_back) and not onboarding.is_minor:
            stored = qualifying_id_documents(onboarding).first()
            if stored is not None:
                id_front = id_front or stored.document
                id_back = id_back or stored.document_back

        # Phase 1 (explicit): unlock camera only after front+back are same card.
        if sides_only:
            if not id_front or not id_back:
                return error_response(
                    message=(
                        "Front of ID and back of ID are both required "
                        "before the camera can open."
                    ),
                    status_code=400,
                )
            if pending_same_card_covers(
                onboarding, id_front=id_front, id_back=id_back
            ):
                return success_response(
                    {
                        "same_card": True,
                        "face_match": False,
                        "passed": False,
                        "reason": "",
                        "front_sha256": onboarding.identity_match_front_sha256,
                        "back_sha256": onboarding.identity_match_back_sha256,
                        "face_sha256": "",
                    },
                    message="ID front and back already match.",
                )
            try:
                result = verify_id_same_card(id_front=id_front, id_back=id_back)
            except ValueError as exc:
                return error_response(message=str(exc), status_code=400)
            except ProviderQuotaError as exc:
                return error_response(
                    message=str(exc)
                    or "Identity check is busy. Try again shortly.",
                    status_code=429,
                )
            except (ProviderTransportError, ProviderError) as exc:
                return error_response(
                    message=str(exc) or "Identity check failed. Try again.",
                    status_code=502,
                )

            apply_same_card_to_onboarding(onboarding, result)
            if not result.same_card:
                return error_response(
                    message=result.reason
                    or "Front and back do not look like the same ID.",
                    status_code=400,
                    data=result.as_dict(),
                )
            return success_response(
                result.as_dict(),
                message="ID front and back match. You can open the camera.",
            )

        # Phase 2: face must match the portrait on the ID front.
        if not face and not onboarding.is_minor and onboarding.verification_video:
            face = onboarding.verification_video

        if not id_front or not id_back or not face:
            return error_response(
                message=(
                    "Front of ID, back of ID, and a face scan are all required "
                    "before the identity check can run."
                ),
                status_code=400,
            )

        try:
            result = verify_id_and_face(
                id_front=id_front, id_back=id_back, face=face
            )
        except ValueError as exc:
            return error_response(message=str(exc), status_code=400)
        except ProviderQuotaError as exc:
            return error_response(
                message=str(exc) or "Identity check is busy. Try again shortly.",
                status_code=429,
            )
        except (ProviderTransportError, ProviderError) as exc:
            return error_response(
                message=str(exc) or "Identity check failed. Try again.",
                status_code=502,
            )

        apply_match_to_onboarding(onboarding, result)
        if not result.passed:
            return error_response(
                message=result.reason or "Identity check failed.",
                status_code=400,
                data=result.as_dict(),
            )
        return success_response(
            result.as_dict(),
            message="Identity check passed.",
        )


class MyStudentGuardianListCreateView(generics.GenericAPIView):
    """The parents and guardians on the current applicant's application.

    Its own endpoints rather than folded into the application PATCH, for the
    same reason the documents are separate: each entry is its own row with its
    own validation, and a wizard step that adds one at a time has nothing for
    the step save to batch.
    """

    permission_classes = [IsStudent]
    serializer_class = StudentGuardianWriteSerializer

    def get_serializer_context(self):
        context = super().get_serializer_context()
        # The duplicate check and the "not your own address" rule both need to
        # know whose application this is, and a create has no instance to read
        # it from.
        context["onboarding"] = getattr(self, "onboarding", None)
        return context

    def post(self, request):
        onboarding = get_onboarding(request.user)
        if onboarding is None:
            return _no_application()
        if not onboarding.is_editable:
            return error_response(message=NOT_EDITABLE_MESSAGE, status_code=400)
        if onboarding.guardians.count() >= MAX_GUARDIANS:
            return error_response(
                message=f"You can add up to {MAX_GUARDIANS} people.", status_code=400
            )

        self.onboarding = onboarding
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        guardian = serializer.save(onboarding=onboarding)

        # The first adult added is who we write to, and anybody who asked to
        # be takes it over — an application with guardians and no primary is
        # one where "contact the parent" resolves to nobody.
        if guardian.is_primary or onboarding.guardians.count() == 1:
            set_primary_guardian(guardian)
            guardian.refresh_from_db()

        return success_response(
            serializer.to_representation(guardian),
            message="Added successfully",
            status_code=201,
        )


class MyStudentGuardianDetailView(generics.GenericAPIView):
    """Editing or removing one of those entries. Another applicant's row is a
    404, never a 403 — the same rule the custom-pathway endpoints follow."""

    permission_classes = [IsStudent]
    serializer_class = StudentGuardianWriteSerializer

    def get_queryset(self):
        return StudentGuardian.objects.filter(
            onboarding__user=self.request.user
        ).select_related("onboarding", "onboarding__user")

    def get_serializer_context(self):
        context = super().get_serializer_context()
        context["onboarding"] = getattr(self, "onboarding", None)
        return context

    def _get_editable(self, pk):
        """The row, plus the refusal to use instead of it."""
        guardian = self.get_queryset().filter(pk=pk).first()
        if guardian is None:
            return None, error_response(message="Entry not found.", status_code=404)
        if not guardian.onboarding.is_editable:
            return None, error_response(message=NOT_EDITABLE_MESSAGE, status_code=400)
        return guardian, None

    def patch(self, request, pk):
        guardian, refusal = self._get_editable(pk)
        if refusal is not None:
            return refusal

        self.onboarding = guardian.onboarding
        serializer = self.get_serializer(guardian, data=request.data, partial=True)
        serializer.is_valid(raise_exception=True)
        updated = serializer.save()
        if updated.is_primary:
            set_primary_guardian(updated)
        else:
            # Clearing the flag on the only row carrying it would otherwise
            # leave an application with guardians and nobody to write to.
            ensure_primary_guardian(updated.onboarding)
        updated.refresh_from_db()
        return success_response(
            serializer.to_representation(updated), message="Saved successfully"
        )

    def delete(self, request, pk):
        guardian, refusal = self._get_editable(pk)
        if refusal is not None:
            return refusal

        delete_guardian(guardian)
        return success_response(None, message="Removed successfully")


class MyStudentDocumentListCreateView(generics.GenericAPIView):
    """Proof of enrollment, transcripts and anything else the applicant attaches."""

    permission_classes = [IsStudent]
    serializer_class = StudentDocumentCreateSerializer

    def post(self, request):
        onboarding = get_onboarding(request.user)
        if onboarding is None:
            return _no_application()
        if not onboarding.is_editable:
            return error_response(message=NOT_EDITABLE_MESSAGE, status_code=400)
        if onboarding.documents.count() >= MAX_DOCUMENTS:
            return error_response(
                message=f"You can attach up to {MAX_DOCUMENTS} documents.",
                status_code=400,
            )

        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        document = serializer.save(onboarding=onboarding)
        return success_response(
            serializer.to_representation(document),
            message="Document uploaded successfully",
            status_code=201,
        )


class MyStudentDocumentDetailView(generics.GenericAPIView):
    """Editing or removing a document from the current applicant's own
    application. Another applicant's document is a 404, never a 403."""

    permission_classes = [IsStudent]
    serializer_class = StudentDocumentCreateSerializer

    def get_queryset(self):
        return StudentDocument.objects.filter(
            onboarding__user=self.request.user
        ).select_related("onboarding")

    def _get_editable(self, pk):
        document = self.get_queryset().filter(pk=pk).first()
        if document is None:
            return None, error_response(message="Document not found.", status_code=404)
        if not document.onboarding.is_editable:
            return None, error_response(message=NOT_EDITABLE_MESSAGE, status_code=400)
        return document, None

    def patch(self, request, pk):
        # Same shape as the teacher/advisor credential edit: fix a mistake
        # without deleting the row and creating it again from scratch.
        document, refusal = self._get_editable(pk)
        if refusal is not None:
            return refusal

        serializer = self.get_serializer(document, data=request.data, partial=True)
        serializer.is_valid(raise_exception=True)
        updated = serializer.save()
        return success_response(
            serializer.to_representation(updated), message="Document updated successfully"
        )

    def delete(self, request, pk):
        document, refusal = self._get_editable(pk)
        if refusal is not None:
            return refusal

        delete_document(document)
        return success_response(None, message="Document removed successfully")


class AdminStudentOnboardingListView(generics.ListAPIView):
    """The review queue."""

    permission_classes = [IsAdmin]
    pagination_class = Pagination
    serializer_class = AdminStudentOnboardingListSerializer

    def get_queryset(self):
        queryset = StudentOnboarding.objects.select_related("user", "reviewed_by").annotate(
            # `distinct=True` on every one: counts over two different joins
            # multiply each other's rows, so without it an application with
            # three documents and two guardians reports six of each.
            documents_count=Count("documents", distinct=True),
            guardians_count=Count("guardians", distinct=True),
            # How many of those adults are actually evidence — confirmation,
            # ID front, ID back, and face video. A minor's application needs
            # one, which is what the queue's guardian chip reads; the same
            # exclusions `services.verified_guardians` makes, because a
            # FileField left alone stores NULL and an emptied one stores the
            # empty string.
            verified_guardians_count=Count(
                "guardians",
                filter=(
                    Q(guardians__identity_confirmed=True)
                    & Q(guardians__didit_status="Approved")
                    if didit_configured()
                    else (
                        Q(guardians__identity_confirmed=True)
                        & ~Q(guardians__id_document="")
                        & Q(guardians__id_document__isnull=False)
                        & ~Q(guardians__id_document_back="")
                        & Q(guardians__id_document_back__isnull=False)
                        & ~Q(guardians__face_video="")
                        & Q(guardians__face_video__isnull=False)
                        & Q(guardians__identity_match_passed=True)
                    )
                ),
                distinct=True,
            ),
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

        grade = params.get("grade")
        if grade:
            try:
                queryset = queryset.filter(grade_level=int(grade))
            except (TypeError, ValueError):
                # A grade that isn't a number is a malformed query string, not
                # a reason to 500 a queue somebody is working through.
                pass

        search = params.get("search")
        if search:
            queryset = queryset.filter(
                Q(user__name__icontains=search)
                | Q(user__email__icontains=search)
                | Q(user__username__icontains=search)
                | Q(school_name__icontains=search)
                | Q(interest_pathway__icontains=search)
                | Q(current_focus__icontains=search)
                # A parent writing in gives their own name, not the
                # applicant's, so the queue has to be searchable by it.
                | Q(guardians__full_name__icontains=search)
                | Q(guardians__email__icontains=search)
            ).distinct()

        # Waiting applications first, then the most recently submitted — the
        # queue's own axis, not the model's Meta ordering.
        return queryset.order_by("-submitted_at", "-updated_at")

    def list(self, request, *args, **kwargs):
        queryset = self.filter_queryset(self.get_queryset())
        page = self.paginate_queryset(queryset)
        serializer = self.get_serializer(page, many=True)
        paginated_data = self.paginator.get_paginated_response(serializer.data).data
        return success_response(paginated_data, message="Applications fetched successfully")


class AdminStudentOnboardingSummaryView(generics.GenericAPIView):
    """Counts per status for the queue header — one query rather than the
    table trying to total a paginated list it can only see one page of."""

    permission_classes = [IsAdmin]
    serializer_class = AdminStudentOnboardingListSerializer  # schema only

    def get(self, request):
        counts = {
            row["status"]: row["total"]
            for row in StudentOnboarding.objects.values("status").annotate(total=Count("id"))
        }
        data = {
            status.value: counts.get(status.value, 0)
            for status in StudentOnboarding.ApplicationStatus
        }
        data["AWAITING_REVIEW"] = sum(
            counts.get(status.value, 0) for status in StudentOnboarding.QUEUED_STATUSES
        )
        data["TOTAL"] = sum(counts.values())
        return success_response(data, message="Summary fetched successfully")


class AdminStudentOnboardingDetailView(generics.GenericAPIView):
    """One application in full, and the decision on it."""

    permission_classes = [IsAdmin]

    def get_serializer_class(self):
        if self.request.method == "PATCH":
            return StudentOnboardingReviewSerializer
        return StudentOnboardingSerializer

    def get_queryset(self):
        return StudentOnboarding.objects.select_related("user", "reviewed_by").prefetch_related(
            "documents", "guardians"
        )

    def get_object(self, pk):
        return self.get_queryset().filter(pk=pk).first()

    def get(self, request, pk):
        onboarding = self.get_object(pk)
        if onboarding is None:
            return error_response(message="Application not found.", status_code=404)
        return success_response(
            StudentOnboardingSerializer(onboarding, context=self.get_serializer_context()).data,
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
            StudentOnboardingSerializer(reviewed, context=self.get_serializer_context()).data,
            message="Application updated successfully",
        )


def _didit_callback():
    from django.conf import settings

    return f"{settings.FRONTEND_URL.rstrip('/')}/onboarding?didit=return"


def _refresh_didit_target(target):
    if not target.didit_session_id:
        return target
    payload = fetch_decision(target.didit_session_id)
    status = decision_status(payload)
    if status:
        apply_status(target, status)
    return target


class MyStudentDiditSessionView(generics.GenericAPIView):
    """Start or resume a Didit check for an adult applicant or a guardian."""

    permission_classes = [IsStudent]

    def post(self, request):
        if not didit_configured():
            return error_response(
                message="ID verification is not configured yet.",
                status_code=503,
            )
        onboarding = get_onboarding(request.user)
        if onboarding is None:
            return _no_application()
        if not onboarding.is_editable:
            return error_response(message=NOT_EDITABLE_MESSAGE, status_code=400)

        guardian_id = request.data.get("guardian_id")
        if onboarding.is_minor:
            if not guardian_id:
                return error_response(
                    message="Choose the parent or guardian who will verify their ID.",
                    status_code=400,
                )
            guardian = onboarding.guardians.filter(pk=guardian_id).first()
            if guardian is None:
                return error_response(message="Guardian not found.", status_code=404)
            if not guardian.identity_confirmed:
                return error_response(
                    message="The parent or guardian needs to tick the confirmation first.",
                    status_code=400,
                )
            guardian = reuse_approved_parent(guardian)
            if guardian.didit_status == "Approved":
                return success_response(
                    {
                        "status": guardian.didit_status,
                        "url": "",
                        "already_verified": True,
                    },
                    message="This parent is already verified.",
                )
            target = guardian
            vendor_data = f"guardian-{guardian.pk}"
            email = guardian.email
            metadata = {"guardian_id": guardian.pk, "onboarding_id": onboarding.pk}
        else:
            if onboarding.is_minor:
                return error_response(message="A child is not asked for an ID.", status_code=400)
            target = onboarding
            vendor_data = f"student-{onboarding.pk}"
            email = request.user.email
            metadata = {"onboarding_id": onboarding.pk}

        try:
            session = create_session(
                vendor_data=vendor_data,
                callback=_didit_callback(),
                email=email,
                metadata=metadata,
            )
        except DiditError as exc:
            return error_response(message=str(exc), status_code=502)

        target.didit_session_id = session["session_id"]
        target.didit_status = session.get("status") or "Not Started"
        target.save(update_fields=["didit_session_id", "didit_status", "updated_at"])
        return success_response(
            {
                "session_id": session["session_id"],
                "url": session["url"],
                "status": target.didit_status,
                "already_verified": False,
            },
            message="Open the verification link and finish the ID check.",
        )


class MyStudentDiditStatusView(generics.GenericAPIView):
    """Refresh the Didit decision after the person returns from the hosted check."""

    permission_classes = [IsStudent]

    def post(self, request):
        if not didit_configured():
            return error_response(
                message="ID verification is not configured yet.",
                status_code=503,
            )
        onboarding = get_onboarding(request.user)
        if onboarding is None:
            return _no_application()

        guardian_id = request.data.get("guardian_id")
        try:
            if guardian_id:
                target = onboarding.guardians.filter(pk=guardian_id).first()
                if target is None:
                    return error_response(message="Guardian not found.", status_code=404)
                target = _refresh_didit_target(target)
            elif onboarding.is_minor:
                target = None
                for guardian in onboarding.guardians.all():
                    if guardian.didit_session_id:
                        target = _refresh_didit_target(guardian)
                if target is None:
                    target = onboarding
            else:
                target = _refresh_didit_target(onboarding)
        except DiditError as exc:
            return error_response(message=str(exc), status_code=502)
        return success_response(
            {
                "status": target.didit_status,
                "verified": target.didit_status == "Approved",
            },
            message="Verification status updated.",
        )


class DiditWebhookView(generics.GenericAPIView):
    """Receive Didit status updates. Signature is checked before any write."""

    authentication_classes = []
    permission_classes = []

    def post(self, request):
        payload = request.data if isinstance(request.data, dict) else {}
        signature = request.headers.get("X-Signature-V2", "")
        previous = request.headers.get("X-Signature-V2-Previous", "")
        timestamp = request.headers.get("X-Timestamp", "")
        if not webhook_signature_valid(payload, signature, timestamp, previous):
            return error_response(message="Invalid webhook signature.", status_code=401)
        session_id = str(payload.get("session_id") or "")
        target = find_target_for_session(session_id)
        if target is None:
            return success_response({"ignored": True}, message="No matching verification.")
        status = decision_status(payload)
        if status:
            apply_status(target, status)
            if getattr(target, "email", None) and status == "Approved":
                from .models import StudentGuardian

                for other in StudentGuardian.objects.filter(email__iexact=target.email).exclude(
                    pk=target.pk
                ):
                    reuse_approved_parent(other)
        return success_response({"status": status}, message="Verification updated.")

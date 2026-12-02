from django.db.models import Q
from django.http import FileResponse
from rest_framework import generics
from rest_framework.parsers import FormParser, MultiPartParser
from rest_framework.permissions import IsAuthenticated
from rest_framework.views import APIView

from common.pagination import Pagination
from common.response import error_response, success_response
from users.permissions import IsAdmin

from .kit_services import (
    BrandKitError,
    can_read_kit,
    ensure_kit_not_stale,
    kit_pdf_filename,
    latest_match_run,
    revalidate_kit,
    set_intro_status,
    share_with_team,
    start_kit_generation,
    start_sponsor_matching,
)
from .models import BrandKit, MediaKitReview
from .questionnaire import questionnaire_payload
from .serializers import (
    AdminBrandKitDetailSerializer,
    AdminBrandKitListSerializer,
    AdminBrandKitStatusSerializer,
    BrandKitCreateSerializer,
    BrandKitListSerializer,
    BrandKitSerializer,
    MediaKitReviewListSerializer,
    MediaKitReviewSerializer,
    MediaKitUploadSerializer,
    ShareBrandKitSerializer,
    SponsorMatchRunSerializer,
)
from .services import MediaKitReviewError, ensure_review_not_stale, start_review
from .throttling import BrandKitBuildThrottle, MediaKitReviewThrottle, SponsorMatchThrottle


class MediaKitReviewListCreateView(generics.ListCreateAPIView):
    """POST uploads a media kit and starts a background review; GET lists
    this student's past reviews. Owner-scoped throughout — a review is only
    ever visible to the student who uploaded it."""

    permission_classes = [IsAuthenticated]
    pagination_class = Pagination
    parser_classes = [MultiPartParser, FormParser]

    # ScopedRateThrottle reads the scope off the *view* (`throttle_scope`),
    # not off the throttle class — same wiring as AdvisorChatView.
    throttle_scope = "media-kit-review"

    def get_throttles(self):
        return [MediaKitReviewThrottle()] if self.request.method == "POST" else []

    def get_queryset(self):
        return MediaKitReview.objects.filter(student=self.request.user)

    def get_serializer_class(self):
        return MediaKitUploadSerializer if self.request.method == "POST" else MediaKitReviewListSerializer

    def list(self, request, *args, **kwargs):
        page = self.paginate_queryset(self.get_queryset())
        serializer = MediaKitReviewListSerializer(page, many=True)
        paginated = self.paginator.get_paginated_response(serializer.data).data
        return success_response(paginated, message="Media kit reviews fetched successfully")

    def create(self, request, *args, **kwargs):
        serializer = MediaKitUploadSerializer(data=request.data, context={"request": request})
        serializer.is_valid(raise_exception=True)

        uploaded = serializer.validated_data["file"]
        try:
            review = start_review(
                student=request.user,
                file=uploaded,
                original_name=uploaded.name,
                mime_type=serializer.context["mime_type"],
                athlete_context=serializer.validated_data.get("athlete_context", ""),
            )
        except MediaKitReviewError as exc:
            return error_response(message=str(exc), status_code=409)

        return success_response(
            MediaKitReviewSerializer(review, context={"request": request}).data,
            message="Media kit uploaded — your review is being generated",
            status_code=201,
        )


class MediaKitReviewDetailView(APIView):
    """Polled by the frontend every couple of seconds while the review runs,
    the same way AiCourseModal polls an AICourseGeneration."""

    permission_classes = [IsAuthenticated]

    def get(self, request, pk, *args, **kwargs):
        review = MediaKitReview.objects.filter(pk=pk, student=request.user).first()
        if review is None:
            return error_response(message="Media kit review does not exist.", status_code=404)

        # The poll is the backstop: there is no scheduler here, so a review
        # whose worker died with the process is settled by whoever next asks
        # about it rather than spinning for ever.
        ensure_review_not_stale(review)

        return success_response(
            MediaKitReviewSerializer(review, context={"request": request}).data,
            message="Media kit review fetched successfully",
        )

    def delete(self, request, pk, *args, **kwargs):
        review = MediaKitReview.objects.filter(pk=pk, student=request.user).first()
        if review is None:
            return error_response(message="Media kit review does not exist.", status_code=404)

        review.file.delete(save=False)
        review.delete()
        return success_response({}, message="Media kit review deleted successfully")


class LatestMediaKitReviewView(APIView):
    """The student's most recent review, so the tab can restore the last
    result (or resume polling an in-flight one) on mount without the
    frontend having to list-then-fetch."""

    permission_classes = [IsAuthenticated]

    def get(self, request, *args, **kwargs):
        review = MediaKitReview.objects.filter(student=request.user).first()
        if review is None:
            return success_response(None, message="No media kit reviews yet")

        ensure_review_not_stale(review)

        return success_response(
            MediaKitReviewSerializer(review, context={"request": request}).data,
            message="Latest media kit review fetched successfully",
        )


# ---------------------------------------------------------------------------
# The Brand Kit builder
# ---------------------------------------------------------------------------

class BrandKitQuestionsView(APIView):
    """The questionnaire itself.

    Served rather than duplicated in the frontend so the form, the validation
    and the prompt cannot drift apart — the wizard renders whatever comes back
    and knows nothing about any individual question.
    """

    permission_classes = [IsAuthenticated]

    def get(self, request, *args, **kwargs):
        return success_response(
            questionnaire_payload(), message="Brand kit questions fetched successfully"
        )


class _OwnedBrandKitView(APIView):
    """Owner-scoped lookup shared by every action on one kit.

    Another student's kit is a 404, never a 403 — the same convention custom
    pathways and media kit reviews follow, so an id probe cannot confirm a row
    exists.
    """

    permission_classes = [IsAuthenticated]

    def get_kit(self, request, pk):
        # `review` is read by the serializer's gate and its payload on every
        # poll, so it travels with the row rather than costing a second query.
        return (
            BrandKit.objects.select_related("review").filter(pk=pk, student=request.user).first()
        )


class BrandKitListCreateView(generics.ListCreateAPIView):
    """POST answers the questionnaire and starts a build; GET lists past kits."""

    permission_classes = [IsAuthenticated]
    pagination_class = Pagination

    throttle_scope = "brand-kit-build"

    def get_throttles(self):
        return [BrandKitBuildThrottle()] if self.request.method == "POST" else []

    def get_queryset(self):
        return BrandKit.objects.filter(student=self.request.user).select_related("review")

    def get_serializer_class(self):
        return BrandKitCreateSerializer if self.request.method == "POST" else BrandKitListSerializer

    def list(self, request, *args, **kwargs):
        page = self.paginate_queryset(self.get_queryset())
        serializer = BrandKitListSerializer(page, many=True)
        paginated = self.paginator.get_paginated_response(serializer.data).data
        return success_response(paginated, message="Brand kits fetched successfully")

    def create(self, request, *args, **kwargs):
        serializer = BrandKitCreateSerializer(data=request.data, context={"request": request})
        serializer.is_valid(raise_exception=True)

        try:
            kit = start_kit_generation(
                student=request.user, answers=serializer.validated_data["answers"]
            )
        except BrandKitError as exc:
            return error_response(message=str(exc), status_code=409)

        return success_response(
            BrandKitSerializer(kit, context={"request": request}).data,
            message="Building your brand kit",
            status_code=201,
        )


class BrandKitDetailView(_OwnedBrandKitView):
    """Polled while anything on the screen is still moving — see
    `BrandKitSerializer.get_is_working`."""

    def get(self, request, pk, *args, **kwargs):
        kit = self.get_kit(request, pk)
        if kit is None:
            return error_response(message="Brand kit does not exist.", status_code=404)

        # Settles the kit, its review and its shortlist together — any of the
        # three can be the one a restart took, and clearing one spinner while
        # leaving the next is no better than leaving all three.
        ensure_kit_not_stale(kit)

        return success_response(
            BrandKitSerializer(kit, context={"request": request}).data,
            message="Brand kit fetched successfully",
        )

    def delete(self, request, pk, *args, **kwargs):
        kit = self.get_kit(request, pk)
        if kit is None:
            return error_response(message="Brand kit does not exist.", status_code=404)

        # The review is deleted with it: it is a critique of this kit's own
        # PDF and means nothing once the PDF is gone. The upload a student
        # made themselves is a separate row and is untouched.
        review = kit.review
        if kit.pdf:
            kit.pdf.delete(save=False)
        kit.delete()
        if review is not None:
            review.file.delete(save=False)
            review.delete()
        return success_response({}, message="Brand kit deleted successfully")


class LatestBrandKitView(APIView):
    """The student's most recent kit, so the screen can restore it on mount
    without a list-then-fetch — the same job `LatestMediaKitReviewView` does."""

    permission_classes = [IsAuthenticated]

    def get(self, request, *args, **kwargs):
        kit = BrandKit.objects.filter(student=request.user).select_related("review").first()
        if kit is None:
            return success_response(None, message="No brand kits yet")

        ensure_kit_not_stale(kit)

        return success_response(
            BrandKitSerializer(kit, context={"request": request}).data,
            message="Latest brand kit fetched successfully",
        )


class BrandKitValidateView(_OwnedBrandKitView):
    """Runs the brand review on this kit by hand.

    Only needed when the automatic one could not start — a review of their own
    upload was already running, or the server had no PDF renderer — which is
    exactly what `validation_note` on the kit says.
    """

    def post(self, request, pk, *args, **kwargs):
        kit = self.get_kit(request, pk)
        if kit is None:
            return error_response(message="Brand kit does not exist.", status_code=404)

        try:
            revalidate_kit(kit)
        except BrandKitError as exc:
            return error_response(message=str(exc), status_code=409)

        kit.refresh_from_db()
        return success_response(
            BrandKitSerializer(kit, context={"request": request}).data,
            message="Reviewing your brand kit",
        )


class BrandKitMatchesView(_OwnedBrandKitView):
    """GET the latest sponsor shortlist for this kit; POST builds a new one."""

    throttle_scope = "sponsor-match"

    def get_throttles(self):
        return [SponsorMatchThrottle()] if self.request.method == "POST" else []

    def get(self, request, pk, *args, **kwargs):
        kit = self.get_kit(request, pk)
        if kit is None:
            return error_response(message="Brand kit does not exist.", status_code=404)

        run = latest_match_run(kit)
        return success_response(
            SponsorMatchRunSerializer(run).data if run else None,
            message="Sponsor matches fetched successfully",
        )

    def post(self, request, pk, *args, **kwargs):
        kit = self.get_kit(request, pk)
        if kit is None:
            return error_response(message="Brand kit does not exist.", status_code=404)

        try:
            run = start_sponsor_matching(kit)
        except BrandKitError as exc:
            return error_response(message=str(exc), status_code=409)

        return success_response(
            SponsorMatchRunSerializer(run).data,
            message="Finding the businesses that fit your kit",
            status_code=201,
        )


class BrandKitDocumentView(APIView):
    """The kit as a PDF.

    The file lives in MEDIA_ROOT, so this view is what makes it as private as
    the answers behind it: an owner check on every download, and a random tail
    in the stored name (`kit_services._stored_pdf_name`) so the MEDIA path is
    not a second way in that checks nothing. Streamed rather than redirected
    to, for the same reason `ClassSessionNotesDocumentView` streams — a
    redirect hands out a URL that outlives the check.

    Not an `_OwnedBrandKitView`, because an admin may also open a kit a
    student has asked us to pass on; `can_read_kit` is the one place that rule
    lives, shared with the introductions queue.
    """

    permission_classes = [IsAuthenticated]

    def get(self, request, pk, *args, **kwargs):
        kit = BrandKit.objects.filter(pk=pk).first()
        if kit is None or not can_read_kit(request.user, kit):
            return error_response(message="Brand kit does not exist.", status_code=404)

        if not kit.pdf:
            return error_response(
                message="There's no PDF for this kit yet.", status_code=404
            )

        try:
            handle = kit.pdf.open("rb")
        except (FileNotFoundError, OSError):
            # The row says there is a PDF and the disk disagrees — a restored
            # database against a fresh media volume, most often. The kit is
            # still on screen, so this is a missing download rather than a
            # missing kit.
            return error_response(
                message="This kit's PDF is no longer on the server.", status_code=404
            )

        return FileResponse(handle, as_attachment=True, filename=kit_pdf_filename(kit))


class BrandKitShareView(_OwnedBrandKitView):
    """Asks the team to introduce this athlete to businesses."""

    def post(self, request, pk, *args, **kwargs):
        kit = self.get_kit(request, pk)
        if kit is None:
            return error_response(message="Brand kit does not exist.", status_code=404)

        serializer = ShareBrandKitSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        try:
            share_with_team(kit, serializer.validated_data.get("message", ""))
        except BrandKitError as exc:
            return error_response(message=str(exc), status_code=409)

        kit.refresh_from_db()
        return success_response(
            BrandKitSerializer(kit, context={"request": request}).data,
            message="Your kit is with the team — we'll be in touch about introductions",
        )


# ---------------------------------------------------------------------------
# Admin — the introductions queue
# ---------------------------------------------------------------------------

class AdminBrandKitListView(generics.ListAPIView):
    """Every kit a student has asked us to pass on to businesses.

    Deliberately scoped to shared kits: a kit nobody asked us to act on is the
    student's own work and not an admin's to read.
    """

    permission_classes = [IsAdmin]
    pagination_class = Pagination
    serializer_class = AdminBrandKitListSerializer

    def get_queryset(self):
        queryset = (
            BrandKit.objects.exclude(intro_status=BrandKit.IntroStatus.NOT_SHARED)
            .select_related("student", "review")
            .order_by("-shared_at", "-created_at")
        )

        intro_status = self.request.query_params.get("intro_status")
        if intro_status:
            queryset = queryset.filter(intro_status=intro_status)

        search = (self.request.query_params.get("search") or "").strip()
        if search:
            queryset = queryset.filter(
                Q(student__name__icontains=search)
                | Q(student__email__icontains=search)
                | Q(athlete_name__icontains=search)
            )

        return queryset

    def list(self, request, *args, **kwargs):
        page = self.paginate_queryset(self.get_queryset())
        serializer = self.get_serializer(page, many=True)
        paginated = self.paginator.get_paginated_response(serializer.data).data
        return success_response(paginated, message="Shared brand kits fetched successfully")


class AdminBrandKitDetailView(APIView):
    permission_classes = [IsAdmin]

    def _get_kit(self, pk):
        return (
            BrandKit.objects.exclude(intro_status=BrandKit.IntroStatus.NOT_SHARED)
            .select_related("student", "review")
            .filter(pk=pk)
            .first()
        )

    def get(self, request, pk, *args, **kwargs):
        kit = self._get_kit(pk)
        if kit is None:
            return error_response(message="Brand kit does not exist.", status_code=404)

        return success_response(
            AdminBrandKitDetailSerializer(kit, context={"request": request}).data,
            message="Brand kit fetched successfully",
        )

    def patch(self, request, pk, *args, **kwargs):
        kit = self._get_kit(pk)
        if kit is None:
            return error_response(message="Brand kit does not exist.", status_code=404)

        serializer = AdminBrandKitStatusSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        try:
            set_intro_status(
                kit,
                status=serializer.validated_data["intro_status"],
                team_notes=serializer.validated_data.get("team_notes"),
            )
        except BrandKitError as exc:
            return error_response(message=str(exc), status_code=409)

        return success_response(
            AdminBrandKitDetailSerializer(kit, context={"request": request}).data,
            message="Brand kit updated successfully",
        )

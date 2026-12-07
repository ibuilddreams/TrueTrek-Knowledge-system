from django.db.models import Count, Exists, OuterRef, Q
from rest_framework import generics
from rest_framework.permissions import AllowAny, IsAuthenticated

from common.models import Status
from common.pagination import Pagination
from common.response import error_response, success_response
from student_onboarding.permissions import IsApprovedStudent
from users.permissions import IsAdmin, IsStudent

from .models import Audience, Pathway, PathwayBundleRule, PathwayCourse, PathwayEnrollment
from .serializers import (
    AudienceSerializer,
    CustomPathwaySerializer,
    CustomPathwayWriteSerializer,
    PathwayBundleRuleSerializer,
    PathwayBundleRuleWriteSerializer,
    PathwayCheckoutRequestSerializer,
    PathwayCourseAttachSerializer,
    PathwayCourseOrderEntrySerializer,
    PathwayCourseSerializer,
    PathwayDetailSerializer,
    PathwayEnrollmentSerializer,
    PathwayListSerializer,
    PathwayWriteSerializer,
    PublicPathwayDetailSerializer,
)
from .services import (
    CustomPathwayError,
    PathwayReorderError,
    catalog_pathways,
    checkout_pathways,
    create_custom_pathway,
    delete_custom_pathway,
    reorder_pathway_courses,
    update_custom_pathway,
    visible_pathway_filter,
)


class PublicPathwayListView(generics.ListAPIView):
    """Anonymous-safe pathway browsing — published pathways only, no auth required."""

    queryset = catalog_pathways().filter(status=Status.PUBLISHED)
    serializer_class = PathwayListSerializer
    permission_classes = [AllowAny]
    pagination_class = Pagination

    def get_queryset(self):
        queryset = super().get_queryset().prefetch_related("audiences")

        # `?audience=<slug>` powers the per-audience pages (/audiences/<slug>).
        # An unrecognised slug narrows to nothing rather than 404-ing, matching
        # how PublicCourseListView treats its own unknown filter values.
        audience = self.request.query_params.get("audience")
        if audience:
            queryset = queryset.filter(audiences__slug=audience)

        search = self.request.query_params.get("search", "").strip()
        if search:
            queryset = queryset.filter(Q(name__icontains=search) | Q(summary__icontains=search))

        # The public card advertises how many courses a visitor can actually
        # reach, so draft/archived courses are left out of the count.
        return queryset.annotate(
            published_course_count=Count(
                "pathway_courses",
                filter=Q(pathway_courses__course__status=Status.PUBLISHED),
                distinct=True,
            )
        ).order_by("-created_at", "-pk")

    def list(self, request, *args, **kwargs):
        pathways = self.filter_queryset(self.get_queryset())
        page = self.paginate_queryset(pathways)
        serializer = self.get_serializer(page, many=True, context={"request": request})
        paginated_data = self.paginator.get_paginated_response(serializer.data).data
        return success_response(paginated_data, message="Pathways fetched successfully")


class AudienceListView(generics.ListAPIView):
    """The fixed set of audience cards, used by the admin pathway form.

    Audiences are seeded by migration and deliberately have no create/delete
    API: each one is paired with hand-authored marketing copy and artwork in
    the frontend (`data/audiences.js`), so a row added here on its own would
    have no page to link to. Admins change which pathways belong to an
    audience, not the audience list itself.
    """

    queryset = Audience.objects.all()
    serializer_class = AudienceSerializer
    permission_classes = [AllowAny]
    pagination_class = None

    def list(self, request, *args, **kwargs):
        serializer = self.get_serializer(self.filter_queryset(self.get_queryset()), many=True)
        return success_response(serializer.data, message="Audiences fetched successfully")


class PublicPathwayDetailView(generics.GenericAPIView):
    permission_classes = [AllowAny]

    def get(self, request, pk):
        try:
            pathway = Pathway.objects.filter(visible_pathway_filter(request.user)).get(
                pk=pk, status=Status.PUBLISHED
            )
        except Pathway.DoesNotExist:
            return error_response(message="Pathway with the given id does not exist.", status_code=404)

        serializer = PublicPathwayDetailSerializer(pathway, context={"request": request})
        return success_response(serializer.data, message="Pathway fetched successfully")


class PublicPathwayDetailBySlugView(generics.GenericAPIView):
    """Same payload as PublicPathwayDetailView, addressed by slug.

    The slug form is what the public pathway page (/pathways/<slug>) uses so
    the URL is readable; the pk form stays for the callers that already hold an
    id (the home page teaser, the onboarding recommendation step).
    """

    permission_classes = [AllowAny]

    def get(self, request, slug):
        try:
            pathway = Pathway.objects.filter(visible_pathway_filter(request.user)).get(
                slug=slug, status=Status.PUBLISHED
            )
        except Pathway.DoesNotExist:
            return error_response(
                message="Pathway with the given slug does not exist.", status_code=404
            )

        serializer = PublicPathwayDetailSerializer(pathway, context={"request": request})
        return success_response(serializer.data, message="Pathway fetched successfully")


class PathwayListCreateView(generics.ListCreateAPIView):
    queryset = catalog_pathways().prefetch_related("audiences")
    pagination_class = Pagination

    def get_permissions(self):
        if self.request.method == "POST":
            return [IsAdmin()]
        return [IsAuthenticated()]

    def get_queryset(self):
        queryset = super().get_queryset()
        search = self.request.query_params.get("search")
        if search:
            queryset = queryset.filter(name__icontains=search)
        status_param = self.request.query_params.get("status")
        if status_param:
            queryset = queryset.filter(status=status_param)
        return queryset

    def get_serializer_class(self):
        if self.request.method == "POST":
            return PathwayWriteSerializer
        return PathwayListSerializer

    def list(self, request, *args, **kwargs):
        pathways = self.filter_queryset(self.get_queryset())
        page = self.paginate_queryset(pathways)
        serializer = self.get_serializer(page, many=True, context={"request": request})
        paginated_data = self.paginator.get_paginated_response(serializer.data).data
        return success_response(paginated_data, message="Pathways fetched successfully")

    def create(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        pathway = serializer.save()
        return success_response(
            PathwayDetailSerializer(pathway, context={"request": request}).data,
            message="Pathway created successfully",
            status_code=201,
        )


class PathwayDetailView(generics.RetrieveUpdateDestroyAPIView):
    http_method_names = ["get", "patch", "delete", "head", "options"]
    queryset = catalog_pathways()

    def get_permissions(self):
        if self.request.method == "GET":
            return [IsAuthenticated()]
        return [IsAdmin()]

    def get_serializer_class(self):
        if self.request.method == "PATCH":
            return PathwayWriteSerializer
        return PathwayDetailSerializer

    def retrieve(self, request, *args, **kwargs):
        try:
            pathway = self.get_queryset().get(pk=kwargs["pk"])
        except Pathway.DoesNotExist:
            return error_response(message="Pathway with the given id does not exist.", status_code=404)

        serializer = self.get_serializer(pathway, context={"request": request})
        return success_response(serializer.data, message="Pathway fetched successfully")

    def update(self, request, *args, **kwargs):
        try:
            pathway = self.get_queryset().get(pk=kwargs["pk"])
        except Pathway.DoesNotExist:
            return error_response(message="Pathway with the given id does not exist.", status_code=404)

        partial = kwargs.pop("partial", False)
        serializer = self.get_serializer(pathway, data=request.data, partial=partial)
        serializer.is_valid(raise_exception=True)
        pathway = serializer.save()
        return success_response(
            PathwayDetailSerializer(pathway, context={"request": request}).data,
            message="Pathway updated successfully",
        )

    def destroy(self, request, *args, **kwargs):
        try:
            pathway = self.get_queryset().get(pk=kwargs["pk"])
        except Pathway.DoesNotExist:
            return error_response(message="Pathway with the given id does not exist.", status_code=404)

        pathway.delete()
        return success_response(None, message="Pathway deleted successfully")


class PathwayCourseAttachView(generics.GenericAPIView):
    http_method_names = ["post", "head", "options"]
    serializer_class = PathwayCourseAttachSerializer
    permission_classes = [IsAdmin]

    def post(self, request, pathway_id):
        try:
            pathway = catalog_pathways().get(pk=pathway_id)
        except Pathway.DoesNotExist:
            return error_response(message="Pathway with the given id does not exist.", status_code=404)

        serializer = self.get_serializer(data=request.data, context={"pathway": pathway})
        serializer.is_valid(raise_exception=True)
        pathway_course = serializer.save()

        return success_response(
            PathwayCourseSerializer(pathway_course, context={"request": request}).data,
            message="Course attached to pathway successfully",
            status_code=201,
        )


class PathwayCourseDetachView(generics.GenericAPIView):
    http_method_names = ["delete", "head", "options"]
    permission_classes = [IsAdmin]

    def delete(self, request, pathway_id, course_id):
        deleted_count, _ = PathwayCourse.objects.filter(
            pathway__is_custom=False, pathway_id=pathway_id, course_id=course_id
        ).delete()
        if not deleted_count:
            return error_response(message="This course is not attached to the pathway.", status_code=404)
        return success_response(None, message="Course detached from pathway successfully")


class PathwayCourseOrderView(generics.GenericAPIView):
    http_method_names = ["patch", "head", "options"]
    serializer_class = PathwayCourseOrderEntrySerializer
    permission_classes = [IsAdmin]

    def patch(self, request, pathway_id):
        if not catalog_pathways().filter(pk=pathway_id).exists():
            return error_response(message="Pathway with the given id does not exist.", status_code=404)

        serializer = self.get_serializer(data=request.data, many=True)
        serializer.is_valid(raise_exception=True)

        try:
            pathway_courses = reorder_pathway_courses(pathway_id, serializer.validated_data)
        except PathwayReorderError as exc:
            return error_response(message=str(exc), status_code=400)

        return success_response(
            PathwayCourseSerializer(pathway_courses, many=True, context={"request": request}).data,
            message="Pathway courses reordered successfully",
        )


class PathwayBundleRuleListCreateView(generics.ListCreateAPIView):
    queryset = PathwayBundleRule.objects.all()
    pagination_class = None

    def get_permissions(self):
        if self.request.method == "POST":
            return [IsAdmin()]
        return [IsAuthenticated()]

    def get_serializer_class(self):
        if self.request.method == "POST":
            return PathwayBundleRuleWriteSerializer
        return PathwayBundleRuleSerializer

    def list(self, request, *args, **kwargs):
        rules = self.filter_queryset(self.get_queryset())
        serializer = self.get_serializer(rules, many=True)
        return success_response(serializer.data, message="Bundle rules fetched successfully")

    def create(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        rule = serializer.save()
        return success_response(
            PathwayBundleRuleSerializer(rule).data,
            message="Bundle rule created successfully",
            status_code=201,
        )


class PathwayBundleRuleDetailView(generics.RetrieveUpdateDestroyAPIView):
    http_method_names = ["patch", "delete", "head", "options"]
    queryset = PathwayBundleRule.objects.all()
    permission_classes = [IsAdmin]

    def get_serializer_class(self):
        return PathwayBundleRuleWriteSerializer

    def update(self, request, *args, **kwargs):
        try:
            rule = self.get_queryset().get(pk=kwargs["pk"])
        except PathwayBundleRule.DoesNotExist:
            return error_response(message="Bundle rule with the given id does not exist.", status_code=404)

        partial = kwargs.pop("partial", False)
        serializer = self.get_serializer(rule, data=request.data, partial=partial)
        serializer.is_valid(raise_exception=True)
        rule = serializer.save()
        return success_response(
            PathwayBundleRuleSerializer(rule).data, message="Bundle rule updated successfully"
        )

    def destroy(self, request, *args, **kwargs):
        try:
            rule = self.get_queryset().get(pk=kwargs["pk"])
        except PathwayBundleRule.DoesNotExist:
            return error_response(message="Bundle rule with the given id does not exist.", status_code=404)

        rule.delete()
        return success_response(None, message="Bundle rule deleted successfully")


class PathwayCheckoutView(generics.GenericAPIView):
    """Dummy-payment checkout: no real payment gateway yet — the frontend simulates
    payment success, then calls this to grant pathway entitlements + enroll the
    student in every published course inside the purchased pathway(s).

    One of the **two doors** a student application gates
    (`student_onboarding.services.can_learn`), the other being
    `enrollments.CoursePurchaseView`. Joining the programme is the only thing
    approval decides: every other student-facing write already requires an
    enrolment, so acquiring one is the only place an unapproved account could
    become a participant.

    The two are listed rather than OR'd: `IsStudent` still leads, so a teacher
    reaching a student checkout is told what they always were, and
    `IsApprovedStudent` adds "and is not sitting behind an undecided
    application of its own". DRF reports the first failing class's `.message`,
    so a waiting applicant reads that one's sentence rather than a bare "you do
    not have permission". A student holding no application — every student an
    admin created, invited or seeded — passes it unchanged.
    """

    serializer_class = PathwayCheckoutRequestSerializer
    permission_classes = [IsStudent, IsApprovedStudent]

    def post(self, request):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        result = checkout_pathways(request.user, serializer.validated_data["pathway_ids"])
        enrolled_count = len(result["enrolled_pathways"])
        already_count = len(result["already_enrolled_pathways"])
        failed_count = len(result["failed_pathways"])

        if not enrolled_count and not already_count:
            message = "Checkout failed — none of the selected pathways could be processed."
        elif failed_count:
            message = (
                f"{enrolled_count} pathway(s) unlocked successfully, "
                f"{failed_count} couldn't be processed."
            )
        else:
            message = "Payment successful — your pathway access is ready."

        return success_response(result, message=message)


class MyPathwaysView(generics.ListAPIView):
    serializer_class = PathwayEnrollmentSerializer
    permission_classes = [IsAuthenticated]
    pagination_class = None

    def get_queryset(self):
        return PathwayEnrollment.objects.filter(
            user=self.request.user, status=PathwayEnrollment.EnrollmentStatus.ACTIVE
        ).select_related("pathway")

    def list(self, request, *args, **kwargs):
        enrollments = self.filter_queryset(self.get_queryset())
        serializer = self.get_serializer(enrollments, many=True, context={"request": request})
        return success_response(serializer.data, message="My pathways fetched successfully")


class CustomPathwayBaseView(generics.GenericAPIView):
    """Shared scoping for the student-built ("build your own") pathways.

    Everything here is owner-scoped: another student's bundle is a 404, never
    a 403, so ids can't be probed. Admin pathway endpoints deliberately can't
    reach these rows, and these can't reach catalog pathways.
    """

    permission_classes = [IsStudent]
    pagination_class = None

    def get_queryset(self):
        user = self.request.user
        return (
            Pathway.objects.filter(is_custom=True, created_by=user)
            .annotate(
                is_purchased_flag=Exists(
                    PathwayEnrollment.objects.filter(pathway=OuterRef("pk"), user=user)
                )
            )
            .prefetch_related("pathway_courses__course")
            .order_by("-created_at", "-pk")
        )


class CustomPathwayListCreateView(CustomPathwayBaseView, generics.ListCreateAPIView):
    def get_serializer_class(self):
        if self.request.method == "POST":
            return CustomPathwayWriteSerializer
        return CustomPathwaySerializer

    def list(self, request, *args, **kwargs):
        serializer = CustomPathwaySerializer(
            self.get_queryset(), many=True, context={"request": request}
        )
        return success_response(serializer.data, message="Custom pathways fetched successfully")

    def create(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        try:
            pathway = create_custom_pathway(
                request.user,
                name=serializer.validated_data["name"],
                summary=serializer.validated_data.get("summary", ""),
                course_ids=serializer.validated_data["course_ids"],
            )
        except CustomPathwayError as exc:
            return error_response(message=str(exc), status_code=400)

        return success_response(
            CustomPathwaySerializer(pathway, context={"request": request}).data,
            message="Pathway created successfully",
            status_code=201,
        )


class CustomPathwayDetailView(CustomPathwayBaseView, generics.RetrieveUpdateDestroyAPIView):
    http_method_names = ["get", "patch", "delete", "head", "options"]

    def get_serializer_class(self):
        if self.request.method == "PATCH":
            return CustomPathwayWriteSerializer
        return CustomPathwaySerializer

    def _get_pathway(self, pk):
        return self.get_queryset().filter(pk=pk).first()

    def retrieve(self, request, *args, **kwargs):
        pathway = self._get_pathway(kwargs["pk"])
        if pathway is None:
            return error_response(message="Pathway with the given id does not exist.", status_code=404)

        return success_response(
            CustomPathwaySerializer(pathway, context={"request": request}).data,
            message="Pathway fetched successfully",
        )

    def update(self, request, *args, **kwargs):
        pathway = self._get_pathway(kwargs["pk"])
        if pathway is None:
            return error_response(message="Pathway with the given id does not exist.", status_code=404)

        serializer = self.get_serializer(pathway, data=request.data, partial=True)
        serializer.is_valid(raise_exception=True)

        try:
            pathway = update_custom_pathway(
                request.user,
                pathway,
                name=serializer.validated_data.get("name"),
                summary=serializer.validated_data.get("summary"),
                course_ids=serializer.validated_data.get("course_ids"),
            )
        except CustomPathwayError as exc:
            return error_response(message=str(exc), status_code=400)

        return success_response(
            CustomPathwaySerializer(
                self._get_pathway(pathway.pk), context={"request": request}
            ).data,
            message="Pathway updated successfully",
        )

    def destroy(self, request, *args, **kwargs):
        pathway = self._get_pathway(kwargs["pk"])
        if pathway is None:
            return error_response(message="Pathway with the given id does not exist.", status_code=404)

        try:
            delete_custom_pathway(pathway)
        except CustomPathwayError as exc:
            return error_response(message=str(exc), status_code=400)

        return success_response(None, message="Pathway deleted successfully")

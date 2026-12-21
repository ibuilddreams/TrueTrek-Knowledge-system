import json
import os

from django.http import QueryDict
from django.db import transaction
from django.db.models import Count
from rest_framework import serializers

from common.image import build_absolute_image_url
from common.models import Status
from common.ordering import get_next_order
from courses.models import Course
from courses.serializers import INTRO_VIDEO_EXTENSIONS, INTRO_VIDEO_MAX_SIZE_MB

from .models import (
    Audience,
    Pathway,
    PathwayBundleRule,
    PathwayCourse,
    PathwayEnrollment,
    PathwayTier,
)
from .services import (
    MAX_CUSTOM_PATHWAY_COURSES,
    MIN_CUSTOM_PATHWAY_COURSES,
    PATHWAY_COURSE_ORDERING,
    is_custom_pathway_purchased,
)


class AudienceSerializer(serializers.ModelSerializer):
    class Meta:
        model = Audience
        fields = ["slug", "name"]
        read_only_fields = fields

# Caps for the bullet-list fields on the public pathway page. Mirrors the
# equivalent limits on Course.learning_outcomes (courses/serializers.py).
MAX_BULLET_POINTS = 12
MAX_BULLET_POINT_LENGTH = 300

# The JSON list fields a pathway write accepts, in one place so the multipart
# coercion and the per-field validation can't drift apart.
BULLET_LIST_FIELDS = ("learning_outcomes", "who_is_for", "prerequisites")


def clean_bullet_list(value, field_label):
    """Normalise one bullet-list field: trim, drop blanks, enforce the caps."""
    if not isinstance(value, list):
        raise serializers.ValidationError(f"{field_label} must be a list of points.")
    points = []
    for item in value:
        if not isinstance(item, str):
            raise serializers.ValidationError(f"Each {field_label} point must be text.")
        text = " ".join(item.split())
        if not text:
            continue
        if len(text) > MAX_BULLET_POINT_LENGTH:
            raise serializers.ValidationError(
                f"Each {field_label} point must be at most {MAX_BULLET_POINT_LENGTH} characters."
            )
        points.append(text)
    if len(points) > MAX_BULLET_POINTS:
        raise serializers.ValidationError(
            f"{field_label} can have at most {MAX_BULLET_POINTS} points."
        )
    return points


def serialize_pathway_tiers(pathway):
    """Tier badges for a pathway.

    A pathway can belong to more than one tier — every tier it's currently
    attached to, not just one, so the badge can show all of them.
    """
    return [
        {"id": tp.tier_id, "name": tp.tier.name, "slug": tp.tier.slug, "level": tp.tier.level}
        for tp in pathway.tier_pathways.select_related("tier").order_by("tier__level")
    ]


class PathwayTierSerializer(serializers.ModelSerializer):
    """One band inside a pathway (Pathway > Tier > Course).

    `course_count` is the number of this pathway's courses filed under the
    band. It is annotated by the views that list several tiers at once and
    falls back to a count here, so the serializer still works on its own.
    """

    course_count = serializers.SerializerMethodField()

    class Meta:
        model = PathwayTier
        fields = [
            "id",
            "name",
            "focus_area",
            "description",
            "order",
            "course_count",
            "created_at",
            "updated_at",
        ]
        read_only_fields = fields

    def get_course_count(self, obj):
        annotated = getattr(obj, "course_total", None)
        if annotated is not None:
            return annotated
        return obj.tier_courses.count()


class PathwayTierWriteSerializer(serializers.ModelSerializer):
    class Meta:
        model = PathwayTier
        fields = ["id", "name", "focus_area", "description"]
        read_only_fields = ["id"]

    def validate_name(self, value):
        name = " ".join(value.split())
        if not name:
            raise serializers.ValidationError("Please give the tier a name.")
        pathway = self.context["pathway"]
        queryset = PathwayTier.objects.filter(pathway=pathway, name__iexact=name)
        if self.instance is not None:
            queryset = queryset.exclude(pk=self.instance.pk)
        if queryset.exists():
            raise serializers.ValidationError(
                "This pathway already has a tier with this name."
            )
        return name

    def create(self, validated_data):
        pathway = self.context["pathway"]
        return PathwayTier.objects.create(
            pathway=pathway,
            order=get_next_order(PathwayTier.objects.filter(pathway=pathway)),
            **validated_data,
        )


class PathwayTierOrderEntrySerializer(serializers.Serializer):
    pathwaytier_id = serializers.IntegerField()
    order = serializers.IntegerField(min_value=1)


def serialize_pathway_course_tiers(pathway, context=None):
    """The bands *inside* a pathway, in order — the middle level of
    Pathway > Tier > Course.

    Deliberately not called `tiers`: a pathway payload already carries that
    key, and it means the rungs of the `tiers` app's ladder the pathway hangs
    from (`serialize_pathway_tiers` above). These two are different axes with
    one English word between them, so the API spells this one out.
    """
    # A list view prefetches these with their counts
    # (`services.pathway_tier_prefetch`); honouring that cache is what keeps a
    # page of pathways from costing a query per row.
    if "pathway_tiers" in getattr(pathway, "_prefetched_objects_cache", {}):
        tiers = pathway.pathway_tiers.all()
    else:
        tiers = pathway.pathway_tiers.annotate(course_total=Count("tier_courses")).order_by(
            "order", "id"
        )
    return PathwayTierSerializer(tiers, many=True, context=context or {}).data


class PathwayCourseCourseSerializer(serializers.ModelSerializer):
    image = serializers.SerializerMethodField()

    class Meta:
        model = Course
        fields = ["id", "title", "slug", "code", "status", "image", "amount"]
        read_only_fields = fields

    def get_image(self, obj):
        return build_absolute_image_url(self.context.get("request"), obj.thumbnail)


class PathwayCourseSerializer(serializers.ModelSerializer):
    course = PathwayCourseCourseSerializer(read_only=True)
    # The band this course sits in, as an id into the payload's own
    # `pathway_tiers` list. Sent flat rather than nesting the courses inside
    # their tiers so that every existing reader of `courses` keeps working and
    # a course filed under no tier still has somewhere to appear.
    tier = serializers.PrimaryKeyRelatedField(read_only=True)

    class Meta:
        model = PathwayCourse
        fields = ["id", "course", "tier", "order"]
        read_only_fields = fields


class PathwayListSerializer(serializers.ModelSerializer):
    audiences = AudienceSerializer(many=True, read_only=True)
    # Which of those cards the bundle was written for -- the one the audience
    # pages lead with. Null where it was written for no card in particular.
    primary_audience = AudienceSerializer(read_only=True)
    course_count = serializers.SerializerMethodField()
    tiers = serializers.SerializerMethodField()
    pathway_tiers = serializers.SerializerMethodField()

    class Meta:
        model = Pathway
        fields = [
            "id",
            "name",
            "slug",
            "summary",
            "status",
            "base_price",
            "difficulty",
            "duration_weeks",
            "tiers",
            "pathway_tiers",
            "audiences",
            "primary_audience",
            "course_count",
            "created_at",
            "updated_at",
        ]
        read_only_fields = fields

    def get_tiers(self, obj):
        return serialize_pathway_tiers(obj)

    def get_pathway_tiers(self, obj):
        return serialize_pathway_course_tiers(obj, self.context)

    def get_course_count(self, obj):
        if hasattr(obj, "published_course_count"):
            return obj.published_course_count
        return obj.pathway_courses.count()


class PathwayDetailSerializer(serializers.ModelSerializer):
    audiences = AudienceSerializer(many=True, read_only=True)
    primary_audience = AudienceSerializer(read_only=True)
    courses = serializers.SerializerMethodField()
    tiers = serializers.SerializerMethodField()
    pathway_tiers = serializers.SerializerMethodField()
    course_count = serializers.IntegerField(source="pathway_courses.count", read_only=True)
    # An uploaded introduction travels as a URL the player can open, never as
    # a storage path — the same shape `CourseDetailSerializer.intro_video_file`
    # has, so the pathway page treats it exactly as a course page does.
    intro_video_file = serializers.SerializerMethodField()

    class Meta:
        model = Pathway
        fields = [
            "id",
            "name",
            "slug",
            "summary",
            "description",
            "status",
            "base_price",
            "purpose",
            "learning_outcomes",
            "who_is_for",
            "prerequisites",
            "difficulty",
            "duration_weeks",
            "intro_video_url",
            "intro_video_file",
            "tiers",
            "pathway_tiers",
            "audiences",
            "primary_audience",
            "course_count",
            "courses",
            "is_custom",
            "created_at",
            "updated_at",
        ]
        read_only_fields = fields

    def get_tiers(self, obj):
        return serialize_pathway_tiers(obj)

    def get_pathway_tiers(self, obj):
        return serialize_pathway_course_tiers(obj, self.context)

    def get_intro_video_file(self, obj):
        return build_absolute_image_url(self.context.get("request"), obj.intro_video_file)

    def get_courses(self, obj):
        pathway_courses = obj.pathway_courses.select_related("course", "tier").order_by(
            *PATHWAY_COURSE_ORDERING
        )
        return PathwayCourseSerializer(pathway_courses, many=True, context=self.context).data


class PublicPathwayDetailSerializer(PathwayDetailSerializer):
    """Anonymous-safe pathway preview — published pathways/courses only."""

    def get_courses(self, obj):
        pathway_courses = (
            obj.pathway_courses.select_related("course", "tier")
            .filter(course__status=Status.PUBLISHED)
            .order_by(*PATHWAY_COURSE_ORDERING)
        )
        return PathwayCourseSerializer(pathway_courses, many=True, context=self.context).data


class PathwayWriteSerializer(serializers.ModelSerializer):
    audience_slugs = serializers.SlugRelatedField(
        source="audiences", slug_field="slug", queryset=Audience.objects.all(),
        many=True, required=False,
    )
    # The card this bundle was written for, which is the one that leads with
    # it. Nullable rather than required: a pathway built for several cards at
    # once leads none of them, and says so by sending an empty value.
    primary_audience_slug = serializers.SlugRelatedField(
        source="primary_audience", slug_field="slug", queryset=Audience.objects.all(),
        required=False, allow_null=True,
    )

    class Meta:
        model = Pathway
        fields = [
            "id",
            "name",
            "summary",
            "description",
            "status",
            "base_price",
            "purpose",
            "learning_outcomes",
            "who_is_for",
            "prerequisites",
            "difficulty",
            "duration_weeks",
            "intro_video_url",
            "intro_video_file",
            "audience_slugs",
            "primary_audience_slug",
        ]
        read_only_fields = ["id"]

    def to_internal_value(self, data):
        # The admin form posts JSON, but accept a multipart/form-encoded body
        # too (same tolerance as CourseWriteSerializer) so the bullet lists can
        # arrive as JSON-encoded strings rather than only as real lists.
        if isinstance(data, QueryDict):
            # `audience_slugs` is many-valued, so it keeps every value it was
            # sent with. A form clearing the last audience has to be able to
            # say so, and a multipart body cannot carry an empty list — an
            # absent key means "leave them alone" (which is what the form does
            # when the audience picker failed to load). So a single empty
            # string is how "no audiences" is spelled, and it is filtered back
            # out to the empty list the serializer wants.
            data = {
                key: (
                    [value for value in data.getlist(key) if value != ""]
                    if key == "audience_slugs"
                    else data.getlist(key)[-1]
                )
                for key in data
            }

        # A multipart form that leaves the upload box empty sends an empty
        # string, which a FileField reads as "that is not a file" rather than
        # as "I sent nothing". Dropping it keeps an edit that only changes the
        # name from clearing a video that was already uploaded — the same
        # tolerance `CourseWriteSerializer.to_internal_value` has.
        if isinstance(data, dict) and data.get("intro_video_file") in ("", None):
            data.pop("intro_video_file", None)

        # "Written for nobody in particular" is a real answer and a multipart
        # body has no null to say it with, so the empty string is how the form
        # spells it — read as the null the field accepts rather than as a slug
        # no audience has. An absent key still means "leave it alone".
        if isinstance(data, dict) and data.get("primary_audience_slug") == "":
            data["primary_audience_slug"] = None

        for field in BULLET_LIST_FIELDS:
            value = data.get(field)
            if isinstance(value, str):
                try:
                    data[field] = json.loads(value)
                except ValueError:
                    raise serializers.ValidationError({field: "Must be a valid JSON list."})

        return super().to_internal_value(data)

    def validate_learning_outcomes(self, value):
        return clean_bullet_list(value, "Learning outcomes")

    def validate_who_is_for(self, value):
        return clean_bullet_list(value, "Who this is for")

    def validate_prerequisites(self, value):
        return clean_bullet_list(value, "Prerequisites")

    def validate_intro_video_file(self, value):
        """The uploaded introduction, judged exactly as a course's is."""
        if not value:
            return value
        if value.size > INTRO_VIDEO_MAX_SIZE_MB * 1024 * 1024:
            raise serializers.ValidationError(
                f"Video size must not exceed {INTRO_VIDEO_MAX_SIZE_MB}MB."
            )
        extension = os.path.splitext(value.name)[1].lower()
        if extension not in INTRO_VIDEO_EXTENSIONS:
            raise serializers.ValidationError(
                "Unsupported video type. Allowed types: "
                f"{', '.join(INTRO_VIDEO_EXTENSIONS)}."
            )
        return value

    def validate(self, attrs):
        """Keeps a pathway's introduction to one video.

        It may arrive two ways — a link (`intro_video_url`) or an upload
        (`intro_video_file`) — and a pathway carries **one**, so the rules are
        the ones a course and a video lesson already follow: a single request
        may not send both, and whichever one it does send replaces the other
        rather than sitting beside it. Left alone, a link saved over an earlier
        upload would never play, because the player prefers the file.

        Values are read through to the instance when a PATCH leaves them out,
        so an edit touching only the name is judged against what the pathway
        actually is rather than against an empty payload.
        """
        attrs = super().validate(attrs)

        def current(field, default=None):
            if field in attrs:
                return attrs[field]
            return getattr(self.instance, field, default)

        url_sent = "intro_video_url" in attrs
        file_sent = "intro_video_file" in attrs
        intro_video_url = (current("intro_video_url", "") or "").strip()
        intro_video_file = current("intro_video_file", None)

        if url_sent and intro_video_url and file_sent and intro_video_file:
            raise serializers.ValidationError(
                {
                    "intro_video_url": (
                        "Provide either a video link or an uploaded video file, "
                        "not both."
                    )
                }
            )
        if file_sent and intro_video_file:
            intro_video_url = ""
        elif url_sent and intro_video_url:
            intro_video_file = None

        # Only written back when this request actually spoke about the video,
        # so a PATCH that never mentions it leaves both columns untouched.
        if url_sent or file_sent:
            attrs["intro_video_url"] = intro_video_url
            attrs["intro_video_file"] = intro_video_file or None

        self._assert_lead_is_one_of_the_audiences(attrs)
        return attrs

    def _assert_lead_is_one_of_the_audiences(self, attrs):
        """A pathway may only lead a card that actually lists it.

        `primary_audience` is read by the audience pages as "sort this one
        first", so pointing it at a card the pathway is not filed under stores
        a lead nothing can ever use. Refusing is better than silently clearing
        it: the two ways to reach this state are an admin picking a lead and
        then unticking that card, and one unticking the card and leaving the
        lead behind, and in both the form can say which pair disagrees.

        Both halves read through to the instance, because the usual edit is a
        PATCH carrying only one of them.
        """
        lead_sent = "primary_audience" in attrs
        audiences_sent = "audiences" in attrs
        if not lead_sent and not audiences_sent:
            return

        lead = attrs["primary_audience"] if lead_sent else getattr(
            self.instance, "primary_audience", None
        )
        if lead is None:
            return

        if audiences_sent:
            audiences = attrs["audiences"]
        elif self.instance:
            audiences = list(self.instance.audiences.all())
        else:
            audiences = []

        if lead.pk not in {audience.pk for audience in audiences}:
            raise serializers.ValidationError(
                {
                    "primary_audience_slug": (
                        f"{lead.name} is not one of this pathway's audiences, so "
                        "its page would never list it. Add that audience, or "
                        "clear the audience this pathway is written for."
                    )
                }
            )

    def validate_name(self, value):
        queryset = Pathway.objects.filter(name__iexact=value, is_custom=False)
        if self.instance:
            queryset = queryset.exclude(pk=self.instance.pk)
        if queryset.exists():
            raise serializers.ValidationError("A pathway with this name already exists.")
        return value

    def validate_base_price(self, value):
        if value < 0:
            raise serializers.ValidationError("Base price must be a positive number.")
        return value

    @transaction.atomic
    def create(self, validated_data):
        return super().create(validated_data)

    @transaction.atomic
    def update(self, instance, validated_data):
        return super().update(instance, validated_data)


class PathwayCourseAttachSerializer(serializers.Serializer):
    course = serializers.PrimaryKeyRelatedField(queryset=Course.objects.all())
    # Optional: attaching a course straight into a band saves the second call
    # the admin screen would otherwise make. Left out, the course lands in the
    # pathway unfiled, which is what every attachment did before tiers existed.
    tier = serializers.PrimaryKeyRelatedField(
        queryset=PathwayTier.objects.all(), required=False, allow_null=True
    )

    def validate_course(self, value):
        pathway = self.context["pathway"]
        if PathwayCourse.objects.filter(pathway=pathway, course=value).exists():
            raise serializers.ValidationError("This course is already attached to the pathway.")
        return value

    def validate_tier(self, value):
        if value is not None and value.pathway_id != self.context["pathway"].pk:
            raise serializers.ValidationError("That tier belongs to a different pathway.")
        return value

    def create(self, validated_data):
        pathway = self.context["pathway"]
        return PathwayCourse.objects.create(
            pathway=pathway,
            course=validated_data["course"],
            tier=validated_data.get("tier"),
            order=get_next_order(PathwayCourse.objects.filter(pathway=pathway)),
        )


class PathwayCourseOrderEntrySerializer(serializers.Serializer):
    pathwaycourse_id = serializers.IntegerField()
    order = serializers.IntegerField(min_value=1)


class PathwayBundleRuleSerializer(serializers.ModelSerializer):
    class Meta:
        model = PathwayBundleRule
        fields = ["id", "pathway_count", "discount_percent", "created_at", "updated_at"]
        read_only_fields = fields


class PathwayBundleRuleWriteSerializer(serializers.ModelSerializer):
    class Meta:
        model = PathwayBundleRule
        fields = ["id", "pathway_count", "discount_percent"]
        read_only_fields = ["id"]

    def validate_pathway_count(self, value):
        if value < 2:
            raise serializers.ValidationError("Bundle rules apply to two or more pathways.")
        queryset = PathwayBundleRule.objects.filter(pathway_count=value)
        if self.instance:
            queryset = queryset.exclude(pk=self.instance.pk)
        if queryset.exists():
            raise serializers.ValidationError("A bundle rule for this pathway count already exists.")
        return value

    def validate_discount_percent(self, value):
        if value < 0 or value > 100:
            raise serializers.ValidationError("Discount percent must be between 0 and 100.")
        return value


class PathwayCheckoutRequestSerializer(serializers.Serializer):
    pathway_ids = serializers.ListField(
        child=serializers.IntegerField(), allow_empty=False, min_length=1
    )
    voucher_code = serializers.CharField(required=False, allow_blank=True)

    def validate_pathway_ids(self, value):
        if len(value) != len(set(value)):
            raise serializers.ValidationError("Duplicate pathway ids are not allowed.")
        return value


class PathwayEnrollmentPathwaySerializer(serializers.ModelSerializer):
    class Meta:
        model = Pathway
        fields = ["id", "name", "slug", "summary", "is_custom"]
        read_only_fields = fields


class PathwayEnrollmentSerializer(serializers.ModelSerializer):
    pathway = PathwayEnrollmentPathwaySerializer(read_only=True)

    class Meta:
        model = PathwayEnrollment
        fields = ["id", "pathway", "status", "price_paid", "enrolled_at"]
        read_only_fields = fields


class CustomPathwaySerializer(serializers.ModelSerializer):
    """A student's own "build your own" bundle, with its courses and buy state."""

    courses = serializers.SerializerMethodField()
    course_count = serializers.SerializerMethodField()
    is_purchased = serializers.SerializerMethodField()

    class Meta:
        model = Pathway
        fields = [
            "id",
            "name",
            "slug",
            "summary",
            "base_price",
            "course_count",
            "courses",
            "is_purchased",
            "created_at",
            "updated_at",
        ]
        read_only_fields = fields

    def get_courses(self, obj):
        pathway_courses = sorted(obj.pathway_courses.all(), key=lambda pc: pc.order)
        return PathwayCourseSerializer(pathway_courses, many=True, context=self.context).data

    def get_course_count(self, obj):
        return len(obj.pathway_courses.all())

    def get_is_purchased(self, obj):
        # Annotated by the list/detail views so a list doesn't run one query
        # per row; the fallback keeps the serializer usable on its own.
        annotated = getattr(obj, "is_purchased_flag", None)
        if annotated is not None:
            return annotated
        return is_custom_pathway_purchased(obj)


class CustomPathwayWriteSerializer(serializers.Serializer):
    """Create/update payload for a custom pathway.

    Deliberately not a ModelSerializer: a student only ever chooses a name, a
    note and the courses — price, slug, status and ownership are all derived
    server-side in `services.create_custom_pathway`.
    """

    name = serializers.CharField(max_length=255)
    summary = serializers.CharField(max_length=500, required=False, allow_blank=True)
    course_ids = serializers.ListField(
        child=serializers.IntegerField(),
        allow_empty=False,
        min_length=MIN_CUSTOM_PATHWAY_COURSES,
        max_length=MAX_CUSTOM_PATHWAY_COURSES,
        error_messages={
            "min_length": (
                f"Pick at least {MIN_CUSTOM_PATHWAY_COURSES} courses to build a pathway."
            ),
            "max_length": (
                f"A pathway can hold at most {MAX_CUSTOM_PATHWAY_COURSES} courses."
            ),
        },
    )

    def validate_name(self, value):
        name = " ".join(value.split())
        if not name:
            raise serializers.ValidationError("Please give your pathway a name.")

        queryset = Pathway.objects.filter(
            is_custom=True, created_by=self.context["request"].user, name__iexact=name
        )
        if self.instance is not None:
            queryset = queryset.exclude(pk=self.instance.pk)
        if queryset.exists():
            raise serializers.ValidationError("You already have a pathway with this name.")
        return name

    def validate_summary(self, value):
        return " ".join(value.split())

    def validate_course_ids(self, value):
        if len(value) != len(set(value)):
            raise serializers.ValidationError("Duplicate courses are not allowed.")
        return value

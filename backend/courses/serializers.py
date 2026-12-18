import json
import os

from django.contrib.auth import get_user_model
from django.http import QueryDict
from rest_framework import serializers

from assignments.models import Assignment
from common.models import Status
from common.image import build_absolute_image_url
from enrollments.models import Enrollment
from lessons.models import Lesson
from lessons.serializers import ALLOWED_FILE_EXTENSIONS, MAX_FILE_SIZE_MB
from modules.models import Module
from quizzes.models import Quiz

from .models import Category, Course, CourseInstructor, Tag

UserModel = get_user_model()

MAX_LEARNING_OUTCOMES = 12
MAX_LEARNING_OUTCOME_LENGTH = 300

# An uploaded course introduction is judged by exactly the rule a video lesson
# is judged by, read from `lessons.serializers` rather than written out again:
# it is the same kind of file, played by the same player, and two copies of
# "what counts as a video" would drift the first time one of them was widened.
INTRO_VIDEO_MAX_SIZE_MB = MAX_FILE_SIZE_MB[Lesson.ContentType.VIDEO]
INTRO_VIDEO_EXTENSIONS = ALLOWED_FILE_EXTENSIONS[Lesson.ContentType.VIDEO]

class SimpleCourseSerializer(serializers.ModelSerializer):
    class Meta:
        model = Course
        fields = ["id", "title", "slug"]
        read_only_fields = fields

class TagSerializer(serializers.ModelSerializer):
    class Meta:
        model = Tag
        fields = ["id", "name", "slug"]
        read_only_fields = fields


class TagWriteSerializer(serializers.ModelSerializer):
    class Meta:
        model = Tag
        fields = ["id", "name", "slug"]
        read_only_fields = ["id", "slug"]

    def validate_name(self, value):
        queryset = Tag.objects.filter(name__iexact=value)
        if self.instance:
            queryset = queryset.exclude(pk=self.instance.pk)
        if queryset.exists():
            raise serializers.ValidationError("A tag with this name already exists.")
        return value


class CourseInstructorSerializer(serializers.ModelSerializer):
    id = serializers.IntegerField(source="instructor.id", read_only=True)
    name = serializers.CharField(source="instructor.name", read_only=True)
    email = serializers.EmailField(source="instructor.email", read_only=True)

    class Meta:
        model = CourseInstructor
        fields = ["id", "name", "email", "is_lead"]
        read_only_fields = fields


class CategoryCourseSerializer(serializers.ModelSerializer):
    tags = TagSerializer(many=True, read_only=True)
    instructors = CourseInstructorSerializer(many=True, read_only=True)

    class Meta:
        model = Course
        fields = ["id", "title", "slug", "code", "status", "tags", "instructors"]
        read_only_fields = fields


class CategorySerializer(serializers.ModelSerializer):
    courses = CategoryCourseSerializer(many=True, read_only=True)

    class Meta:
        model = Category
        fields = ["id", "name", "slug", "created_at", "updated_at", "courses"]
        read_only_fields = ["id", "slug", "created_at", "updated_at"]

    def validate_name(self, value):
        queryset = Category.objects.filter(name__iexact=value)
        if self.instance:
            queryset = queryset.exclude(pk=self.instance.pk)
        if queryset.exists():
            raise serializers.ValidationError("A category with this name already exists.")
        return value


class CourseCategorySerializer(serializers.ModelSerializer):
    class Meta:
        model = Category
        fields = ["id", "name", "slug"]
        read_only_fields = fields


class CourseListSerializer(serializers.ModelSerializer):
    category = CourseCategorySerializer(read_only=True)
    tags = TagSerializer(many=True, read_only=True)
    instructors = CourseInstructorSerializer(many=True, read_only=True)
    image = serializers.SerializerMethodField()

    class Meta:
        model = Course
        fields = ["id", "title", "slug", "code", "image", "category", "status", "delivery_mode", "amount", "tags", "instructors", "created_at", "updated_at"]
        read_only_fields = fields

    def get_image(self, obj):
        request = self.context.get("request")
        if obj.thumbnail and request:
            return request.build_absolute_uri(obj.thumbnail.url)
        return None


class PublicCourseListSerializer(CourseListSerializer):
    """Anonymous-safe course card data — published courses only, no instructor PII."""

    grade_label = serializers.CharField(read_only=True)

    class Meta(CourseListSerializer.Meta):
        fields = [
            "id",
            "title",
            "slug",
            "code",
            "description",
            "image",
            "category",
            "tags",
            "difficulty",
            "delivery_mode",
            "grade_label",
            "duration_minutes",
            "amount",
        ]
        read_only_fields = fields


class PublicCourseRecommendationSerializer(PublicCourseListSerializer):
    """Public course card plus how many students have purchased/enrolled."""

    purchase_count = serializers.IntegerField(read_only=True)

    class Meta(PublicCourseListSerializer.Meta):
        fields = PublicCourseListSerializer.Meta.fields + ["purchase_count"]
        read_only_fields = fields


class CourseLessonSerializer(serializers.ModelSerializer):
    file = serializers.SerializerMethodField()

    class Meta:
        model = Lesson
        fields = [
            "id",
            "title",
            "description",
            "content_type",
            "video_url",
            "file",
            "duration_minutes",
            "order",
        ]
        read_only_fields = fields

    def get_file(self, obj):
        return build_absolute_image_url(self.context.get("request"), obj.file)


class CourseAssignmentSerializer(serializers.ModelSerializer):
    class Meta:
        model = Assignment
        fields = [
            "id",
            "title",
            "description",
            "due_date",
            "total_marks",
            "status",
            "allow_resubmission",
            "order",
        ]
        read_only_fields = fields


class CourseQuizSerializer(serializers.ModelSerializer):
    class Meta:
        model = Quiz
        fields = [
            "id",
            "title",
            "description",
            "passing_score",
            "time_limit_minutes",
            "status",
            "order",
        ]
        read_only_fields = fields


class CourseModuleSerializer(serializers.ModelSerializer):
    lessons = CourseLessonSerializer(many=True, read_only=True)
    assignments = CourseAssignmentSerializer(many=True, read_only=True)
    quizzes = CourseQuizSerializer(many=True, read_only=True)

    class Meta:
        model = Module
        fields = [
            "id",
            "title",
            "description",
            "overview_video_url",
            "order",
            "lessons",
            "assignments",
            "quizzes",
        ]
        read_only_fields = fields


class CourseDetailSerializer(serializers.ModelSerializer):
    category = CourseCategorySerializer(read_only=True)
    tags = TagSerializer(many=True, read_only=True)
    instructors = CourseInstructorSerializer(many=True, read_only=True)
    modules = CourseModuleSerializer(many=True, read_only=True)
    image = serializers.SerializerMethodField()
    # An uploaded introduction travels as a URL the player can open, never as
    # a storage path — the same shape `LessonSerializer.file` has, so
    # `VideoLessonPlayer` treats a course's video exactly as a lesson's.
    intro_video_file = serializers.SerializerMethodField()

    class Meta:
        model = Course
        fields = [
            "id",
            "title",
            "slug",
            "code",
            "description",
            "thumbnail",
            "image",
            "category",
            "status",
            "difficulty",
            "delivery_mode",
            "intro_video_url",
            "intro_video_file",
            "duration_minutes",
            "amount",
            "learning_outcomes",
            "tags",
            "instructors",
            "modules",
        ]
        read_only_fields = fields

    def get_image(self, obj):
        request = self.context.get("request")
        if obj.thumbnail and request:
            return request.build_absolute_uri(obj.thumbnail.url)
        return None

    def get_intro_video_file(self, obj):
        return build_absolute_image_url(self.context.get("request"), obj.intro_video_file)


class PublicLessonOutlineSerializer(serializers.ModelSerializer):
    class Meta:
        model = Lesson
        fields = ["id", "title", "description", "content_type", "duration_minutes", "order"]
        read_only_fields = fields


class PublicModuleOutlineSerializer(serializers.ModelSerializer):
    lessons = PublicLessonOutlineSerializer(many=True, read_only=True)
    assignments = serializers.SerializerMethodField()
    quizzes = serializers.SerializerMethodField()

    class Meta:
        model = Module
        fields = ["id", "title", "description", "order", "lessons", "assignments", "quizzes"]
        read_only_fields = fields

    def get_assignments(self, obj):
        return CourseAssignmentSerializer(
            [item for item in obj.assignments.all() if item.status == Status.PUBLISHED], many=True
        ).data

    def get_quizzes(self, obj):
        return CourseQuizSerializer(
            [item for item in obj.quizzes.all() if item.status == Status.PUBLISHED], many=True
        ).data


class PublicCourseInstructorSerializer(serializers.ModelSerializer):
    """Public instructor card for the course page: name, headline, photo, bio
    and headline numbers — never email or other contact details."""

    name = serializers.CharField(source="instructor.name", read_only=True)
    user_id = serializers.IntegerField(source="instructor_id", read_only=True)
    headline = serializers.SerializerMethodField()
    bio = serializers.SerializerMethodField()
    avatar = serializers.SerializerMethodField()
    stats = serializers.SerializerMethodField()
    profile_role = serializers.SerializerMethodField()

    class Meta:
        model = CourseInstructor
        fields = [
            "id",
            "user_id",
            "name",
            "is_lead",
            "headline",
            "bio",
            "avatar",
            "stats",
            "profile_role",
        ]
        read_only_fields = fields

    def get_headline(self, obj):
        extras = getattr(obj.instructor, "instructor_profile", None)
        return extras.headline if extras else ""

    def get_bio(self, obj):
        profile = getattr(obj.instructor, "profile", None)
        return profile.bio if profile else ""

    def get_avatar(self, obj):
        profile = getattr(obj.instructor, "profile", None)
        return build_absolute_image_url(self.context.get("request"), profile.avatar) if profile else None

    def get_stats(self, obj):
        from instructors.services import instructor_stats

        return instructor_stats(obj.instructor)

    def get_profile_role(self, obj):
        from instructors.services import instructor_profile_role

        return instructor_profile_role(obj.instructor)


class PublicCourseDetailSerializer(PublicCourseListSerializer):
    """Public syllabus only; lesson bodies, media, answer keys and user data stay private."""
    modules = PublicModuleOutlineSerializer(many=True, read_only=True)
    instructors = PublicCourseInstructorSerializer(many=True, read_only=True)
    purchase_count = serializers.SerializerMethodField()

    class Meta(PublicCourseListSerializer.Meta):
        fields = PublicCourseListSerializer.Meta.fields + [
            "learning_outcomes",
            "instructors",
            "purchase_count",
            "updated_at",
            "modules",
        ]
        read_only_fields = fields

    def get_purchase_count(self, obj):
        return obj.enrollments.exclude(status=Enrollment.EnrollmentStatus.CANCELLED).count()


class TeacherSerializer(serializers.ModelSerializer):
    class Meta:
        model = UserModel
        fields = ["id", "name", "email"]
        read_only_fields = fields


class CourseInstructorWriteSerializer(serializers.Serializer):
    instructor = serializers.PrimaryKeyRelatedField(
        queryset=UserModel.objects.filter(role=UserModel.Roles.TEACHER)
    )
    is_lead = serializers.BooleanField(default=False)


class CourseWriteSerializer(serializers.ModelSerializer):
    tags = serializers.PrimaryKeyRelatedField(queryset=Tag.objects.all(), many=True, required=False)
    instructors = CourseInstructorWriteSerializer(many=True, required=False)

    class Meta:
        model = Course
        fields = [
            "id",
            "title",
            "code",
            "description",
            "thumbnail",
            "category",
            "status",
            "difficulty",
            "delivery_mode",
            "intro_video_url",
            "intro_video_file",
            "duration_minutes",
            "amount",
            "learning_outcomes",
            "tags",
            "instructors",
        ]
        read_only_fields = ["id"]

    def to_internal_value(self, data):
        if isinstance(data, QueryDict):
            converted = {}
            for key in data:
                values = data.getlist(key)
                converted[key] = values if key == "tags" else values[-1]
            data = converted

        # A multipart form that leaves the upload box empty sends an empty
        # string, which a FileField reads as "that is not a file" rather than
        # as "I sent nothing". Dropping it keeps an edit that only changes the
        # title from clearing a video that was already uploaded.
        if isinstance(data, dict) and data.get("intro_video_file") in ("", None):
            data.pop("intro_video_file", None)

        instructors = data.get("instructors")
        if isinstance(instructors, str):
            try:
                data["instructors"] = json.loads(instructors)
            except ValueError:
                raise serializers.ValidationError({"instructors": "Must be a valid JSON list."})

        outcomes = data.get("learning_outcomes")
        if isinstance(outcomes, str):
            try:
                data["learning_outcomes"] = json.loads(outcomes)
            except ValueError:
                raise serializers.ValidationError({"learning_outcomes": "Must be a valid JSON list."})

        return super().to_internal_value(data)

    def validate_learning_outcomes(self, value):
        if not isinstance(value, list):
            raise serializers.ValidationError("Must be a list of points.")
        outcomes = []
        for item in value:
            if not isinstance(item, str):
                raise serializers.ValidationError("Each point must be text.")
            text = " ".join(item.split())
            if not text:
                continue
            if len(text) > MAX_LEARNING_OUTCOME_LENGTH:
                raise serializers.ValidationError(
                    f"Each point must be at most {MAX_LEARNING_OUTCOME_LENGTH} characters."
                )
            outcomes.append(text)
        if len(outcomes) > MAX_LEARNING_OUTCOMES:
            raise serializers.ValidationError(f"Add at most {MAX_LEARNING_OUTCOMES} points.")
        return outcomes

    def validate_intro_video_file(self, value):
        """The uploaded introduction, judged exactly as a video lesson's file is."""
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
        """Keeps `delivery_mode` and the introductory video telling one story.

        Every value is read from the instance when a PATCH leaves it out, so a
        partial update that touches only `status` is judged against what the
        course actually is rather than against an empty payload.

        The video may arrive two ways — a link (`intro_video_url`) or an
        upload (`intro_video_file`) — and a course carries **one**
        introduction, so the rules are those a video lesson already follows
        (`lessons.LessonWriteSerializer`): one request may not send both, and
        whichever one a request does supply replaces the other rather than
        sitting beside it. Left alone, a link saved over an earlier upload
        would never play — the player prefers the file — and an admin would be
        looking at a video they thought they had replaced.

        All three course types may carry that introduction — it is what the
        types are told apart by, not something only two of them have — so
        changing the type never discards a video that was already saved, and
        the "one of the two" rule above is the same whichever type a course is.
        What the type still decides is whether the video is *required*: a
        TEACHER_LED course *is* its teacher video, so a published one without it
        tells students to watch something that is not there. Drafts are left
        alone so a course can be created before the video exists, and the other
        two types never require one — a self-paced or read-and-watch course
        whose author has nothing to introduce it with publishes without it.
        """

        def current(field, default=None):
            if field in attrs:
                return attrs[field]
            return getattr(self.instance, field, default)

        delivery_mode = current("delivery_mode", Course.DeliveryMode.SELF_PACED)
        status = current("status", Status.DRAFT)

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

        if (
            delivery_mode == Course.DeliveryMode.TEACHER_LED
            and status == Status.PUBLISHED
            and not intro_video_url
            and not intro_video_file
        ):
            raise serializers.ValidationError(
                {
                    "intro_video_url": (
                        "A teacher-led course needs its teacher video before it can "
                        "be published. Add the video, or save the course as a draft."
                    )
                }
            )

        attrs["intro_video_url"] = intro_video_url
        attrs["intro_video_file"] = intro_video_file or None
        return attrs

    def validate_title(self, value):
        queryset = Course.objects.filter(title__iexact=value)
        if self.instance:
            queryset = queryset.exclude(pk=self.instance.pk)
        if queryset.exists():
            raise serializers.ValidationError("A course with this title already exists.")
        return value

    def validate_code(self, value):
        code = str(value or "").strip().upper()
        if not code:
            raise serializers.ValidationError("Course code is required.")
        if len(code) > 50:
            raise serializers.ValidationError("Course code must be at most 50 characters.")
        queryset = Course.objects.filter(code__iexact=code)
        if self.instance:
            queryset = queryset.exclude(pk=self.instance.pk)
        if queryset.exists():
            raise serializers.ValidationError("A course with this code already exists.")
        return code

    def validate_amount(self, value):
        if value < 0:
            raise serializers.ValidationError("Amount must be a positive number.")
        return value

    def create(self, validated_data):
        tags = validated_data.pop("tags", [])
        instructors = validated_data.pop("instructors", [])

        course = Course.objects.create(**validated_data)
        course.tags.set(tags)
        for entry in instructors:
            CourseInstructor.objects.create(course=course, **entry)

        request = self.context.get("request")
        if request and request.user.is_authenticated and request.user.is_teacher:
            if not CourseInstructor.objects.filter(course=course, instructor=request.user).exists():
                CourseInstructor.objects.create(course=course, instructor=request.user, is_lead=True)

        return course

    def update(self, instance, validated_data):
        tags = validated_data.pop("tags", None)
        instructors = validated_data.pop("instructors", None)

        for attr, value in validated_data.items():
            setattr(instance, attr, value)
        instance.save()

        if tags is not None:
            instance.tags.set(tags)

        if instructors is not None:
            instance.instructors.all().delete()
            for entry in instructors:
                CourseInstructor.objects.create(course=instance, **entry)

        return instance

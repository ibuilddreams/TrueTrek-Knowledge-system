from django.conf import settings
from django.contrib.auth import get_user_model
from django.utils import timezone
from rest_framework import serializers

from common.urls import apply_https_urls

from .models import TeacherCredential, TeacherOnboarding, TeachingPlatform
from .services import (
    MAX_BIO_LENGTH,
    MAX_EXPERTISE_ITEMS,
    MAX_EXPERTISE_LENGTH,
    MAX_TEACHING_STATEMENT_LENGTH,
    missing_requirements,
    verification_video_url,
)
from .validators import validate_credential_document, validate_verification_video

UserModel = get_user_model()

#: The oldest year a qualification could sensibly carry, and how far into the
#: future one may be dated (a degree awarded this coming summer is ordinary).
MIN_CREDENTIAL_YEAR = 1950


def _absolute_url(file_field, request):
    if not file_field:
        return None
    return request.build_absolute_uri(file_field.url) if request else file_field.url


class OnboardingUserSerializer(serializers.ModelSerializer):
    class Meta:
        model = UserModel
        fields = ["id", "name", "email"]
        read_only_fields = fields


# --------------------------------------------------------------------------
# Where they teach now
# --------------------------------------------------------------------------

class TeachingPlatformSerializer(serializers.ModelSerializer):
    platform_display = serializers.CharField(source="get_platform_display", read_only=True)
    display_name = serializers.CharField(read_only=True)
    is_online = serializers.BooleanField(read_only=True)

    class Meta:
        model = TeachingPlatform
        fields = [
            "id",
            "platform",
            "platform_display",
            "display_name",
            "organization",
            "profile_url",
            "role",
            "learners_taught",
            "is_current",
            "is_online",
            "created_at",
        ]
        read_only_fields = fields


class TeachingPlatformWriteSerializer(serializers.ModelSerializer):
    """Adding or editing one place the applicant teaches.

    The two rules here are the ones that make the entry worth having. An
    **online** platform must carry a profile link, because the link is the
    only part of an application a reviewer can check against something the
    applicant does not control. Anywhere **offline** usually has no profile
    page, so the organisation is what is required there instead.

    `validate` reads through to the instance for both, since a PATCH may send
    only `is_current` and the rule still has to be judged on the whole row.
    """

    class Meta:
        model = TeachingPlatform
        fields = [
            "platform",
            "organization",
            "profile_url",
            "role",
            "learners_taught",
            "is_current",
        ]
        extra_kwargs = {
            "organization": {"required": False, "allow_blank": True},
            "profile_url": {"required": False, "allow_blank": True},
            "role": {"required": False, "allow_blank": True},
            "learners_taught": {"required": False, "allow_null": True},
        }

    def _resolve(self, attrs, field):
        if field in attrs:
            value = attrs[field]
        else:
            value = getattr(self.instance, field, "")
        return (value or "").strip() if isinstance(value, str) or value is None else value

    def to_internal_value(self, data):
        # Before URLField runs: a paste without `https://` is completed rather
        # than refused. Same rule as `frontend/src/lib/urls.js`.
        data = apply_https_urls(data, ("profile_url",))
        return super().to_internal_value(data)

    def validate_learners_taught(self, value):
        if value is not None and value > 10_000_000:
            raise serializers.ValidationError("Enter a realistic number of learners.")
        return value

    def validate(self, attrs):
        platform = attrs.get("platform", getattr(self.instance, "platform", None))
        organization = self._resolve(attrs, "organization")
        profile_url = self._resolve(attrs, "profile_url")

        if platform in TeachingPlatform.ONLINE_PLATFORMS:
            if not profile_url:
                raise serializers.ValidationError(
                    {
                        "profile_url": (
                            "Paste the link to your profile there — opening it is how "
                            "a reviewer checks you teach where you say you do."
                        )
                    }
                )
            if platform == TeachingPlatform.Platform.ONLINE_OTHER and not organization:
                raise serializers.ValidationError(
                    {"organization": "Name the platform you teach on."}
                )
        elif not organization:
            raise serializers.ValidationError(
                {"organization": "Name the school, college or service you teach at."}
            )

        attrs["organization"] = organization
        attrs["profile_url"] = profile_url
        attrs["role"] = self._resolve(attrs, "role")

        onboarding = self.context.get("onboarding") or getattr(self.instance, "onboarding", None)
        if onboarding is not None:
            # A double-tapped Add button, or the same profile entered twice,
            # is a reviewer reading one thing as two.
            siblings = onboarding.teaching_platforms.filter(platform=platform)
            if self.instance is not None:
                siblings = siblings.exclude(pk=self.instance.pk)
            siblings = (
                siblings.filter(profile_url__iexact=profile_url)
                if profile_url
                else siblings.filter(organization__iexact=organization)
            )
            if siblings.exists():
                raise serializers.ValidationError("You have already added that one.")

        return attrs

    def to_representation(self, instance):
        return TeachingPlatformSerializer(instance, context=self.context).data


# --------------------------------------------------------------------------
# Documents
# --------------------------------------------------------------------------

class TeacherCredentialSerializer(serializers.ModelSerializer):
    credential_type_display = serializers.CharField(
        source="get_credential_type_display", read_only=True
    )
    document_url = serializers.SerializerMethodField()

    class Meta:
        model = TeacherCredential
        fields = [
            "id",
            "credential_type",
            "credential_type_display",
            "title",
            "institution",
            "year_awarded",
            "document_url",
            "original_name",
            "file_size",
            "created_at",
        ]
        read_only_fields = fields

    def get_document_url(self, obj):
        return _absolute_url(obj.document, self.context.get("request"))


class TeacherCredentialCreateSerializer(serializers.ModelSerializer):
    # Optional on PATCH so an applicant can fix the title/type without
    # re-uploading; still required on create via `validate` below.
    document = serializers.FileField(
        validators=[validate_credential_document], required=False, allow_null=True
    )

    class Meta:
        model = TeacherCredential
        fields = ["credential_type", "title", "institution", "year_awarded", "document"]

    def to_internal_value(self, data):
        # Multipart sends blank year as "" which IntegerField refuses before
        # validate_year_awarded can turn it into None.
        if hasattr(data, "copy"):
            data = data.copy()
        else:
            data = dict(data)
        if data.get("year_awarded") in ("", None):
            data["year_awarded"] = None
        return super().to_internal_value(data)

    def validate_title(self, value):
        value = value.strip()
        if not value:
            raise serializers.ValidationError("A title is required.")
        return value

    def validate_year_awarded(self, value):
        if value is None:
            return None
        latest = timezone.now().year + 1
        if not MIN_CREDENTIAL_YEAR <= value <= latest:
            raise serializers.ValidationError(
                f"Enter a year between {MIN_CREDENTIAL_YEAR} and {latest}."
            )
        return value

    def validate(self, attrs):
        if self.instance is None and not attrs.get("document"):
            raise serializers.ValidationError({"document": "Choose a file to upload."})
        return attrs

    def create(self, validated_data):
        document = validated_data["document"]
        return TeacherCredential.objects.create(
            original_name=document.name[:255],
            file_size=document.size,
            **validated_data,
        )

    def update(self, instance, validated_data):
        document = validated_data.pop("document", None)
        if document is not None:
            if instance.document:
                instance.document.delete(save=False)
            instance.document = document
            instance.original_name = document.name[:255]
            instance.file_size = document.size
        for field, value in validated_data.items():
            setattr(instance, field, value)
        instance.save()
        return instance

    def to_representation(self, instance):
        return TeacherCredentialSerializer(instance, context=self.context).data


# --------------------------------------------------------------------------
# The application
# --------------------------------------------------------------------------

class TeacherOnboardingSerializer(serializers.ModelSerializer):
    """The one read shape, used by the teacher's own screen and by the admin
    review modal alike — following `teacher_requests`, where a single read
    serializer backs both sides so the two can't drift."""

    teacher = OnboardingUserSerializer(source="user", read_only=True)
    reviewed_by = OnboardingUserSerializer(read_only=True)
    status_display = serializers.CharField(source="get_status_display", read_only=True)
    highest_qualification_display = serializers.CharField(
        source="get_highest_qualification_display", read_only=True
    )
    teaching_platforms = TeachingPlatformSerializer(many=True, read_only=True)
    credentials = TeacherCredentialSerializer(many=True, read_only=True)
    has_qualifying_document = serializers.SerializerMethodField()
    verification_video_url = serializers.SerializerMethodField()
    missing_requirements = serializers.SerializerMethodField()
    is_complete = serializers.SerializerMethodField()
    can_edit = serializers.BooleanField(source="is_editable", read_only=True)
    # The applicant's own screen offers a fresh confirmation link beside this,
    # and the reviewer reads it as a fifth piece of evidence: an address
    # nobody has proved is where the decision on this application would be
    # sent. It lives on the user, not the application, which is why it is
    # sourced rather than a field.
    email_verified = serializers.BooleanField(source="user.is_verified", read_only=True)
    # Whether an unconfirmed address actually *blocks* this application, which
    # is `settings.EMAIL_VERIFICATION_REQUIRED` and is off by default. Sent
    # rather than assumed in the browser so the review step's "confirm your
    # address" panel appears exactly when `missing_requirements` asked for it
    # — the rule that screen is built on is that it can never tell somebody
    # they are blocked by something the server is not asking for.
    email_verification_required = serializers.SerializerMethodField()

    class Meta:
        model = TeacherOnboarding
        fields = [
            "id",
            "teacher",
            "status",
            "status_display",
            "step",
            "headline",
            "bio",
            "country",
            "state",
            "highest_qualification",
            "highest_qualification_display",
            "years_of_experience",
            "linkedin_url",
            "portfolio_url",
            "public_video_url",
            "expertise",
            "teaching_statement",
            "teaching_platforms",
            "credentials",
            "has_qualifying_document",
            "verification_code",
            "verification_video_url",
            "verification_video_name",
            "verification_video_size",
            "identity_declaration_accepted",
            "identity_declaration_accepted_at",
            "email_verified",
            "email_verification_required",
            "submitted_at",
            "reviewed_at",
            "reviewed_by",
            "review_notes",
            "can_edit",
            "is_complete",
            "missing_requirements",
            "created_at",
            "updated_at",
        ]
        read_only_fields = fields

    def get_has_qualifying_document(self, obj):
        # Any uploaded document counts for now — same bar as
        # `missing_requirements`. Prefetched list, no extra query.
        return any(True for _ in obj.credentials.all())

    def get_verification_video_url(self, obj):
        return verification_video_url(obj, self.context.get("request"))

    def get_email_verification_required(self, obj):
        return settings.EMAIL_VERIFICATION_REQUIRED

    def get_missing_requirements(self, obj):
        return missing_requirements(obj)

    def get_is_complete(self, obj):
        return not missing_requirements(obj)


class TeacherOnboardingUpdateSerializer(serializers.ModelSerializer):
    """The teacher's own draft save. Every field is optional, because the
    wizard saves one step at a time and a half-filled application is the
    normal state right up until it is submitted."""

    verification_video = serializers.FileField(
        required=False, allow_null=True, validators=[validate_verification_video]
    )
    # Clearing an upload is a different intent from leaving it alone, and a
    # multipart PATCH has no way to say "null" for a file — hence a flag.
    remove_verification_video = serializers.BooleanField(required=False, write_only=True)
    identity_declaration_accepted = serializers.BooleanField(required=False)

    class Meta:
        model = TeacherOnboarding
        fields = [
            "step",
            "headline",
            "bio",
            "country",
            "state",
            "highest_qualification",
            "years_of_experience",
            "linkedin_url",
            "portfolio_url",
            "public_video_url",
            "expertise",
            "teaching_statement",
            "verification_video",
            "remove_verification_video",
            "identity_declaration_accepted",
        ]
        extra_kwargs = {
            "headline": {"required": False, "allow_blank": True},
            "bio": {"required": False, "allow_blank": True},
            "country": {"required": False, "allow_blank": True},
            "state": {"required": False, "allow_blank": True},
            "highest_qualification": {"required": False, "allow_blank": True},
            "linkedin_url": {"required": False, "allow_blank": True},
            "portfolio_url": {"required": False, "allow_blank": True},
            "public_video_url": {"required": False, "allow_blank": True},
            "teaching_statement": {"required": False, "allow_blank": True},
        }

    def to_internal_value(self, data):
        # Before URLField runs: a paste without `https://` is completed rather
        # than refused. Same rule as `frontend/src/lib/urls.js`.
        data = apply_https_urls(
            data, ("linkedin_url", "portfolio_url", "public_video_url")
        )
        return super().to_internal_value(data)

    def validate_state(self, value):
        """The USPS code, in the one case it is written in.

        Not checked against a list of the fifty, deliberately: the list the
        browser offers lives in `frontend/src/data/usStates.js` beside the
        country it belongs to, and a second copy here is the kind of pair that
        drifts — a column two characters wide already refuses everything a
        state is not. Upper-casing is what stops "ga" and "GA" reading as two
        different places in a reviewer's queue. The rule
        `student_onboarding` already follows, so the three queues sort the
        same way.
        """
        return (value or "").strip().upper()

    def validate_country(self, value):
        return (value or "").strip()

    def validate_bio(self, value):
        return (value or "").strip()[:MAX_BIO_LENGTH]

    def validate_teaching_statement(self, value):
        return (value or "").strip()[:MAX_TEACHING_STATEMENT_LENGTH]

    def validate_years_of_experience(self, value):
        if value is not None and value > 70:
            raise serializers.ValidationError("Enter a realistic number of years.")
        return value

    def validate_expertise(self, value):
        if not isinstance(value, list):
            raise serializers.ValidationError("Expertise must be a list of subjects.")

        cleaned = []
        seen = set()
        for item in value:
            if not isinstance(item, str):
                raise serializers.ValidationError("Each subject must be text.")
            subject = " ".join(item.split())[:MAX_EXPERTISE_LENGTH]
            if not subject or subject.lower() in seen:
                continue
            seen.add(subject.lower())
            cleaned.append(subject)

        if len(cleaned) > MAX_EXPERTISE_ITEMS:
            raise serializers.ValidationError(
                f"Add up to {MAX_EXPERTISE_ITEMS} subjects."
            )
        return cleaned

    def update(self, instance, validated_data):
        remove_video = validated_data.pop("remove_verification_video", False)
        new_video = validated_data.pop("verification_video", None)
        declaration = validated_data.pop("identity_declaration_accepted", None)

        for field, value in validated_data.items():
            setattr(instance, field, value)

        if remove_video and instance.verification_video:
            instance.verification_video.delete(save=False)
            instance.verification_video = None
            instance.verification_video_name = ""
            instance.verification_video_size = None
        if new_video is not None:
            if instance.verification_video:
                # One verification video per application — replacing it should
                # not leave the old file orphaned in MEDIA_ROOT forever.
                instance.verification_video.delete(save=False)
            instance.verification_video = new_video
            instance.verification_video_name = new_video.name[:255]
            instance.verification_video_size = new_video.size

        if declaration is not None and declaration != instance.identity_declaration_accepted:
            # Stamped only when it actually changes, so re-saving the step
            # doesn't keep moving the moment the applicant signed.
            instance.identity_declaration_accepted = declaration
            instance.identity_declaration_accepted_at = timezone.now() if declaration else None

        instance.save()
        return instance

    def to_representation(self, instance):
        return TeacherOnboardingSerializer(instance, context=self.context).data


class TeacherOnboardingReviewSerializer(serializers.ModelSerializer):
    """The admin's decision. `review_notes` is what the teacher reads, so it
    is required for every decision that asks something of them."""

    REVIEWABLE_STATUSES = [
        TeacherOnboarding.ApplicationStatus.UNDER_REVIEW,
        TeacherOnboarding.ApplicationStatus.CHANGES_REQUESTED,
        TeacherOnboarding.ApplicationStatus.APPROVED,
        TeacherOnboarding.ApplicationStatus.REJECTED,
    ]

    NOTES_REQUIRED_FOR = {
        TeacherOnboarding.ApplicationStatus.CHANGES_REQUESTED,
        TeacherOnboarding.ApplicationStatus.REJECTED,
    }

    status = serializers.ChoiceField(
        choices=[(value, value.label) for value in REVIEWABLE_STATUSES]
    )
    review_notes = serializers.CharField(
        required=False, allow_blank=True, max_length=4000
    )

    class Meta:
        model = TeacherOnboarding
        fields = ["status", "review_notes"]

    def validate(self, attrs):
        instance = self.instance

        if instance.status == TeacherOnboarding.ApplicationStatus.DRAFT:
            raise serializers.ValidationError(
                "This application hasn't been submitted yet, so there is nothing to review."
            )
        if instance.status == TeacherOnboarding.ApplicationStatus.APPROVED:
            # Terminal on purpose: by now the teacher may have authored
            # courses and been assigned students, and un-approving them here
            # would strip that access from under live classes. Suspending the
            # account (Admin -> Teachers) is the deliberate way to do that.
            raise serializers.ValidationError(
                "This application has already been approved and can no longer be changed."
            )

        notes = (attrs.get("review_notes") or "").strip()
        if attrs["status"] in self.NOTES_REQUIRED_FOR and not notes:
            raise serializers.ValidationError(
                {
                    "review_notes": "Explain your decision — the teacher reads this note.",
                }
            )
        attrs["review_notes"] = notes
        return attrs

    def to_representation(self, instance):
        return TeacherOnboardingSerializer(instance, context=self.context).data


class AdminTeacherOnboardingListSerializer(serializers.ModelSerializer):
    """Flattened row for the admin queue table — the same shape decision
    `quests.AdminQuestSubmissionsView` made, because this backs a table and a
    table reads columns, not nested objects.

    The three evidence flags are here rather than left to the modal because
    they are what the queue is triaging on: an application with no video or
    no qualifying document is one a reviewer can set aside without opening.
    """

    teacher_name = serializers.CharField(source="user.name", read_only=True)
    teacher_email = serializers.EmailField(source="user.email", read_only=True)
    status_display = serializers.CharField(source="get_status_display", read_only=True)
    credentials_count = serializers.IntegerField(read_only=True)
    teaching_platforms_count = serializers.IntegerField(read_only=True)
    has_verification_video = serializers.SerializerMethodField()
    reviewed_by_name = serializers.CharField(
        source="reviewed_by.name", read_only=True, default=None
    )

    class Meta:
        model = TeacherOnboarding
        fields = [
            "id",
            "teacher_name",
            "teacher_email",
            "headline",
            "status",
            "status_display",
            "years_of_experience",
            "credentials_count",
            "teaching_platforms_count",
            "has_verification_video",
            "identity_declaration_accepted",
            "submitted_at",
            "reviewed_at",
            "reviewed_by_name",
            "updated_at",
        ]
        read_only_fields = fields

    def get_has_verification_video(self, obj):
        return bool(obj.verification_video)

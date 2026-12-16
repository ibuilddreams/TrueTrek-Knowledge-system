from django.conf import settings
from django.contrib.auth import get_user_model
from django.utils import timezone
from rest_framework import serializers

from common.urls import apply_https_urls

from .categories import ADVISORY_CATEGORIES, is_valid_category
from .models import AdvisorCredential, AdvisorOnboarding, AdvisorPractice
from .services import (
    MAX_ADVISORY_STATEMENT_LENGTH,
    MAX_BIO_LENGTH,
    MAX_EXPERTISE_ITEMS,
    MAX_EXPERTISE_LENGTH,
    missing_requirements,
    verification_video_url,
)
from .validators import validate_credential_document, validate_verification_video

UserModel = get_user_model()

#: The oldest year a qualification or a job could sensibly carry, and how far
#: into the future one may be dated (a licence awarded this coming summer is
#: ordinary). Shared by the credential's `year_awarded` and the practice's
#: `started_year`, because they are the same kind of answer.
MIN_CREDENTIAL_YEAR = 1950


def _absolute_url(file_field, request):
    if not file_field:
        return None
    try:
        url = file_field.url
    except (ValueError, OSError):
        return None
    return request.build_absolute_uri(url) if request else url


class AdvisorOnboardingUserSerializer(serializers.ModelSerializer):
    """Who the application belongs to, and who reviewed it.

    Named for this app rather than `OnboardingUserSerializer`, even though it
    is field-for-field `teacher_onboarding`'s: drf-spectacular derives an
    OpenAPI component name from the class name, so two serializers called the
    same thing in two apps collide into one component and the generated schema
    silently describes one of them wrongly. `manage.py spectacular` says so
    out loud, which is how this was caught.
    """

    class Meta:
        model = UserModel
        fields = ["id", "name", "email"]
        read_only_fields = fields


# --------------------------------------------------------------------------
# Where they practise now
# --------------------------------------------------------------------------

class AdvisorPracticeSerializer(serializers.ModelSerializer):
    practice_type_display = serializers.CharField(
        source="get_practice_type_display", read_only=True
    )
    display_name = serializers.CharField(read_only=True)
    is_registered = serializers.BooleanField(read_only=True)

    class Meta:
        model = AdvisorPractice
        fields = [
            "id",
            "practice_type",
            "practice_type_display",
            "display_name",
            "organization",
            "role",
            "profile_url",
            "registration_number",
            "regulator",
            "started_year",
            "is_current",
            "is_registered",
            "created_at",
        ]
        read_only_fields = fields


class AdvisorPracticeWriteSerializer(serializers.ModelSerializer):
    """Adding or editing one place the applicant practises.

    One rule here is what makes the entry worth having: **it must be
    checkable**. A row carries either a `profile_url` a reviewer can open or a
    `registration_number` they can look up, because that is the only part of
    an application a reviewer can judge against something the applicant does
    not control. Which of the two is natural differs by profession — a lawyer
    or an accountant is on a public register and may have no page of their
    own, a founder or a coach has the page and no register — so demanding one
    *particular* kind would refuse a whole profession for the wrong reason,
    and demanding neither would make the section decorative.

    A registration number is asked to carry its `regulator` as well, since a
    number nobody can say who issued is not lookupable either.

    `validate` reads through to the instance throughout, since a PATCH may
    send only `is_current` and the rule still has to be judged on the whole
    row.
    """

    class Meta:
        model = AdvisorPractice
        fields = [
            "practice_type",
            "organization",
            "role",
            "profile_url",
            "registration_number",
            "regulator",
            "started_year",
            "is_current",
        ]
        extra_kwargs = {
            "profile_url": {"required": False, "allow_blank": True},
            "registration_number": {"required": False, "allow_blank": True},
            "regulator": {"required": False, "allow_blank": True},
            "started_year": {"required": False, "allow_null": True},
        }

    def to_internal_value(self, data):
        # Before URLField runs: a paste without `https://` is completed rather
        # than refused. Same rule as `frontend/src/lib/urls.js`.
        data = apply_https_urls(data, ("profile_url",))
        return super().to_internal_value(data)

    def _resolve(self, attrs, field):
        value = attrs[field] if field in attrs else getattr(self.instance, field, "")
        return (value or "").strip() if isinstance(value, (str, type(None))) else value

    def validate_started_year(self, value):
        if value is None:
            return value
        latest = timezone.now().year
        if not MIN_CREDENTIAL_YEAR <= value <= latest:
            raise serializers.ValidationError(
                f"Enter a year between {MIN_CREDENTIAL_YEAR} and {latest}."
            )
        return value

    def validate(self, attrs):
        practice_type = attrs.get(
            "practice_type", getattr(self.instance, "practice_type", None)
        )
        organization = self._resolve(attrs, "organization")
        role = self._resolve(attrs, "role")
        profile_url = self._resolve(attrs, "profile_url")
        registration_number = self._resolve(attrs, "registration_number")
        regulator = self._resolve(attrs, "regulator")

        if not organization:
            raise serializers.ValidationError(
                {"organization": "Name the firm, company or practice."}
            )
        if not role:
            raise serializers.ValidationError(
                {"role": "Say what you do there — your title or your role."}
            )

        if not profile_url and not registration_number:
            raise serializers.ValidationError(
                {
                    "profile_url": (
                        "Add a link a reviewer can open, or the registration number "
                        "they can look you up by. One of the two is needed — it is "
                        "how we check this against something you don't control."
                    )
                }
            )
        if registration_number and not regulator:
            raise serializers.ValidationError(
                {
                    "regulator": (
                        "Name the body that issued that number, so it can be looked up."
                    )
                }
            )

        attrs["organization"] = organization
        attrs["role"] = role
        attrs["profile_url"] = profile_url
        attrs["registration_number"] = registration_number
        attrs["regulator"] = regulator

        onboarding = self.context.get("onboarding") or getattr(self.instance, "onboarding", None)
        if onboarding is not None:
            # A double-tapped Add button, or the same firm entered twice, is a
            # reviewer reading one thing as two.
            siblings = onboarding.practices.filter(organization__iexact=organization)
            if self.instance is not None:
                siblings = siblings.exclude(pk=self.instance.pk)
            if siblings.filter(role__iexact=role).exists():
                raise serializers.ValidationError("You have already added that one.")

        return attrs

    def to_representation(self, instance):
        return AdvisorPracticeSerializer(instance, context=self.context).data


# --------------------------------------------------------------------------
# Documents
# --------------------------------------------------------------------------

class AdvisorCredentialSerializer(serializers.ModelSerializer):
    credential_type_display = serializers.CharField(
        source="get_credential_type_display", read_only=True
    )
    document_url = serializers.SerializerMethodField()

    class Meta:
        model = AdvisorCredential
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


class AdvisorCredentialCreateSerializer(serializers.ModelSerializer):
    # Optional on PATCH so an applicant can fix the title/type without
    # re-uploading; still required on create via `validate` below.
    document = serializers.FileField(
        validators=[validate_credential_document], required=False, allow_null=True
    )

    class Meta:
        model = AdvisorCredential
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
        return AdvisorCredential.objects.create(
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
        return AdvisorCredentialSerializer(instance, context=self.context).data


# --------------------------------------------------------------------------
# The application
# --------------------------------------------------------------------------

class AdvisorOnboardingSerializer(serializers.ModelSerializer):
    """The one read shape, used by the applicant's own screen and by the admin
    review modal alike — following `teacher_onboarding`, where a single read
    serializer backs both sides so the two can't drift."""

    advisor = AdvisorOnboardingUserSerializer(source="user", read_only=True)
    reviewed_by = AdvisorOnboardingUserSerializer(read_only=True)
    status_display = serializers.CharField(source="get_status_display", read_only=True)
    # Where the application came from, as a sentence a reviewer reads rather
    # than a flag. "Already teaching here" is a fact about the applicant worth
    # knowing — there is a history on this platform to look at — and never a
    # reason to check them less closely: an advisor meets a young person
    # alone, which a teacher's own approval says nothing about.
    origin_display = serializers.CharField(source="get_origin_display", read_only=True)
    highest_qualification_display = serializers.CharField(
        source="get_highest_qualification_display", read_only=True
    )
    availability_display = serializers.CharField(
        source="get_availability_display", read_only=True
    )
    practices = AdvisorPracticeSerializer(many=True, read_only=True)
    credentials = AdvisorCredentialSerializer(many=True, read_only=True)
    has_qualifying_document = serializers.SerializerMethodField()
    verification_video_url = serializers.SerializerMethodField()
    missing_requirements = serializers.SerializerMethodField()
    is_complete = serializers.SerializerMethodField()
    can_edit = serializers.BooleanField(source="is_editable", read_only=True)
    # Lives on the user, not the application, which is why it is sourced
    # rather than a field. Read by the reviewer as one more fact about the
    # address every message on this application is delivered to.
    email_verified = serializers.BooleanField(source="user.is_verified", read_only=True)
    # Whether an unconfirmed address actually *blocks* this application,
    # which is `settings.EMAIL_VERIFICATION_REQUIRED`. Sent rather than
    # assumed in the browser so the review step's "confirm your address"
    # panel appears exactly when `missing_requirements` asked for it — the
    # rule that screen is built on is that it can never tell somebody they
    # are blocked by something the server is not asking for.
    email_verification_required = serializers.SerializerMethodField()

    class Meta:
        model = AdvisorOnboarding
        fields = [
            "id",
            "advisor",
            "status",
            "status_display",
            "origin",
            "origin_display",
            "step",
            "headline",
            "bio",
            "current_role",
            "current_organization",
            "country",
            "state",
            "highest_qualification",
            "highest_qualification_display",
            "years_of_experience",
            "linkedin_url",
            "portfolio_url",
            "public_video_url",
            "advisory_category",
            "expertise",
            "advisory_statement",
            "availability",
            "availability_display",
            "practices",
            "credentials",
            "has_qualifying_document",
            "verification_code",
            "verification_video_url",
            "verification_video_name",
            "verification_video_size",
            "identity_declaration_accepted",
            "identity_declaration_accepted_at",
            "safeguarding_declaration_accepted",
            "safeguarding_declaration_accepted_at",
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


class AdvisorOnboardingUpdateSerializer(serializers.ModelSerializer):
    """The applicant's own draft save. Every field is optional, because the
    wizard saves one step at a time and a half-filled application is the
    normal state right up until it is submitted."""

    verification_video = serializers.FileField(
        required=False, allow_null=True, validators=[validate_verification_video]
    )
    # Clearing an upload is a different intent from leaving it alone, and a
    # multipart PATCH has no way to say "null" for a file — hence a flag.
    remove_verification_video = serializers.BooleanField(required=False, write_only=True)
    identity_declaration_accepted = serializers.BooleanField(required=False)
    safeguarding_declaration_accepted = serializers.BooleanField(required=False)

    class Meta:
        model = AdvisorOnboarding
        fields = [
            "step",
            "headline",
            "bio",
            "current_role",
            "current_organization",
            "country",
            "state",
            "highest_qualification",
            "years_of_experience",
            "linkedin_url",
            "portfolio_url",
            "public_video_url",
            "advisory_category",
            "expertise",
            "advisory_statement",
            "availability",
            "verification_video",
            "remove_verification_video",
            "identity_declaration_accepted",
            "safeguarding_declaration_accepted",
        ]
        extra_kwargs = {
            "headline": {"required": False, "allow_blank": True},
            "bio": {"required": False, "allow_blank": True},
            "current_role": {"required": False, "allow_blank": True},
            "current_organization": {"required": False, "allow_blank": True},
            "country": {"required": False, "allow_blank": True},
            "state": {"required": False, "allow_blank": True},
            "highest_qualification": {"required": False, "allow_blank": True},
            "linkedin_url": {"required": False, "allow_blank": True},
            "portfolio_url": {"required": False, "allow_blank": True},
            "public_video_url": {"required": False, "allow_blank": True},
            "advisory_category": {"required": False, "allow_blank": True},
            "advisory_statement": {"required": False, "allow_blank": True},
            "availability": {"required": False, "allow_blank": True},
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

    def validate_advisory_statement(self, value):
        return (value or "").strip()[:MAX_ADVISORY_STATEMENT_LENGTH]

    def validate_advisory_category(self, value):
        """The speciality, checked against the live council roster.

        Validated here rather than by model `choices` so a roster edit does
        not demand a migration of this app — see `categories.py`. A blank
        value is the draft's own normal state and is left alone.
        """
        value = value.strip()
        if value and not is_valid_category(value):
            raise serializers.ValidationError(
                "Choose one of the advisory specialities: "
                + ", ".join(ADVISORY_CATEGORIES)
            )
        return value

    def validate_years_of_experience(self, value):
        if value is not None and value > 70:
            raise serializers.ValidationError("Enter a realistic number of years.")
        return value

    def validate_expertise(self, value):
        if not isinstance(value, list):
            raise serializers.ValidationError("Expertise must be a list of topics.")

        cleaned = []
        seen = set()
        for item in value:
            if not isinstance(item, str):
                raise serializers.ValidationError("Each topic must be text.")
            topic = " ".join(item.split())[:MAX_EXPERTISE_LENGTH]
            if not topic or topic.lower() in seen:
                continue
            seen.add(topic.lower())
            cleaned.append(topic)

        if len(cleaned) > MAX_EXPERTISE_ITEMS:
            raise serializers.ValidationError(f"Add up to {MAX_EXPERTISE_ITEMS} topics.")
        return cleaned

    def update(self, instance, validated_data):
        remove_video = validated_data.pop("remove_verification_video", False)
        new_video = validated_data.pop("verification_video", None)
        declarations = {
            field: validated_data.pop(field)
            for field in (
                "identity_declaration_accepted",
                "safeguarding_declaration_accepted",
            )
            if field in validated_data
        }

        for field, value in validated_data.items():
            setattr(instance, field, value)

        if remove_video and instance.verification_video:
            try:
                instance.verification_video.delete(save=False)
            except (OSError, ValueError):
                pass
            instance.verification_video = None
            instance.verification_video_name = ""
            instance.verification_video_size = None
        if new_video is not None:
            if instance.verification_video:
                # One verification video per application — replacing it should
                # not leave the old file orphaned in MEDIA_ROOT forever.
                try:
                    instance.verification_video.delete(save=False)
                except (OSError, ValueError):
                    pass
            instance.verification_video = new_video
            instance.verification_video_name = new_video.name[:255]
            instance.verification_video_size = new_video.size

        for field, accepted in declarations.items():
            if accepted == getattr(instance, field):
                # Stamped only when it actually changes, so re-saving the step
                # doesn't keep moving the moment the applicant signed.
                continue
            setattr(instance, field, accepted)
            setattr(instance, f"{field}_at", timezone.now() if accepted else None)

        instance.save()
        return instance

    def to_representation(self, instance):
        return AdvisorOnboardingSerializer(instance, context=self.context).data


class AdvisorOnboardingReviewSerializer(serializers.ModelSerializer):
    """The admin's decision. `review_notes` is what the applicant reads, so it
    is required for every decision that asks something of them."""

    REVIEWABLE_STATUSES = [
        AdvisorOnboarding.ApplicationStatus.UNDER_REVIEW,
        AdvisorOnboarding.ApplicationStatus.CHANGES_REQUESTED,
        AdvisorOnboarding.ApplicationStatus.APPROVED,
        AdvisorOnboarding.ApplicationStatus.REJECTED,
    ]

    NOTES_REQUIRED_FOR = {
        AdvisorOnboarding.ApplicationStatus.CHANGES_REQUESTED,
        AdvisorOnboarding.ApplicationStatus.REJECTED,
    }

    status = serializers.ChoiceField(
        choices=[(value, value.label) for value in REVIEWABLE_STATUSES]
    )
    review_notes = serializers.CharField(
        required=False, allow_blank=True, max_length=4000
    )

    class Meta:
        model = AdvisorOnboarding
        fields = ["status", "review_notes"]

    def validate(self, attrs):
        instance = self.instance

        if instance.status == AdvisorOnboarding.ApplicationStatus.DRAFT:
            raise serializers.ValidationError(
                "This application hasn't been submitted yet, so there is nothing to review."
            )
        if instance.status == AdvisorOnboarding.ApplicationStatus.APPROVED:
            # Terminal on purpose, as approval is on the teacher application:
            # by now the advisor is on the roster and students may have booked
            # meetings with them, and un-approving here would strip that out
            # from under a live calendar. Withdrawing an advisor is clearing
            # `is_advisor` in Admin → Teachers, or suspending the account.
            raise serializers.ValidationError(
                "This application has already been approved and can no longer be changed."
            )

        notes = (attrs.get("review_notes") or "").strip()
        if attrs["status"] in self.NOTES_REQUIRED_FOR and not notes:
            raise serializers.ValidationError(
                {"review_notes": "Explain your decision — the applicant reads this note."}
            )
        attrs["review_notes"] = notes
        return attrs

    def to_representation(self, instance):
        return AdvisorOnboardingSerializer(instance, context=self.context).data


class AdminAdvisorOnboardingListSerializer(serializers.ModelSerializer):
    """Flattened row for the admin queue table — the same shape decision
    `teacher_onboarding.AdminTeacherOnboardingListSerializer` made, because
    this backs a table and a table reads columns, not nested objects.

    The evidence flags are here rather than left to the modal because they are
    what the queue is triaging on: an application with no video or no
    qualifying document is one a reviewer can set aside without opening.
    """

    advisor_name = serializers.CharField(source="user.name", read_only=True)
    advisor_email = serializers.EmailField(source="user.email", read_only=True)
    status_display = serializers.CharField(source="get_status_display", read_only=True)
    origin_display = serializers.CharField(source="get_origin_display", read_only=True)
    credentials_count = serializers.IntegerField(read_only=True)
    practices_count = serializers.IntegerField(read_only=True)
    has_verification_video = serializers.SerializerMethodField()
    reviewed_by_name = serializers.CharField(
        source="reviewed_by.name", read_only=True, default=None
    )

    class Meta:
        model = AdvisorOnboarding
        fields = [
            "id",
            "advisor_name",
            "advisor_email",
            "headline",
            "advisory_category",
            "status",
            "status_display",
            "origin",
            "origin_display",
            "years_of_experience",
            "credentials_count",
            "practices_count",
            "has_verification_video",
            "identity_declaration_accepted",
            "safeguarding_declaration_accepted",
            "submitted_at",
            "reviewed_at",
            "reviewed_by_name",
            "updated_at",
        ]
        read_only_fields = fields

    def get_has_verification_video(self, obj):
        return bool(obj.verification_video)

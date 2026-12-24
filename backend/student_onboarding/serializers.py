from datetime import date

from django.conf import settings
from django.contrib.auth import get_user_model
from django.utils import timezone
from rest_framework import serializers

from common.phone import validate_us_phone_number
from courses.grades import grade_name

from .models import StudentDocument, StudentGuardian, StudentOnboarding
from .options import is_valid_grade, is_valid_interest
from .services import (
    MAX_ABOUT_LENGTH,
    MAX_GOALS,
    MAX_GOAL_LENGTH,
    MAX_GRADUATION_YEARS_AHEAD,
    MAX_PERSONAL_STATEMENT_LENGTH,
    MIN_YEAR,
    missing_requirements,
    verification_video_url,
)
from ai_courses.providers.base import ProviderError, ProviderQuotaError, ProviderTransportError

from .identity_verify import (
    apply_match_to_onboarding,
    clear_identity_match,
    pending_match_covers,
    verify_id_and_face,
)
from .validators import validate_credential_document, validate_verification_video

UserModel = get_user_model()

#: Nobody applying here was born before this, and a date in the future is a
#: typo rather than an applicant. Checked because `date_of_birth` is the field
#: the guardian requirement turns on — a mistyped year is the one input error
#: that could quietly waive it.
MIN_BIRTH_YEAR = 1900


def _absolute_url(file_field, request):
    if not file_field:
        return None
    try:
        url = file_field.url
    except (ValueError, OSError):
        return None
    return request.build_absolute_uri(url) if request else url


def _validated_phone(value):
    """A phone number, refused unless it is a US one that can be dialled.

    `common.phone` owns the rule — the store checkout collects a number under
    the same one — and this name survives because every phone field on this
    application already points at it. Blank passes: the field is optional on
    both the applicant and the guardian, and plenty of the applicants this
    catalog is written for have no phone of their own.
    """
    return validate_us_phone_number(value)


class StudentOnboardingUserSerializer(serializers.ModelSerializer):
    """Who the application belongs to, and who reviewed it.

    Named for this app rather than `OnboardingUserSerializer`, even though it
    is field-for-field both siblings': drf-spectacular derives an OpenAPI
    component name from the class name, so two serializers called the same
    thing in two apps collide into one component and the generated schema
    silently describes one of them wrongly.
    """

    class Meta:
        model = UserModel
        fields = ["id", "name", "email"]
        read_only_fields = fields


# --------------------------------------------------------------------------
# Parents and guardians
# --------------------------------------------------------------------------

class StudentGuardianSerializer(serializers.ModelSerializer):
    relationship_display = serializers.CharField(
        source="get_relationship_display", read_only=True
    )
    display_name = serializers.CharField(read_only=True)
    # The adult's own evidence, read by the applicant's own summary and the
    # admin review modal alike — the same URL, behind the same login, because
    # the two screens render one component.
    id_document_url = serializers.SerializerMethodField()
    id_document_back_url = serializers.SerializerMethodField()
    face_video_url = serializers.SerializerMethodField()
    has_id_document = serializers.BooleanField(read_only=True)
    has_id_document_back = serializers.BooleanField(read_only=True)
    has_face_video = serializers.BooleanField(read_only=True)
    is_verified_adult = serializers.BooleanField(read_only=True)

    class Meta:
        model = StudentGuardian
        fields = [
            "id",
            "full_name",
            "display_name",
            "relationship",
            "relationship_display",
            "email",
            "phone_number",
            "lives_with_student",
            "is_primary",
            "identity_confirmed",
            "identity_confirmed_at",
            "id_document_url",
            "id_document_name",
            "id_document_size",
            "has_id_document",
            "id_document_back_url",
            "id_document_back_name",
            "id_document_back_size",
            "has_id_document_back",
            "face_video_url",
            "face_video_name",
            "face_video_size",
            "has_face_video",
            "is_verified_adult",
            "identity_match_passed",
            "identity_match_same_card",
            "identity_match_face",
            "identity_match_reason",
            "identity_match_at",
            "didit_session_id",
            "didit_status",
            "didit_verified_at",
            "verification_comment",
            "created_at",
        ]
        read_only_fields = fields

    def get_id_document_url(self, obj):
        return _absolute_url(obj.id_document, self.context.get("request"))

    def get_id_document_back_url(self, obj):
        return _absolute_url(obj.id_document_back, self.context.get("request"))

    def get_face_video_url(self, obj):
        return _absolute_url(obj.face_video, self.context.get("request"))


class StudentGuardianWriteSerializer(serializers.ModelSerializer):
    """Adding or editing one parent or guardian.

    One rule here is what makes the entry evidence rather than a note: **the
    email must not be the applicant's own**. A guardian's inbox is the only
    thing on a student's application that the applicant does not control, so a
    "parent" reachable at the applicant's own address is the one piece of this
    flow that is trivially faked — and trivially caught. Caught here rather
    than left to a reviewer's eye, because a queue read quickly is a queue
    where two similar addresses look the same.

    `validate` reads through to the instance throughout, since a PATCH may
    send only `is_primary` and the rule still has to be judged on the whole
    row.

    Since Dec 2026 the entry also carries **the adult's own evidence** — a
    confirmation they tick themselves, front and back of their ID or driver's
    license, a short face video, and a line to the review team — because for
    an applicant under `AGE_OF_MAJORITY` that is the identity evidence the
    application has. The files are optional *here* and required by
    `services.missing_requirements` only where they apply, for the reason the
    documents work that way: an adult applicant may add somebody purely to
    keep them in the loop, and nothing is asked of that entry.

    Written as multipart, so this serializer owns its own `create`/`update` —
    the file's name and size are recorded as they are on `StudentDocument`,
    and the confirmation is stamped only when it changes.
    """

    id_document = serializers.FileField(
        required=False, allow_null=True, validators=[validate_credential_document]
    )
    id_document_back = serializers.FileField(
        required=False, allow_null=True, validators=[validate_credential_document]
    )
    face_video = serializers.FileField(
        required=False, allow_null=True, validators=[validate_verification_video]
    )

    class Meta:
        model = StudentGuardian
        fields = [
            "full_name",
            "relationship",
            "email",
            "phone_number",
            "lives_with_student",
            "is_primary",
            "identity_confirmed",
            "id_document",
            "id_document_back",
            "face_video",
            "verification_comment",
        ]
        extra_kwargs = {
            "phone_number": {"required": False, "allow_blank": True},
            "lives_with_student": {"required": False},
            "is_primary": {"required": False},
            "identity_confirmed": {"required": False},
            "verification_comment": {"required": False, "allow_blank": True},
        }

    def _resolve(self, attrs, field):
        value = attrs[field] if field in attrs else getattr(self.instance, field, "")
        return (value or "").strip() if isinstance(value, (str, type(None))) else value

    def validate(self, attrs):
        onboarding = self.context.get("onboarding") or getattr(
            self.instance, "onboarding", None
        )
        full_name = self._resolve(attrs, "full_name")
        email = self._resolve(attrs, "email")

        if not full_name:
            raise serializers.ValidationError(
                {"full_name": "Enter your parent or guardian's full name."}
            )
        if not email:
            raise serializers.ValidationError(
                {"email": "Enter an email address we can reach them on."}
            )

        if onboarding is not None:
            if email.lower() == (onboarding.user.email or "").strip().lower():
                raise serializers.ValidationError(
                    {
                        "email": (
                            "That is your own email address. Your parent or "
                            "guardian needs to give us theirs, so we can reach "
                            "them rather than you."
                        )
                    }
                )

            # The same adult entered twice is a reviewer reading one person as
            # two, and would send them every email about this application
            # twice over.
            siblings = onboarding.guardians.filter(email__iexact=email)
            if self.instance is not None:
                siblings = siblings.exclude(pk=self.instance.pk)
            if siblings.exists():
                raise serializers.ValidationError(
                    "You have already added somebody at that email address."
                )

        attrs["full_name"] = full_name
        attrs["email"] = email
        if "phone_number" in attrs:
            attrs["phone_number"] = _validated_phone(attrs["phone_number"])
        if "verification_comment" in attrs:
            attrs["verification_comment"] = (attrs["verification_comment"] or "").strip()
        return attrs

    def _apply_evidence(self, instance, validated_data):
        """Writes the adult's own evidence onto the row.

        The ID's name and size are recorded here rather than read back off the
        storage later, for the reason `StudentDocument.create` records them:
        by the time a reviewer opens the row, the stored path has been
        rewritten by Django's own collision suffix and the name the adult
        actually uploaded is gone. `identity_confirmed_at` is stamped only
        when the tick really changes, so re-saving the entry does not keep
        moving the moment it was signed — the rule the application's own
        declarations follow.
        """
        new_document = validated_data.pop("id_document", None)
        new_document_back = validated_data.pop("id_document_back", None)
        new_face_video = validated_data.pop("face_video", None)
        confirmed = validated_data.pop("identity_confirmed", None)

        for field, value in validated_data.items():
            setattr(instance, field, value)

        if new_document is not None:
            if instance.id_document:
                # One front photo per adult — replacing it should not leave a
                # photograph of somebody's driver's license orphaned in
                # MEDIA_ROOT forever.
                try:
                    instance.id_document.delete(save=False)
                except (OSError, ValueError):
                    pass
            instance.id_document = new_document
            instance.id_document_name = new_document.name[:255]
            instance.id_document_size = new_document.size

        if new_document_back is not None:
            if instance.id_document_back:
                try:
                    instance.id_document_back.delete(save=False)
                except (OSError, ValueError):
                    pass
            instance.id_document_back = new_document_back
            instance.id_document_back_name = new_document_back.name[:255]
            instance.id_document_back_size = new_document_back.size

        if new_face_video is not None:
            if instance.face_video:
                try:
                    instance.face_video.delete(save=False)
                except (OSError, ValueError):
                    pass
            instance.face_video = new_face_video
            instance.face_video_name = new_face_video.name[:255]
            instance.face_video_size = new_face_video.size

        if confirmed is not None and confirmed != instance.identity_confirmed:
            instance.identity_confirmed = confirmed
            instance.identity_confirmed_at = timezone.now() if confirmed else None

        return instance

    def create(self, validated_data):
        onboarding = validated_data.pop("onboarding")
        # Peek at evidence before it is consumed by `_apply_evidence`.
        id_front = validated_data.get("id_document")
        id_back = validated_data.get("id_document_back")
        face = validated_data.get("face_video")
        from .didit import didit_configured, reuse_approved_parent

        needs_match = bool(
            onboarding.is_minor
            and validated_data.get("identity_confirmed")
            and id_front
            and id_back
            and face
            and not didit_configured()
        )
        if needs_match and not pending_match_covers(
            onboarding, id_front=id_front, id_back=id_back, face=face
        ):
            # FE usually calls `/verify-identity/` first; if it did not, run
            # the same check here so a single multipart create still gates.
            try:
                result = verify_id_and_face(
                    id_front=id_front, id_back=id_back, face=face
                )
            except ValueError as exc:
                raise serializers.ValidationError({"face_video": str(exc)}) from exc
            except (ProviderQuotaError, ProviderTransportError, ProviderError) as exc:
                raise serializers.ValidationError(
                    {"face_video": str(exc) or "Identity check failed. Try again."}
                ) from exc
            apply_match_to_onboarding(onboarding, result)
            if not result.passed:
                raise serializers.ValidationError(
                    {
                        "face_video": result.reason
                        or (
                            "Front and back must be the same ID, and the face "
                            "scan must match the ID photo."
                        )
                    }
                )

        instance = StudentGuardian(onboarding=onboarding)
        self._apply_evidence(instance, validated_data)
        if needs_match:
            instance.identity_match_passed = onboarding.identity_match_passed
            instance.identity_match_same_card = onboarding.identity_match_same_card
            instance.identity_match_face = onboarding.identity_match_face
            instance.identity_match_reason = onboarding.identity_match_reason
            instance.identity_match_at = onboarding.identity_match_at
        instance.save()
        if didit_configured() and onboarding.is_minor:
            reuse_approved_parent(instance)
        return instance

    def update(self, instance, validated_data):
        self._apply_evidence(instance, validated_data)
        instance.save()
        return instance

    def to_representation(self, instance):
        return StudentGuardianSerializer(instance, context=self.context).data


# --------------------------------------------------------------------------
# Documents
# --------------------------------------------------------------------------

class StudentDocumentSerializer(serializers.ModelSerializer):
    document_type_display = serializers.CharField(
        source="get_document_type_display", read_only=True
    )
    document_url = serializers.SerializerMethodField()
    document_back_url = serializers.SerializerMethodField()
    has_document_back = serializers.BooleanField(read_only=True)
    is_complete_id = serializers.BooleanField(read_only=True)

    class Meta:
        model = StudentDocument
        fields = [
            "id",
            "document_type",
            "document_type_display",
            "title",
            "institution",
            "year_awarded",
            "document_url",
            "original_name",
            "file_size",
            "document_back_url",
            "document_back_name",
            "document_back_size",
            "has_document_back",
            "is_complete_id",
            "created_at",
        ]
        read_only_fields = fields

    def get_document_url(self, obj):
        return _absolute_url(obj.document, self.context.get("request"))

    def get_document_back_url(self, obj):
        return _absolute_url(obj.document_back, self.context.get("request"))


class StudentDocumentCreateSerializer(serializers.ModelSerializer):
    # Optional on PATCH so an applicant can fix the title/type without
    # re-uploading; still required on create via `validate` below.
    document = serializers.FileField(
        validators=[validate_credential_document], required=False, allow_null=True
    )
    document_back = serializers.FileField(
        validators=[validate_credential_document], required=False, allow_null=True
    )

    class Meta:
        model = StudentDocument
        fields = [
            "document_type",
            "title",
            "institution",
            "year_awarded",
            "document",
            "document_back",
        ]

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
            raise serializers.ValidationError("Give this document a name.")
        return value

    def validate_year_awarded(self, value):
        if value is None:
            return None
        latest = timezone.now().year + 1
        if not MIN_YEAR <= value <= latest:
            raise serializers.ValidationError(
                f"Enter a year between {MIN_YEAR} and {latest}."
            )
        return value

    def validate(self, attrs):
        errors = {}
        doc_type = attrs.get("document_type")
        if self.instance is not None and doc_type is None:
            doc_type = self.instance.document_type

        if self.instance is None and not attrs.get("document"):
            errors["document"] = "Choose a photo of the front of your ID."

        # Government ID needs both sides — same rule as a parent's evidence.
        if doc_type in StudentDocument.QUALIFYING_TYPES:
            has_back = attrs.get("document_back") is not None or (
                self.instance is not None and bool(self.instance.document_back)
            )
            if not has_back:
                errors["document_back"] = (
                    "Choose a photo of the back of the same ID or passport."
                )

        if errors:
            raise serializers.ValidationError(errors)
        return attrs

    def create(self, validated_data):
        document = validated_data.pop("document")
        document_back = validated_data.pop("document_back", None)
        row = StudentDocument(
            original_name=document.name[:255],
            file_size=document.size,
            document=document,
            **validated_data,
        )
        if document_back is not None:
            row.document_back = document_back
            row.document_back_name = document_back.name[:255]
            row.document_back_size = document_back.size
        row.save()
        if row.document_type in StudentDocument.QUALIFYING_TYPES:
            clear_identity_match(row.onboarding)
        return row

    def update(self, instance, validated_data):
        document = validated_data.pop("document", None)
        document_back = validated_data.pop("document_back", None)
        files_changed = document is not None or document_back is not None
        if document is not None:
            if instance.document:
                instance.document.delete(save=False)
            instance.document = document
            instance.original_name = document.name[:255]
            instance.file_size = document.size
        if document_back is not None:
            if instance.document_back:
                try:
                    instance.document_back.delete(save=False)
                except (OSError, ValueError):
                    pass
            instance.document_back = document_back
            instance.document_back_name = document_back.name[:255]
            instance.document_back_size = document_back.size
        for field, value in validated_data.items():
            setattr(instance, field, value)
        instance.save()
        if files_changed and instance.document_type in StudentDocument.QUALIFYING_TYPES:
            clear_identity_match(instance.onboarding)
        return instance

    def to_representation(self, instance):
        return StudentDocumentSerializer(instance, context=self.context).data


# --------------------------------------------------------------------------
# The application
# --------------------------------------------------------------------------

class StudentOnboardingSerializer(serializers.ModelSerializer):
    """The one read shape, used by the applicant's own screen and by the admin
    review modal alike — following both siblings, where a single read
    serializer backs both sides so the two can't drift."""

    student = StudentOnboardingUserSerializer(source="user", read_only=True)
    reviewed_by = StudentOnboardingUserSerializer(read_only=True)
    status_display = serializers.CharField(source="get_status_display", read_only=True)
    school_type_display = serializers.CharField(
        source="get_school_type_display", read_only=True
    )
    weekly_commitment_display = serializers.CharField(
        source="get_weekly_commitment_display", read_only=True
    )
    # The catalog's own label for the integer, so the reviewer's screen and the
    # curriculum filter call the same grade the same thing.
    grade_level_display = serializers.SerializerMethodField()
    age = serializers.IntegerField(read_only=True)
    # Serialized rather than left to the client to work out from a birthday:
    # it is what decides whether the guardian section is required, and two
    # answers to that question is one too many.
    is_minor = serializers.BooleanField(read_only=True)
    guardians = StudentGuardianSerializer(many=True, read_only=True)
    documents = StudentDocumentSerializer(many=True, read_only=True)
    has_qualifying_document = serializers.SerializerMethodField()
    # Whether a minor's half of the identity evidence is in: an adult who
    # ticked the confirmation *and* attached their own ID. Serialized rather
    # than worked out in the browser for the reason `is_minor` is — it decides
    # what a screen asks for, and two answers to that is one too many.
    has_verified_guardian = serializers.SerializerMethodField()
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
    didit_enabled = serializers.SerializerMethodField()

    class Meta:
        model = StudentOnboarding
        fields = [
            "id",
            "student",
            "status",
            "status_display",
            "step",
            "date_of_birth",
            "age",
            "is_minor",
            "phone_number",
            "city",
            "state",
            "country",
            "about",
            "school_name",
            "school_type",
            "school_type_display",
            "grade_level",
            "grade_level_display",
            "expected_graduation_year",
            "current_focus",
            "interest_pathway",
            "goals",
            "personal_statement",
            "weekly_commitment",
            "weekly_commitment_display",
            "guardians",
            "guardian_consent_accepted",
            "guardian_consent_accepted_at",
            "has_verified_guardian",
            "documents",
            "has_qualifying_document",
            "verification_code",
            "verification_video_url",
            "verification_video_name",
            "verification_video_size",
            "identity_declaration_accepted",
            "identity_declaration_accepted_at",
            "conduct_declaration_accepted",
            "conduct_declaration_accepted_at",
            "identity_match_passed",
            "identity_match_same_card",
            "identity_match_face",
            "identity_match_reason",
            "identity_match_at",
            "didit_enabled",
            "didit_session_id",
            "didit_status",
            "didit_verified_at",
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

    def get_grade_level_display(self, obj):
        return grade_name(obj.grade_level) if obj.grade_level is not None else None

    def get_didit_enabled(self, obj):
        from .didit import didit_configured

        return didit_configured()

    def get_has_verified_guardian(self, obj):
        # Read off the prefetched list rather than re-querying, exactly as
        # `has_qualifying_document` is: the admin detail view prefetches
        # `guardians` and this is the same question `verified_guardians`
        # answers with a filter.
        return any(guardian.is_verified_adult for guardian in obj.guardians.all())

    def get_has_qualifying_document(self, obj):
        # Read off the prefetched list rather than re-querying: the admin
        # detail view prefetches `documents` and this is the same question
        # `qualifying_id_documents` answers — front *and* back of a
        # government ID.
        return any(document.is_complete_id for document in obj.documents.all())

    def get_verification_video_url(self, obj):
        return verification_video_url(obj, self.context.get("request"))

    def get_email_verification_required(self, obj):
        return settings.EMAIL_VERIFICATION_REQUIRED

    def get_missing_requirements(self, obj):
        return missing_requirements(obj)

    def get_is_complete(self, obj):
        return not missing_requirements(obj)


class StudentOnboardingUpdateSerializer(serializers.ModelSerializer):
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
    conduct_declaration_accepted = serializers.BooleanField(required=False)
    guardian_consent_accepted = serializers.BooleanField(required=False)

    class Meta:
        model = StudentOnboarding
        fields = [
            "step",
            "date_of_birth",
            "phone_number",
            "city",
            "state",
            "country",
            "about",
            "school_name",
            "school_type",
            "grade_level",
            "expected_graduation_year",
            "current_focus",
            "interest_pathway",
            "goals",
            "personal_statement",
            "weekly_commitment",
            "guardian_consent_accepted",
            "verification_video",
            "remove_verification_video",
            "identity_declaration_accepted",
            "conduct_declaration_accepted",
        ]
        extra_kwargs = {
            "date_of_birth": {"required": False, "allow_null": True},
            "phone_number": {"required": False, "allow_blank": True},
            "city": {"required": False, "allow_blank": True},
            "state": {"required": False, "allow_blank": True},
            "country": {"required": False, "allow_blank": True},
            "about": {"required": False, "allow_blank": True},
            "school_name": {"required": False, "allow_blank": True},
            "school_type": {"required": False, "allow_blank": True},
            "grade_level": {"required": False, "allow_null": True},
            "expected_graduation_year": {"required": False, "allow_null": True},
            "current_focus": {"required": False, "allow_blank": True},
            "interest_pathway": {"required": False, "allow_blank": True},
            "personal_statement": {"required": False, "allow_blank": True},
            "weekly_commitment": {"required": False, "allow_blank": True},
        }

    def validate_about(self, value):
        return value.strip()[:MAX_ABOUT_LENGTH]

    def validate_phone_number(self, value):
        return _validated_phone(value)

    def validate_state(self, value):
        """The USPS code, in the one case it is written in.

        Not checked against a list of the fifty, deliberately: the list the
        browser offers lives in `frontend/src/data/usStates.js` beside the
        country it belongs to, and a second copy here is the kind of pair that
        drifts — a column two characters wide already refuses everything a
        state is not. Upper-casing is what stops "ga" and "GA" reading as two
        different places in a reviewer's queue.
        """
        return value.strip().upper()

    def validate_personal_statement(self, value):
        return value.strip()[:MAX_PERSONAL_STATEMENT_LENGTH]

    def validate_date_of_birth(self, value):
        """The field the guardian requirement turns on, so a typo here is the
        one input error that could waive it."""
        if value is None:
            return value
        today = date.today()
        if value > today:
            raise serializers.ValidationError("That date is in the future.")
        if value.year < MIN_BIRTH_YEAR:
            raise serializers.ValidationError("Check the year you entered.")
        return value

    def validate_grade_level(self, value):
        """Checked against the catalog's own grade axis — see `options.py` for
        why this is not a `choices=` list on the model."""
        if value is None:
            return value
        if not is_valid_grade(value):
            raise serializers.ValidationError(
                "Choose one of the grades or levels offered."
            )
        return value

    def validate_interest_pathway(self, value):
        """The pathway they are here for, checked against the live catalog.

        Validated here rather than by model `choices` so renaming or
        publishing a pathway does not demand a migration of this app. A blank
        value is the draft's own normal state and is left alone.
        """
        value = value.strip()
        if value and not is_valid_interest(value):
            raise serializers.ValidationError(
                "Choose one of the pathways offered, or say you are not sure yet."
            )
        return value

    def validate_expected_graduation_year(self, value):
        if value is None:
            return value
        latest = timezone.now().year + MAX_GRADUATION_YEARS_AHEAD
        if not MIN_YEAR <= value <= latest:
            raise serializers.ValidationError(
                f"Enter a year between {MIN_YEAR} and {latest}."
            )
        return value

    def validate_goals(self, value):
        if not isinstance(value, list):
            raise serializers.ValidationError("Goals must be a list.")

        cleaned = []
        seen = set()
        for item in value:
            if not isinstance(item, str):
                raise serializers.ValidationError("Each goal must be text.")
            goal = " ".join(item.split())[:MAX_GOAL_LENGTH]
            if not goal or goal.lower() in seen:
                continue
            seen.add(goal.lower())
            cleaned.append(goal)

        if len(cleaned) > MAX_GOALS:
            raise serializers.ValidationError(f"Add up to {MAX_GOALS} goals.")
        return cleaned

    def update(self, instance, validated_data):
        remove_video = validated_data.pop("remove_verification_video", False)
        new_video = validated_data.pop("verification_video", None)
        declarations = {
            field: validated_data.pop(field)
            for field in (
                "identity_declaration_accepted",
                "conduct_declaration_accepted",
                "guardian_consent_accepted",
            )
            if field in validated_data
        }

        for field, value in validated_data.items():
            setattr(instance, field, value)

        evidence_changed = False
        if remove_video and instance.verification_video:
            instance.verification_video.delete(save=False)
            instance.verification_video = None
            instance.verification_video_name = ""
            instance.verification_video_size = None
            evidence_changed = True
        if new_video is not None:
            if instance.verification_video:
                # One verification video per application — replacing it should
                # not leave the old file orphaned in MEDIA_ROOT forever.
                instance.verification_video.delete(save=False)
            instance.verification_video = new_video
            instance.verification_video_name = new_video.name[:255]
            instance.verification_video_size = new_video.size
            evidence_changed = True

        for field, accepted in declarations.items():
            if accepted == getattr(instance, field):
                # Stamped only when it actually changes, so re-saving the step
                # doesn't keep moving the moment the applicant signed.
                continue
            setattr(instance, field, accepted)
            setattr(instance, f"{field}_at", timezone.now() if accepted else None)

        instance.save()
        if evidence_changed and not instance.is_minor:
            clear_identity_match(instance)
        return instance

    def to_representation(self, instance):
        return StudentOnboardingSerializer(instance, context=self.context).data


class StudentOnboardingReviewSerializer(serializers.ModelSerializer):
    """The admin's decision. `review_notes` is what the applicant reads, so it
    is required for every decision that asks something of them — and here the
    reader may be a child."""

    REVIEWABLE_STATUSES = [
        StudentOnboarding.ApplicationStatus.UNDER_REVIEW,
        StudentOnboarding.ApplicationStatus.CHANGES_REQUESTED,
        StudentOnboarding.ApplicationStatus.APPROVED,
        StudentOnboarding.ApplicationStatus.REJECTED,
    ]

    NOTES_REQUIRED_FOR = {
        StudentOnboarding.ApplicationStatus.CHANGES_REQUESTED,
        StudentOnboarding.ApplicationStatus.REJECTED,
    }

    status = serializers.ChoiceField(
        choices=[(value, value.label) for value in REVIEWABLE_STATUSES]
    )
    review_notes = serializers.CharField(
        required=False, allow_blank=True, max_length=4000
    )

    class Meta:
        model = StudentOnboarding
        fields = ["status", "review_notes"]

    def validate(self, attrs):
        instance = self.instance

        if instance.status == StudentOnboarding.ApplicationStatus.DRAFT:
            raise serializers.ValidationError(
                "This application hasn't been submitted yet, so there is nothing to review."
            )
        if instance.status == StudentOnboarding.ApplicationStatus.APPROVED:
            # Terminal on purpose, as approval is on both siblings: by now the
            # student may have picked a pathway, paid for it and started
            # courses, and un-approving here would shut a paying learner out
            # of work they are part-way through. Withdrawing a student is
            # suspending the account in Admin → Students.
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
        return StudentOnboardingSerializer(instance, context=self.context).data


class AdminStudentOnboardingListSerializer(serializers.ModelSerializer):
    """Flattened row for the admin queue table — the same shape decision both
    siblings' list serializers made, because this backs a table and a table
    reads columns, not nested objects.

    The evidence flags are here rather than left to the modal because they are
    what the queue is triaging on: an application with no video or no
    qualifying document is one a reviewer can set aside without opening.
    **`is_minor` is on the row**, and it is the entry neither sibling queue
    has — it is what tells a reviewer at a glance whether the empty guardian
    column is a gap or simply does not apply.
    """

    student_name = serializers.CharField(source="user.name", read_only=True)
    student_email = serializers.EmailField(source="user.email", read_only=True)
    status_display = serializers.CharField(source="get_status_display", read_only=True)
    grade_level_display = serializers.SerializerMethodField()
    age = serializers.IntegerField(read_only=True)
    is_minor = serializers.BooleanField(read_only=True)
    documents_count = serializers.IntegerField(read_only=True)
    guardians_count = serializers.IntegerField(read_only=True)
    # Annotated in the view rather than derived from the rows: the queue does
    # not prefetch guardians, and a property read per row would be one query
    # per application in a paginated table.
    verified_guardians_count = serializers.IntegerField(read_only=True)
    has_verification_video = serializers.SerializerMethodField()
    reviewed_by_name = serializers.CharField(
        source="reviewed_by.name", read_only=True, default=None
    )

    class Meta:
        model = StudentOnboarding
        fields = [
            "id",
            "student_name",
            "student_email",
            "age",
            "is_minor",
            "school_name",
            "grade_level",
            "grade_level_display",
            "interest_pathway",
            "status",
            "status_display",
            "documents_count",
            "guardians_count",
            "verified_guardians_count",
            "has_verification_video",
            "guardian_consent_accepted",
            "identity_declaration_accepted",
            "conduct_declaration_accepted",
            "submitted_at",
            "reviewed_at",
            "reviewed_by_name",
            "created_at",
            "updated_at",
        ]
        read_only_fields = fields

    def get_grade_level_display(self, obj):
        return grade_name(obj.grade_level) if obj.grade_level is not None else None

    def get_has_verification_video(self, obj):
        return bool(obj.verification_video)

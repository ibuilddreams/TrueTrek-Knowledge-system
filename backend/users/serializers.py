from datetime import date

from django.conf import settings
from django.db.models import Avg
from django.contrib.auth import authenticate, get_user_model
from django.contrib.auth.password_validation import validate_password

from .name_validation import validate_person_name
from django.contrib.auth.tokens import default_token_generator
from django.db import transaction
from django.http import QueryDict
from django.utils.encoding import force_str
from django.utils.http import urlsafe_base64_decode
from google.auth.exceptions import GoogleAuthError
from google.auth.transport import requests as google_requests
from google.oauth2 import id_token as google_id_token
from rest_framework import serializers
from rest_framework.exceptions import PermissionDenied, ValidationError
from rest_framework_simplejwt.serializers import TokenObtainPairSerializer

from common.image import build_absolute_image_url
from common.phone import validate_us_phone_number
from courses.serializers import CourseListSerializer

from .models import UserProfile
from .verification import send_verification_email, verify_email_token

UserModel = get_user_model()

#: Same floor as student onboarding — profile DOB must not open before this.
MIN_BIRTH_YEAR = 1900


def build_token_response(user):
    """The session payload every sign-in answers with.

    Not underscored, because `VerifyEmailView` issues one too: opening a
    confirmation link signs the person in, and a second shape for the same
    thing would be a second thing for the browser to learn.
    """
    refresh = CustomTokenObtainPairSerializer.get_token(user)
    return {
        "refresh_token": str(refresh),
        "access_token": str(refresh.access_token),
        "user": {
            "id": user.id,
            "first_name": user.first_name,
            "last_name": user.last_name,
            "full_name": user.name,
            "email": user.email,
            "role": user.role,
            "is_advisor": user.is_advisor,
        },
    }


class CustomTokenObtainPairSerializer(TokenObtainPairSerializer):
    username_field = "email"

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["email"] = serializers.EmailField()

    def validate(self, attrs):
        email = attrs.get("email")
        password = attrs.get("password")

        user = authenticate(
            request=self.context.get("request"),
            username=email,
            password=password,
        )

        if user is None:
            inactive_user = self._get_inactive_user_with_matching_password(email, password)
            if inactive_user is not None:
                raise PermissionDenied("Your account is inactive.")
            raise ValidationError("Invalid email or password")

        # **Signing in is never gated on a confirmed address**, and that is
        # deliberate rather than an omission. Signing up issues a session of
        # its own and sends the applicant straight into their application, so
        # an account can already be *in* the portal with an unconfirmed
        # address — refusing the same account at this door a day later would
        # lock somebody out of work they are halfway through, over a link
        # that is still sitting unread in their inbox.
        #
        # What confirming the address does still decide is whether an
        # application may be **submitted**: all three `missing_requirements`
        # read `EMAIL_VERIFICATION_REQUIRED`, which is the one gate left, and
        # it sits at the one moment the address actually has to work — the
        # decision on the application is emailed to it.
        refresh = self.get_token(user)

        return {
            "refresh": refresh,
            "access": refresh.access_token,
            "user": user,
        }

    @staticmethod
    def _get_inactive_user_with_matching_password(email, password):
        try:
            user = UserModel.objects.get(email__iexact=email)
        except UserModel.DoesNotExist:
            return None

        if user.is_active or not user.check_password(password):
            return None

        return user

    def to_representation(self, instance):
        user = instance["user"]

        return {
            "refresh_token": str(instance["refresh"]),
            "access_token": str(instance["access"]),
            "user": {
                "id": user.id,
                "first_name": user.first_name,
                "last_name": user.last_name,
                "full_name": user.name,
                "email": user.email,
                "role": user.role,
                "is_advisor": user.is_advisor,
            },
        }


class CreateStudentSerializer(serializers.ModelSerializer):
    password = serializers.CharField(write_only=True, validators=[validate_password])

    class Meta:
        model = UserModel
        fields = ["id", "username", "first_name", "last_name", "email", "password"]

    def validate_email(self, value):
        email = UserModel.objects.normalize_email(value)
        if UserModel.objects.filter(email__iexact=email).exists():
            raise ValidationError("A user with this email already exists.")
        return email

    def validate_username(self, value):
        if UserModel.objects.filter(username__iexact=value).exists():
            raise ValidationError("A user with this username already exists.")
        return value

    def create(self, validated_data):
        password = validated_data.pop("password")

        # **Confirmed on creation, because an admin made it.** An address an
        # admin typed into the portal has already been vouched for by the
        # person typing it, and nothing is ever mailed to it asking for a
        # click — so without this the account would be refused at its first
        # sign-in by `EMAIL_VERIFICATION_REQUIRED`, holding it behind a link
        # that was never sent. The rule is the one `users.invitations` and
        # Google sign-in already follow.
        return UserModel.objects.create_user(
            password=password,
            role=UserModel.Roles.STUDENT,
            is_verified=True,
            **validated_data,
        )

    def to_representation(self, instance):
        return {
            "id": instance.id,
            "username": instance.username,
            "first_name": instance.first_name,
            "last_name": instance.last_name,
            "full_name": instance.name,
            "email": instance.email,
            "role": instance.role,
        }


class SignupSerializer(serializers.ModelSerializer):
    """Self-service signup — creates the account a visitor asked for and,
    unlike CreateStudentSerializer / CreateTeacherSerializer (both admin-only),
    returns JWT tokens immediately so every new account can move straight into
    its own application, without a separate login step.

    **All three answers now open an application**, which is the whole of what
    self-signup means here: this is a programme people apply to, and holding a
    record created below is what makes an account one an admin has not yet
    vouched for. A student's is `student_onboarding.StudentOnboarding`, and it
    is read before the pathway questionnaire rather than instead of it — the
    questionnaire ends in a purchase, so it runs once somebody is in.

    **`role` is what the visitor is applying *as*, which is not quite the same
    as the account role they get.** The form offers three answers and the
    model has two to give them: a student is a STUDENT, while both a teacher
    and an advisor are a TEACHER-role account — an advisor has always been a
    TEACHER carrying `is_advisor` everywhere else in this codebase
    (`advisor.permissions.IsActiveAdvisor`, `advisor.meetings.human_advisors`),
    and inventing a fourth role for the signup form would have meant teaching
    every permission class, every `limit_choices_to` and the frontend's
    `BACKEND_ROLE_MAP` about it. What the third answer really selects is
    **which application the account has to pass**, so that is what it does:
    one creates a `TeacherOnboarding`, the other an `AdvisorOnboarding`, and
    `is_advisor` itself is granted only when an admin approves
    (`advisor_onboarding.services.apply_to_profiles`).

    The choices are restricted to SELF_SIGNUP_CHOICES rather than the model's
    full Roles.choices, so ADMIN is rejected with an ordinary 400 — an admin
    account is only ever made by another admin or by createsuperuser, and
    leaving the model choices here would have made it a public request field.
    It stays optional, defaulting to STUDENT, so callers that predate the role
    field (and Google sign-in, which has no form) keep working unchanged."""

    #: What a visitor may apply as. `ADVISOR` is deliberately **not** a member
    #: of `UserModel.Roles` — see the class docstring.
    ADVISOR_CHOICE = "ADVISOR"

    #: The account roles a visitor may give themselves directly.
    SELF_SIGNUP_ROLES = [UserModel.Roles.STUDENT, UserModel.Roles.TEACHER]

    #: Everything the public form may send, with the label each one reads as.
    SELF_SIGNUP_CHOICES = [
        *[(role, UserModel.Roles(role).label) for role in SELF_SIGNUP_ROLES],
        (ADVISOR_CHOICE, "Advisor"),
    ]

    password = serializers.CharField(write_only=True, validators=[validate_password])
    role = serializers.ChoiceField(
        choices=SELF_SIGNUP_CHOICES,
        required=False,
        default=UserModel.Roles.STUDENT,
    )
    referral_code = serializers.CharField(required=False, allow_blank=True, write_only=True)

    class Meta:
        model = UserModel
        fields = [
            "id",
            "username",
            "first_name",
            "last_name",
            "email",
            "password",
            "role",
            "referral_code",
        ]

    def validate_email(self, value):
        email = UserModel.objects.normalize_email(value)
        if UserModel.objects.filter(email__iexact=email).exists():
            raise ValidationError("A user with this email already exists.")
        return email

    def validate_username(self, value):
        if UserModel.objects.filter(username__iexact=value).exists():
            raise ValidationError("A user with this username already exists.")
        return value

    def validate_first_name(self, value):
        # G-007 — reject digits and markup like `<script>…</script>`.
        return validate_person_name(value, field_label="First name")

    def validate_last_name(self, value):
        return validate_person_name(value, field_label="Last name")

    def validate_referral_code(self, value):
        code = (value or "").strip().upper()
        if not code:
            return ""
        from marketing.models import ReferralCode

        if not ReferralCode.objects.filter(code=code).exists():
            raise ValidationError("That referral code is not valid.")
        return code

    def create(self, validated_data):
        # Imported here rather than at module scope: both onboarding apps read
        # the user model, and importing them while `users` is still being
        # imported is a cycle waiting to happen.
        from advisor_onboarding.services import (
            start_onboarding_for_signup as start_advisor_onboarding,
        )
        from student_onboarding.services import (
            start_onboarding_for_signup as start_student_onboarding,
        )
        from teacher_onboarding.services import start_onboarding_for_signup

        password = validated_data.pop("password")
        applying_as = validated_data.pop("role", UserModel.Roles.STUDENT)
        referral_code = validated_data.pop("referral_code", "")
        # An advisor applicant is a TEACHER-role account; what makes them an
        # advisor is the application created below and the `is_advisor` flag an
        # admin grants by approving it. See the class docstring.
        is_advisor_applicant = applying_as == self.ADVISOR_CHOICE
        role = UserModel.Roles.TEACHER if is_advisor_applicant else applying_as
        user = UserModel.objects.create_user(
            password=password,
            role=role,
            **validated_data,
        )
        if referral_code and user.role == UserModel.Roles.STUDENT:
            from marketing.services import MarketingError, attach_referral

            try:
                attach_referral(user, referral_code)
            except MarketingError:
                # The account is already created. A bad code is rejected in
                # validate_referral_code; this only covers a race.
                pass

        # The confirmation link, sent to every account made through this form
        # — a student, a teacher and an advisor applicant alike. Everything
        # this product tells somebody later goes to the address they typed
        # here, and until a link in it has been opened we only know it was
        # *typed*: not that it exists, and not that it is theirs.
        #
        # (This was switched off through Dec 2026 while the Office 365 mailbox
        # rejected our SMTP login — sending produced a confirmation nobody
        # could receive, and the teacher application's submit gate then had no
        # way of being cleared. It is back on against the configured mail
        # host; `users/verification.py` explains the token, and a send that
        # fails is logged with its exception rather than swallowed.)
        #
        # On commit rather than inline: a mail sent for a row a later failure
        # rolls back is a link to an account that does not exist. The same
        # rule `teacher_onboarding` mails its decisions under. The outcome is
        # stashed on the instance so `to_representation` can report it, rather
        # than the screen promising delivery it has no way of knowing about.
        # `ATOMIC_REQUESTS` is off, so with no transaction open Django runs
        # the callback immediately and the answer is there by the time the
        # response is built; were the view ever wrapped in one, the attribute
        # would stay unset and the response says `null` rather than guessing.
        def _send(target=user):
            target.verification_email_sent = send_verification_email(target)

        transaction.on_commit(_send)

        # Admins get an in-app notification for every public signup — same
        # fan-out as application submit. Wired after the DRAFT application
        # exists so the tap can open that queue (see `notificationRoutes`).
        from .services import notify_admins_of_signup

        if is_advisor_applicant:
            # An advisor who signed themselves up is the one kind of advisor
            # nobody has vouched for, so they get an application to complete
            # and an admin reviews it. Holding that record is what the portal
            # gates on, which is why the advisors `seeddata` creates from the
            # client's council roster — who get no record here — keep working
            # exactly as they always did.
            onboarding = start_advisor_onboarding(user)
            notify_admins_of_signup(
                user,
                kind="advisor",
                related_object_type="advisor_onboarding",
                related_object_id=onboarding.id,
            )
        elif user.role == UserModel.Roles.TEACHER:
            # The same story for a teacher, and the reason `can_teach` reads
            # the row's existence rather than a flag on the account.
            onboarding = start_onboarding_for_signup(user)
            notify_admins_of_signup(
                user,
                kind="teacher",
                related_object_type="teacher_onboarding",
                related_object_id=onboarding.id,
            )
        elif user.role == UserModel.Roles.STUDENT:
            # And the same story again for a student who signed themselves up.
            # Cool Nerdz is a programme people apply to — the public form says
            # "Apply to Cool Nerdz" in the heading — so a visitor who creates
            # their own account completes an application and an admin reads it
            # before they can join a course.
            #
            # **Only here.** A student an admin created, invited or seeded, and
            # one who came in through Google sign-in (which has no form to ask
            # the question on), all hold no record and keep working exactly as
            # they always did — which is what `student_onboarding.can_learn`
            # reads, and why adding this took nothing away from anybody who was
            # already learning here.
            onboarding = start_student_onboarding(user)
            notify_admins_of_signup(
                user,
                kind="student",
                related_object_type="student_onboarding",
                related_object_id=onboarding.id,
            )

        return user

    def to_representation(self, instance):
        """What signing up answers with: a session, and news of the email.

        **Creating the account signs the person in and nothing stands between
        them and their application.** The alternative — answering with no
        tokens and parking them on a "check your email" screen — made the
        confirmation link a wall rather than a message: somebody who applied
        on a laptop and read their mail on a phone ended up confirming in one
        browser and typing their password again in the other, and anybody
        whose mail was slow or filtered got no further than a screen telling
        them to wait. The journey this form promises is Create account →
        your application, so that is what it does.

        The link is still sent, and `email_verification_sent` says whether it
        actually left the server, so the screen can say "check your email"
        only when there is something to check for. What confirming it still
        decides is whether the application may be **submitted**
        (`EMAIL_VERIFICATION_REQUIRED`, read by all three
        `missing_requirements`) — the gate is at the moment the address has
        to work rather than at the door.
        """
        # True sent, False refused by the mailer, None not attempted yet —
        # the screen must be able to tell the third from the first.
        email_verification_sent = getattr(instance, "verification_email_sent", None)

        data = build_token_response(instance)
        data["email"] = instance.email
        data["email_verification_sent"] = email_verification_sent
        # Whether an unconfirmed address will block the submit at the end of
        # the application. Sent so the signup screen's toast can say what is
        # outstanding rather than the browser assuming a server setting.
        data["email_verification_required"] = settings.EMAIL_VERIFICATION_REQUIRED
        return data


class GoogleAuthSerializer(serializers.Serializer):
    """Google Sign-In — verifies the ID token from Google Identity Services
    (frontend's GoogleSignInButton), then logs the matching user in or creates
    a new STUDENT account on first sign-in. Google-created accounts get an
    unusable password (Google is the only way in until the user sets one via
    forgot-password)."""

    credential = serializers.CharField(write_only=True)

    def validate_credential(self, value):
        if not settings.GOOGLE_CLIENT_ID:
            raise ValidationError("Google sign-in is not configured on this server.")

        try:
            payload = google_id_token.verify_oauth2_token(
                value, google_requests.Request(), settings.GOOGLE_CLIENT_ID
            )
        except (ValueError, GoogleAuthError):
            # ValueError: malformed/expired/wrong-audience token (the common case).
            # GoogleAuthError: e.g. couldn't reach Google to fetch/refresh its
            # signing certs — a transient network issue, not the caller's fault,
            # but still surfaced as a clean 400 rather than an unhandled 500.
            raise ValidationError("Invalid or expired Google credential.")

        if not payload.get("email"):
            raise ValidationError("This Google account has no email address.")
        if not payload.get("email_verified"):
            raise ValidationError("This Google account's email address is not verified.")

        return payload

    def _generate_username(self, email):
        base = email.split("@")[0] or "user"
        username = base
        suffix = 1
        while UserModel.objects.filter(username__iexact=username).exists():
            suffix += 1
            username = f"{base}{suffix}"
        return username

    def save(self):
        payload = self.validated_data["credential"]
        email = UserModel.objects.normalize_email(payload["email"])

        user = UserModel.objects.filter(email__iexact=email).first()
        if user is None:
            user = UserModel.objects.create_user(
                username=self._generate_username(email),
                email=email,
                password=None,
                first_name=payload.get("given_name", ""),
                last_name=payload.get("family_name", ""),
                role=UserModel.Roles.STUDENT,
                is_verified=True,
            )

        if not user.is_active:
            raise PermissionDenied("Your account is inactive.")

        return user

    def to_representation(self, instance):
        return build_token_response(instance)


class StudentSerializer(serializers.ModelSerializer):
    """One student row, for the admin's student list.

    **`account_status` and `application_status` are two different decisions
    and the list has to show both.** `account_status` is the admin's
    account-level one — Active, Suspended, Deactivated, the thing the row's
    own Deactivate/Activate actions write — and it defaults to ACTIVE the
    moment anybody signs up. `application_status` is
    `student_onboarding.StudentOnboarding.status`, the decision an admin made
    about letting this person into the programme, and `review_onboarding`
    deliberately never touches the account: a rejected applicant can still
    sign in to read why, a mistaken rejection is reopenable, and `can_learn`
    is what actually refuses them at the two checkout doors. Serving only the
    first left a rejected applicant reading "Active" on this screen with
    nothing anywhere saying they had been turned away.

    It is **null for every student holding no application**, which is most of
    them — the ones an admin created, invited or seeded and the ones who came
    in through Google sign-in all hold no row and are vouched for by having
    been let in some other way (`StudentOnboarding`'s own docstring). Null
    means "nothing to review", never "not approved".
    """

    full_name = serializers.CharField(source="name", read_only=True)
    application_status = serializers.SerializerMethodField()
    application_status_display = serializers.SerializerMethodField()

    class Meta:
        model = UserModel
        fields = [
            "id",
            "username",
            "first_name",
            "last_name",
            "full_name",
            "email",
            "role",
            "account_status",
            "application_status",
            "application_status_display",
            "date_joined",
        ]
        read_only_fields = fields

    def _application(self, student):
        # `student_onboarding` is the reverse side of a OneToOne, so this is
        # free on a queryset that `select_related`s it (the list view does)
        # and one small query on one that does not.
        return getattr(student, "student_onboarding", None)

    def get_application_status(self, student):
        application = self._application(student)
        return application.status if application else None

    def get_application_status_display(self, student):
        application = self._application(student)
        return application.get_status_display() if application else None


class StudentDetailSerializer(StudentSerializer):
    """One student, for the admin's detail page.

    The three extras are computed per request rather than annotated onto the
    list, because the list renders a hundred rows and this renders one: an
    average over a student's `CourseProgress` rows and their enrolment count
    are two small queries here and two hundred there.
    """

    enrollment_count = serializers.SerializerMethodField()
    average_progress = serializers.SerializerMethodField()
    last_login = serializers.DateTimeField(read_only=True)

    class Meta(StudentSerializer.Meta):
        fields = StudentSerializer.Meta.fields + [
            "enrollment_count",
            "average_progress",
            "last_login",
        ]
        read_only_fields = fields

    def get_enrollment_count(self, student):
        return student.enrollments.count()

    def get_average_progress(self, student):
        average = student.course_progress.aggregate(avg=Avg("completion_percentage"))["avg"]
        return round(float(average), 2) if average is not None else 0.0


class StudentUpdateSerializer(serializers.ModelSerializer):
    class Meta:
        model = UserModel
        fields = ["first_name", "last_name", "account_status"]

    def validate_account_status(self, value):
        from .models import UserInvitation
        if value == UserModel.AccountStatus.ACTIVE and UserInvitation.objects.filter(
            user=self.instance, accepted_at__isnull=True
        ).exists():
            raise ValidationError("This invited user must complete account setup first.")
        return value

    def update(self, instance, validated_data):
        account_status = validated_data.get("account_status")
        instance = super().update(instance, validated_data)

        if account_status is not None:
            instance.is_active = account_status == UserModel.AccountStatus.ACTIVE
            instance.save(update_fields=["is_active"])

        return instance

    def to_representation(self, instance):
        return StudentSerializer(instance).data


class CreateTeacherSerializer(serializers.ModelSerializer):
    password = serializers.CharField(write_only=True, validators=[validate_password])
    is_advisor = serializers.BooleanField(required=False, default=False)

    class Meta:
        model = UserModel
        fields = ["id", "username", "first_name", "last_name", "email", "password", "is_advisor"]

    def validate_email(self, value):
        email = UserModel.objects.normalize_email(value)
        if UserModel.objects.filter(email__iexact=email).exists():
            raise ValidationError("A user with this email already exists.")
        return email

    def validate_username(self, value):
        if UserModel.objects.filter(username__iexact=value).exists():
            raise ValidationError("A user with this username already exists.")
        return value

    def create(self, validated_data):
        password = validated_data.pop("password")

        # Confirmed on creation for the reason `CreateStudentSerializer`'s is:
        # an admin typed this address, nothing is mailed to it, and an account
        # that could never sign in would be the only other outcome.
        return UserModel.objects.create_user(
            password=password,
            role=UserModel.Roles.TEACHER,
            is_verified=True,
            **validated_data,
        )

    def to_representation(self, instance):
        return {
            "id": instance.id,
            "username": instance.username,
            "first_name": instance.first_name,
            "last_name": instance.last_name,
            "full_name": instance.name,
            "email": instance.email,
            "role": instance.role,
            "is_advisor": instance.is_advisor,
        }


class TeacherSerializer(serializers.ModelSerializer):
    """One teacher row, for the admin's teacher list.

    Carries **both** applications a TEACHER-role account can hold, beside the
    account's own status, for the reason `StudentSerializer` carries one:
    `teacher_onboarding.review_onboarding` and
    `advisor_onboarding.review_onboarding` record a decision about an
    application and deliberately never touch `account_status`, which defaults
    to ACTIVE at signup — so a rejected applicant read "Active" here with
    nothing on the screen saying they had been turned away.

    There are two because a TEACHER account can be waiting on either, and the
    pair is not interchangeable:

    * `application_status` is the **teacher** application, which
      `teacher_onboarding.can_teach` gates course creation on;
    * `advisor_application_status` is the **advisor** one. It appears on this
      list as well as the advisor roster because an account that signed itself
      up as an advisor *is* a TEACHER row here from the moment it exists,
      while `is_advisor` — and so a place on Admin → Advisors — is granted
      only at approval. Without it, a rejected advisor applicant is a teacher
      row that reads "Active" and appears nowhere else in the portal at all.

    Either is null when the account holds no such application, which is every
    teacher and advisor an admin created, invited or seeded: null means
    "nothing to review", never "not approved".
    """

    full_name = serializers.CharField(source="name", read_only=True)
    avatar = serializers.SerializerMethodField()
    application_status = serializers.SerializerMethodField()
    application_status_display = serializers.SerializerMethodField()
    advisor_application_status = serializers.SerializerMethodField()
    advisor_application_status_display = serializers.SerializerMethodField()

    class Meta:
        model = UserModel
        fields = [
            "id",
            "username",
            "first_name",
            "last_name",
            "full_name",
            "avatar",
            "email",
            "role",
            "account_status",
            "is_advisor",
            "application_status",
            "application_status_display",
            "advisor_application_status",
            "advisor_application_status_display",
            "date_joined",
        ]
        read_only_fields = fields

    def get_avatar(self, teacher):
        # Same portrait the Advisors roster shows: `UserProfile.avatar`, so a
        # teacher who uploaded a face on either surface appears with it here.
        profile = getattr(teacher, "profile", None)
        return build_absolute_image_url(
            self.context.get("request"),
            profile.avatar if profile else None,
        )

    def _teacher_application(self, teacher):
        # Both are the reverse side of a OneToOne, so these are free on a
        # queryset that `select_related`s them (the two views here do).
        return getattr(teacher, "teacher_onboarding", None)

    def _advisor_application(self, teacher):
        return getattr(teacher, "advisor_onboarding", None)

    def get_application_status(self, teacher):
        application = self._teacher_application(teacher)
        return application.status if application else None

    def get_application_status_display(self, teacher):
        application = self._teacher_application(teacher)
        return application.get_status_display() if application else None

    def get_advisor_application_status(self, teacher):
        application = self._advisor_application(teacher)
        return application.status if application else None

    def get_advisor_application_status_display(self, teacher):
        application = self._advisor_application(teacher)
        return application.get_status_display() if application else None


class TeacherUpdateSerializer(serializers.ModelSerializer):
    class Meta:
        model = UserModel
        fields = ["first_name", "last_name", "account_status", "is_advisor"]

    def validate_account_status(self, value):
        from .models import UserInvitation
        if value == UserModel.AccountStatus.ACTIVE and UserInvitation.objects.filter(
            user=self.instance, accepted_at__isnull=True
        ).exists():
            raise ValidationError("This invited user must complete account setup first.")
        return value

    def update(self, instance, validated_data):
        account_status = validated_data.get("account_status")
        instance = super().update(instance, validated_data)

        if account_status is not None:
            instance.is_active = account_status == UserModel.AccountStatus.ACTIVE
            instance.save(update_fields=["is_active"])

        return instance

    def to_representation(self, instance):
        return TeacherSerializer(instance).data


class TeacherCourseStatsSerializer(CourseListSerializer):
    total_students = serializers.IntegerField(read_only=True)
    modules_count = serializers.IntegerField(read_only=True)
    lessons_count = serializers.IntegerField(read_only=True)
    assignments_count = serializers.IntegerField(read_only=True)
    quizzes_count = serializers.IntegerField(read_only=True)

    class Meta(CourseListSerializer.Meta):
        fields = CourseListSerializer.Meta.fields + [
            "total_students",
            "modules_count",
            "lessons_count",
            "assignments_count",
            "quizzes_count",
        ]


class UserProfileSerializer(serializers.ModelSerializer):
    avatar = serializers.SerializerMethodField()

    class Meta:
        model = UserProfile
        fields = [
            "avatar",
            "bio",
            "date_of_birth",
            "phone_number",
            "address",
            "city",
            "country",
            "website",
        ]
        read_only_fields = fields

    def get_avatar(self, instance):
        return build_absolute_image_url(self.context.get("request"), instance.avatar)


class UserProfileWriteSerializer(serializers.ModelSerializer):
    avatar = serializers.ImageField(required=False, allow_null=True)

    class Meta:
        model = UserProfile
        fields = [
            "avatar",
            "bio",
            "date_of_birth",
            "phone_number",
            "address",
            "city",
            "country",
            "website",
        ]

    def validate_phone_number(self, value):
        # Blank passes; a started number must be +1 and eleven digits total —
        # same rule as onboarding and store checkout (`common.phone`).
        return validate_us_phone_number(value)

    def validate_date_of_birth(self, value):
        if value is None:
            return value
        today = date.today()
        if value > today:
            raise serializers.ValidationError("That date is in the future.")
        if value.year < MIN_BIRTH_YEAR:
            raise serializers.ValidationError(
                f"Date of birth cannot be before {MIN_BIRTH_YEAR}."
            )
        return value


class ProfileSerializer(serializers.ModelSerializer):
    full_name = serializers.CharField(source="name", read_only=True)
    role = serializers.CharField(source="get_role_display", read_only=True)
    profile = serializers.SerializerMethodField()

    class Meta:
        model = UserModel
        fields = [
            "id",
            "username",
            "first_name",
            "last_name",
            "full_name",
            "email",
            "role",
            "account_status",
            "is_verified",
            "is_advisor",
            "profile",
        ]
        read_only_fields = fields

    def get_profile(self, instance):
        profile = getattr(instance, "profile", None)
        if profile is None:
            return None
        return UserProfileSerializer(profile, context=self.context).data

    def to_representation(self, instance):
        data = super().to_representation(instance)
        if data.get("profile") is None:
            data.pop("profile", None)
        return data


class ProfileUpdateSerializer(serializers.ModelSerializer):
    full_name = serializers.CharField(source="name", required=False, allow_blank=False)
    profile = UserProfileWriteSerializer(required=False)

    class Meta:
        model = UserModel
        fields = ["full_name", "email", "profile"]

    def to_internal_value(self, data):
        # A multipart request (needed for the avatar file) can't nest fields under
        # "profile" the way JSON can, so the avatar upload is sent as flat top-level
        # keys and folded into a "profile" dict here — same QueryDict-flattening
        # approach as CourseWriteSerializer.to_internal_value for its nested fields.
        if isinstance(data, QueryDict):
            converted = {key: data.getlist(key)[-1] for key in data}
            profile_data = {}
            for field in UserProfileWriteSerializer().fields:
                if field in converted:
                    profile_data[field] = converted.pop(field)
            # multipart has no way to send a real null — an emptied date field
            # arrives as "", which DateField would otherwise reject as malformed.
            if profile_data.get("date_of_birth") == "":
                profile_data["date_of_birth"] = None
            if profile_data:
                converted["profile"] = profile_data
            data = converted

        return super().to_internal_value(data)

    def validate_email(self, value):
        email = UserModel.objects.normalize_email(value)
        if UserModel.objects.filter(email__iexact=email).exclude(pk=self.instance.pk).exists():
            raise ValidationError("A user with this email already exists.")
        return email

    def update(self, instance, validated_data):
        profile_data = validated_data.pop("profile", None)

        for attr, value in validated_data.items():
            if value is None:
                continue
            setattr(instance, attr, value)
        instance.save()

        if profile_data:
            profile, _ = UserProfile.objects.get_or_create(user=instance)
            for attr, value in profile_data.items():
                setattr(profile, attr, value)
            profile.save()

        return instance

    def to_representation(self, instance):
        return ProfileSerializer(instance, context=self.context).data


class ForgotPasswordSerializer(serializers.Serializer):
    email = serializers.EmailField()


class ResetPasswordSerializer(serializers.Serializer):
    uid = serializers.CharField()
    token = serializers.CharField()
    new_password = serializers.CharField(write_only=True, validators=[validate_password])
    confirm_password = serializers.CharField(write_only=True)

    def validate(self, attrs):
        if attrs["new_password"] != attrs["confirm_password"]:
            raise ValidationError({"confirm_password": "Passwords do not match."})

        try:
            user_id = force_str(urlsafe_base64_decode(attrs["uid"]))
            user = UserModel.objects.get(pk=user_id)
        except (TypeError, ValueError, OverflowError, UserModel.DoesNotExist):
            raise ValidationError({"uid": "This password reset link is invalid or has expired."})

        if not default_token_generator.check_token(user, attrs["token"]):
            raise ValidationError({"token": "This password reset link is invalid or has expired."})

        attrs["user"] = user
        return attrs

    def save(self):
        user = self.validated_data["user"]
        user.set_password(self.validated_data["new_password"])
        user.save(update_fields=["password"])
        return user


class PublicVerificationResendSerializer(serializers.Serializer):
    """The one field `PublicResendVerificationEmailView` takes.

    Its own serializer rather than borrowing another for the schema, because
    the generated API docs would otherwise describe this endpoint as taking a
    whole signup payload — and an endpoint whose entire security property is
    "it tells you nothing" should not be documented as asking for more than
    it does.
    """

    email = serializers.EmailField()


class VerifyEmailSerializer(serializers.Serializer):
    """The uid/token pair out of a verification link.

    Deliberately thin: everything that decides whether the pair is good lives
    in `users.verification`, which is also what issues it — one module owns
    the token format, so the two halves cannot drift.

    `already_verified` is carried back out rather than raised as an error,
    because clicking the same link twice is an ordinary thing a person does
    and the honest answer is "your email is confirmed", not a failure.
    """

    uid = serializers.CharField()
    token = serializers.CharField()

    def validate(self, attrs):
        user, already_verified = verify_email_token(attrs["uid"], attrs["token"])
        if user is None:
            raise ValidationError(
                {"token": "This confirmation link is invalid or has expired."}
            )
        attrs["user"] = user
        attrs["already_verified"] = already_verified
        return attrs

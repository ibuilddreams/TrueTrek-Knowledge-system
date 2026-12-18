from django.contrib.auth import get_user_model
from django.db.models import Avg, Case, Count, IntegerField, Q, Value, When

from common.models import Status
from courses.models import Course, CourseInstructor
from enrollments.models import Enrollment

from .models import InstructorFeedback

UserModel = get_user_model()

EMPTY_STATS = {"students": 0, "courses": 0, "reviews": 0, "rating": None}

# Public profile tags visitors see on expert / instructor cards.
PROFILE_ROLE_TEACHER = "Teacher"
PROFILE_ROLE_EXPERT = "Expert"
PROFILE_ROLE_BOTH = "Both"


def instructor_profile_role(user) -> str:
    """Teacher, Expert, or Both — for public expert / instructor profiles.

    Teachers teach courses (`role=TEACHER`). Experts are advisors
    (`is_advisor`). Someone who does both is tagged Both. An advisor who
    does not teach courses is Expert alone.
    """
    teaches = getattr(user, "is_teacher", False) or (
        getattr(user, "role", None) == UserModel.Roles.TEACHER
    )
    is_expert = bool(getattr(user, "is_advisor", False))
    if teaches and is_expert:
        return PROFILE_ROLE_BOTH
    if is_expert:
        return PROFILE_ROLE_EXPERT
    return PROFILE_ROLE_TEACHER


def public_instructor_filter():
    """The one rule for "this teacher has a public page": an active teacher who
    actually teaches a published course. Written once because
    `get_public_instructor` (one row) and `public_instructors` (the gallery)
    must admit exactly the same people — a teacher listed on the homepage whose
    own page 404s would be the obvious way for those two to drift."""
    return Q(
        role=UserModel.Roles.TEACHER,
        account_status=UserModel.AccountStatus.ACTIVE,
        taught_courses__course__status=Status.PUBLISHED,
    )


def get_public_instructor(user_id):
    """The teacher with this id, but only if they actually teach a published
    course — so the public page can't be used to enumerate every teacher."""
    return (
        UserModel.objects.filter(public_instructor_filter(), pk=user_id)
        .select_related("profile", "instructor_profile")
        .distinct()
        .first()
    )


def public_instructors():
    """Every teacher `get_public_instructor` would serve, as a queryset — the
    public teacher gallery behind the homepage preview and nothing more. It
    publishes no one a course page does not already name: a published course
    carries its instructors' name, headline, photo and bio today
    (`courses.serializers.PublicCourseInstructorSerializer`), so this is the
    same set reached by the catalog rather than a new exposure of it. A teacher
    who has published nothing — an applicant mid-review, an advisor who teaches
    no course — is not in it.

    The order puts a finished profile first: a photograph, then a headline,
    then by name. It is deliberately **not** derived from live counts
    (learners, ratings, reviews). Those move between two visitors' page loads,
    and a homepage strip that reshuffles itself on every refresh reads as noise
    rather than as a roster; `name` then `pk` makes the same request answer the
    same way twice, which is also what keeps pagination from dropping or
    repeating a teacher between page 1 and page 2.
    """
    return (
        UserModel.objects.filter(public_instructor_filter())
        .select_related("profile", "instructor_profile")
        .annotate(
            # `avatar` is null=True *and* blank, so both spellings of "no
            # photograph" have to be caught here; `headline` is blank-only.
            has_photo=Case(
                When(Q(profile__avatar__isnull=True) | Q(profile__avatar=""), then=Value(0)),
                default=Value(1),
                output_field=IntegerField(),
            ),
            has_headline=Case(
                When(
                    Q(instructor_profile__headline__isnull=True)
                    | Q(instructor_profile__headline=""),
                    then=Value(0),
                ),
                default=Value(1),
                output_field=IntegerField(),
            ),
        )
        .distinct()
        .order_by("-has_photo", "-has_headline", "name", "pk")
    )


def published_courses_for(instructor):
    return Course.objects.filter(
        status=Status.PUBLISHED, instructors__instructor=instructor
    ).distinct()


def instructor_stats_for(instructors):
    """`instructor_stats` for several teachers at once, as
    `{instructor_id: stats}`.

    Three grouped queries for the whole page rather than four per teacher,
    which is what a list of profile cards needs — the single-teacher version
    below is this function with one id, so the gallery's numbers and the
    instructor page's numbers cannot drift apart.

    Every aggregate clears the model's default ordering first: a `Meta.ordering`
    left in place joins the GROUP BY and would return one row per teacher *per
    ordering column* instead of one row per teacher (`InstructorFeedback`
    orders by `-created_at`, so its average would arrive split across rows).
    """
    ids = [instructor.pk for instructor in instructors]
    if not ids:
        return {}

    courses = dict(
        CourseInstructor.objects.filter(
            instructor_id__in=ids, course__status=Status.PUBLISHED
        )
        .order_by()
        .values("instructor_id")
        .annotate(total=Count("course_id", distinct=True))
        .values_list("instructor_id", "total")
    )
    students = dict(
        Enrollment.objects.filter(
            course__status=Status.PUBLISHED,
            course__instructors__instructor_id__in=ids,
        )
        .exclude(status=Enrollment.EnrollmentStatus.CANCELLED)
        .order_by()
        .values("course__instructors__instructor")
        .annotate(total=Count("student_id", distinct=True))
        .values_list("course__instructors__instructor", "total")
    )
    feedback = {
        row["instructor"]: row
        for row in InstructorFeedback.objects.filter(instructor_id__in=ids)
        .order_by()
        .values("instructor")
        .annotate(reviews=Count("id"), rating=Avg("rating"))
    }

    stats = {}
    for instructor_id in ids:
        rated = feedback.get(instructor_id)
        rating = rated["rating"] if rated else None
        stats[instructor_id] = {
            "students": students.get(instructor_id, 0),
            "courses": courses.get(instructor_id, 0),
            "reviews": rated["reviews"] if rated else 0,
            "rating": round(rating, 1) if rating is not None else None,
        }
    return stats


def instructor_stats(instructor):
    return instructor_stats_for([instructor]).get(instructor.pk, dict(EMPTY_STATS))


def eligible_courses(student, instructor):
    """Courses taught by `instructor` that `student` is (or was) enrolled in."""
    taught_ids = CourseInstructor.objects.filter(instructor=instructor).values("course_id")
    enrolled_ids = (
        Enrollment.objects.filter(student=student)
        .exclude(status=Enrollment.EnrollmentStatus.CANCELLED)
        .values("course_id")
    )
    return Course.objects.filter(id__in=taught_ids).filter(id__in=enrolled_ids)

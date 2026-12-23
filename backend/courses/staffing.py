"""Who teaches a course, and what happens to one nobody teaches.

A course with no `CourseInstructor` is **unsellable and unenrollable**:
`enrollments.services.assign_teacher_for_course` returns None for it,
`purchase_courses` refuses it ("this course doesn't have an instructor
assigned yet"), and `pathways.services._enroll_user_in_pathway_courses`
silently steps over it. That last one is the dangerous case — a student can
pay for a fifty-course pathway and receive the bundle with **none** of its
courses, which is money taken for nothing.

That is how the catalog actually stood: `pathways/management/commands/
seed_pathways` creates courses from the client's sheets but never staffed
them, so every pathway it seeded sold a bundle nobody could open.

The rules here are the same ones the catalog was already built on, written
down rather than left implicit:

* **The faculty is whoever already teaches.** A teacher carrying at least one
  course is demonstrably part of this catalog's staff; one carrying none may
  be an advisory-council member, an applicant still being reviewed, or a real
  person who signed up yesterday, and handing any of them fifty courses
  overnight would misrepresent them to students. `--teacher` names a pool
  explicitly when that is wanted.
* **The least-loaded teacher takes the next course**, ties broken by id, so a
  run is deterministic and the result is the even spread the hand-seeded
  pathways already have (The Coaching Pathway's fifty sit 6/6/6/6/6/5/5/5/5
  across the nine).
* **A course that already has an instructor is never touched.** Not
  reassigned, not added to, not reordered — an admin's own staffing is the
  one thing this must not overwrite, which is also what makes it safe to run
  on a server holding real data, and a no-op the second time.
"""

from django.contrib.auth import get_user_model
from django.db import transaction
from django.db.models import Count

from common.models import Status

from .models import Course, CourseInstructor

UserModel = get_user_model()


def unstaffed_courses(*, published_only=True):
    """Courses nobody is listed as teaching, oldest first.

    Ordered by id so a run assigns them in the order they were created, which
    is what keeps two runs over a growing catalog from shuffling earlier
    assignments.
    """
    queryset = Course.objects.annotate(staff=Count("instructors")).filter(staff=0)
    if published_only:
        queryset = queryset.filter(status=Status.PUBLISHED)
    return queryset.order_by("id")


def teaching_faculty(emails=None):
    """The pool a course may be handed to.

    With `emails`, exactly those accounts, and an unknown or non-teaching one
    is an error rather than a silent omission — a run that quietly staffed
    eight of the nine teachers somebody named would be worse than one that
    refuses.
    """
    if emails:
        pool = []
        for email in emails:
            teacher = UserModel.objects.filter(
                email__iexact=email.strip(), role=UserModel.Roles.TEACHER
            ).first()
            if teacher is None:
                raise ValueError(f"No teacher account with the address {email!r}.")
            pool.append(teacher)
        return pool

    # See the module docstring: already teaching something is what makes an
    # account part of this catalog's faculty.
    return list(
        UserModel.objects.filter(
            role=UserModel.Roles.TEACHER,
            account_status=UserModel.AccountStatus.ACTIVE,
        )
        .annotate(load=Count("taught_courses"))
        .filter(load__gt=0)
        .order_by("id")
    )


def current_load(faculty):
    """How many courses each of them already carries."""
    counts = {
        row["instructor_id"]: row["total"]
        for row in CourseInstructor.objects.filter(
            instructor__in=faculty
        )
        .values("instructor_id")
        .annotate(total=Count("id"))
    }
    return {teacher.id: counts.get(teacher.id, 0) for teacher in faculty}


def plan_assignments(courses, faculty):
    """`[(course, teacher)]` — the least-loaded teacher takes the next course.

    Pure, so a dry run and a real one cannot disagree about what would happen.
    """
    if not faculty:
        return []
    load = current_load(faculty)
    order = {teacher.id: index for index, teacher in enumerate(faculty)}
    by_id = {teacher.id: teacher for teacher in faculty}

    plan = []
    for course in courses:
        # Ties broken by the pool's own order, so the result is the same on
        # every machine and on every rerun.
        teacher_id = min(load, key=lambda tid: (load[tid], order[tid]))
        plan.append((course, by_id[teacher_id]))
        load[teacher_id] += 1
    return plan


def staff_courses(courses, faculty=None):
    """Give each of `courses` a teacher, skipping any that already have one.

    The seam a caller with its own list uses —
    `pathways/management/commands/seed_pathways` staffs what it has just
    created, so a sheet cannot land a pathway nobody can open. Returns the
    plan, which is empty when there is no faculty to hand them to: a database
    with no teachers yet is an ordinary state during a first setup, and
    refusing to seed a catalog over it would be the wrong way round.
    """
    faculty = teaching_faculty() if faculty is None else faculty
    if not faculty:
        return []

    already = set(
        CourseInstructor.objects.filter(course__in=courses).values_list(
            "course_id", flat=True
        )
    )
    pending = [course for course in courses if course.id not in already]
    plan = plan_assignments(pending, faculty)

    CourseInstructor.objects.bulk_create(
        [
            # `is_lead` because this is the course's only instructor, and
            # `CourseInstructor.Meta.ordering` puts the lead first — a course
            # whose single teacher is not its lead reads as an oversight on
            # every screen that names one.
            CourseInstructor(course=course, instructor=teacher, is_lead=True)
            for course, teacher in plan
        ]
    )
    return plan


@transaction.atomic
def assign_missing_instructors(*, published_only=True, emails=None):
    """Staff every course that has nobody. Returns what it did.

    Atomic, because a half-staffed catalog is harder to reason about than an
    unstaffed one: either the whole run lands or none of it does.
    """
    faculty = teaching_faculty(emails)
    courses = list(unstaffed_courses(published_only=published_only))
    plan = staff_courses(courses, faculty)
    return {
        "faculty": faculty,
        "courses": courses,
        "plan": plan,
        "assigned": len(plan),
    }

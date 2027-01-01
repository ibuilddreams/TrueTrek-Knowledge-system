from django.contrib.auth import get_user_model
from django.db import IntegrityError, transaction
from django.db.models import Count, F

from assignments.models import AssignmentSubmission
from common.import_files import (
    ImportFileError,
    build_sample_csv,
    build_sample_workbook,
    parse_tabular_file,
)
from common.models import Status
from courses.levels import parse_level_label
from courses.models import Course, CourseInstructor
from courses.serializers import CourseDetailSerializer
from lessons.models import Lesson
from modules.models import Module
from progress.models import CourseProgress, LearningActivity, LessonProgress, ModuleProgress
from progress.services import course_lesson_locks, get_module_lock_map
from pathways.models import PathwayCourse
from quizzes.models import Quiz, QuizAttempt

from .models import Enrollment
from .serializers import EnrollmentTeacherSerializer

UserModel = get_user_model()


class DuplicateEnrollmentError(Exception):
    """Raised when an imported row matches an enrollment that already exists."""


ENROLLMENT_IMPORT_HEADERS = ["Student Email"]
ENROLLMENT_COURSE_HEADERS = ["Course Code", "Course Title"]
ENROLLMENT_TEACHER_HEADERS = ["Teacher Email"]

ENROLLMENT_SAMPLE_ROWS = [
    {"Student Email": "john@example.com", "Course Code": "CS101", "Teacher Email": ""},
    {
        "Student Email": "jane@example.com",
        "Course Code": "MATH201",
        "Teacher Email": "teacher@example.com",
    },
]


def _resolve_course(row_data):
    course_code = row_data.get("Course Code", "").strip().upper()
    course_title = row_data.get("Course Title", "").strip()

    if course_code:
        course = Course.objects.filter(code__iexact=course_code).first()
        if course is None:
            raise ValueError(f"No course found with code '{course_code}'.")
        return course

    if course_title:
        course = Course.objects.filter(title__iexact=course_title).first()
        if course is None:
            raise ValueError(f"No course found with title '{course_title}'.")
        return course

    raise ValueError("Course Code or Course Title is required.")


def _resolve_teacher_for_enrollment(course, teacher_email):
    """Resolves which instructor to enroll the student under.

    A course can have multiple assigned instructors, so an explicit Teacher Email
    is required to disambiguate. When the course has exactly one instructor, that
    instructor is used automatically so single-instructor courses don't need the
    column filled in.
    """
    teacher_email = (teacher_email or "").strip()

    if teacher_email:
        email = UserModel.objects.normalize_email(teacher_email)
        teacher = UserModel.objects.filter(
            email__iexact=email, role=UserModel.Roles.TEACHER
        ).first()
        if teacher is None:
            raise ValueError(f"No teacher found with email '{email}'.")
        if not CourseInstructor.objects.filter(course=course, instructor=teacher).exists():
            raise ValueError("Selected teacher is not assigned to this course.")
        return teacher

    instructors = list(CourseInstructor.objects.filter(course=course).select_related("instructor"))
    if len(instructors) == 1:
        return instructors[0].instructor
    if not instructors:
        raise ValueError("This course has no assigned teacher. Provide a Teacher Email.")
    raise ValueError(
        "This course has multiple assigned teachers. Provide a Teacher Email to choose one."
    )


def assign_teacher_for_course(course):
    """Auto-assigns an instructor for a new enrollment (store checkout, not CSV import).

    One instructor -> that instructor. Multiple -> whoever currently teaches the
    fewest active students *for this course* (least-enrolled-students), so a
    course's students spread out evenly across its teachers instead of always
    stacking onto the first one. None assigned -> None, caller must not enroll.
    """
    instructor_ids = list(
        CourseInstructor.objects.filter(course=course)
        .order_by("id")
        .values_list("instructor_id", flat=True)
    )
    if not instructor_ids:
        return None
    if len(instructor_ids) == 1:
        return UserModel.objects.get(pk=instructor_ids[0])

    enrollment_counts = {
        row["teacher_id"]: row["total"]
        for row in Enrollment.objects.filter(course=course, teacher_id__in=instructor_ids)
        .values("teacher_id")
        .annotate(total=Count("id"))
    }
    best_instructor_id = min(instructor_ids, key=lambda tid: enrollment_counts.get(tid, 0))
    return UserModel.objects.get(pk=best_instructor_id)


def _create_imported_enrollment(row_data):
    email = UserModel.objects.normalize_email(row_data.get("Student Email", "").strip())

    if not email:
        raise ValueError("Student Email is required.")

    student = UserModel.objects.filter(
        email__iexact=email, role=UserModel.Roles.STUDENT
    ).first()
    if student is None:
        raise ValueError(f"No student found with email '{email}'.")

    if student.account_status != UserModel.AccountStatus.ACTIVE:
        raise ValueError("This student's account is not active.")

    course = _resolve_course(row_data)

    if course.status != Status.PUBLISHED:
        raise ValueError("Enrollment is only allowed for published courses.")

    if Enrollment.objects.filter(student=student, course=course).exists():
        raise DuplicateEnrollmentError("Student is already enrolled in this course.")

    teacher = _resolve_teacher_for_enrollment(course, row_data.get("Teacher Email", ""))

    with transaction.atomic():
        enrollment = Enrollment.objects.create(student=student, course=course, teacher=teacher)

    return {
        "id": enrollment.id,
        "student_email": student.email,
        "student_name": student.name,
        "course_id": course.id,
        "course_title": course.title,
        "course_code": course.code,
        "teacher_email": teacher.email,
        "teacher_name": teacher.name,
        "status": enrollment.status,
    }


def bulk_import_enrollments(uploaded_file):
    rows = parse_tabular_file(
        uploaded_file,
        ENROLLMENT_IMPORT_HEADERS,
        optional_headers=ENROLLMENT_COURSE_HEADERS + ENROLLMENT_TEACHER_HEADERS,
        require_one_of=ENROLLMENT_COURSE_HEADERS,
    )

    created = []
    skipped = []
    errors = []

    for entry in rows:
        row_number = entry["row_number"]
        row_data = entry["data"]
        row_identity = {
            "student_email": row_data.get("Student Email", ""),
            "course_code": row_data.get("Course Code", "") or row_data.get("Course Title", ""),
            "teacher_email": row_data.get("Teacher Email", ""),
        }
        try:
            created.append(_create_imported_enrollment(row_data))
        except DuplicateEnrollmentError as exc:
            skipped.append({"row": row_number, "reason": str(exc), **row_identity})
        except Exception as exc:
            errors.append({"row": row_number, "error": str(exc), "data": row_identity})

    return {
        "total_rows": len(rows),
        "success_count": len(created),
        "skipped_count": len(skipped),
        "failed_count": len(errors),
        "created": created,
        "skipped": skipped,
        "errors": errors,
    }


def get_enrollment_import_sample(file_format):
    format_key = (file_format or "csv").lower()
    headers = ["Student Email", "Course Code", "Teacher Email"]
    if format_key == "xlsx":
        return (
            build_sample_workbook(headers, ENROLLMENT_SAMPLE_ROWS),
            "enrollment_import_sample.xlsx",
            "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        )
    if format_key == "csv":
        return (
            build_sample_csv(headers, ENROLLMENT_SAMPLE_ROWS),
            "enrollment_import_sample.csv",
            "text/csv",
        )
    raise ImportFileError("Sample format must be csv or xlsx.")


def get_enrollment_card_data(student, course_ids):
    """Per-course facts the student's course library card shows.

    The library lists every enrolment at once, so each of these is one query
    across the whole set rather than one per course: the module and lesson
    counts under a card's title, and the lesson the student would open next —
    the first one, in module then lesson order, they have not completed.

    Counts are taken the same way :func:`get_student_enrolled_course_detail`
    takes them (every module and lesson of the course, not only published
    ones), so a card and the course screen behind it can never disagree.
    """
    course_ids = list(course_ids)
    if not course_ids:
        return {}

    lesson_rows = list(
        Lesson.objects.filter(module__course_id__in=course_ids)
        .values("id", "title", "module__course_id")
        .order_by("module__course_id", "module__order", "order", "id")
    )
    completed_lesson_ids = set(
        LessonProgress.objects.filter(
            student=student,
            lesson_id__in=[row["id"] for row in lesson_rows],
            is_completed=True,
        ).values_list("lesson_id", flat=True)
    )
    module_counts = {
        row["course_id"]: row["total"]
        for row in Module.objects.filter(course_id__in=course_ids)
        .values("course_id")
        .annotate(total=Count("id"))
    }

    by_course = {}
    for row in lesson_rows:
        entry = by_course.setdefault(
            row["module__course_id"],
            {"total_lessons": 0, "completed_lessons": 0, "next_lesson": None},
        )
        entry["total_lessons"] += 1
        if row["id"] in completed_lesson_ids:
            entry["completed_lessons"] += 1
        elif entry["next_lesson"] is None:
            entry["next_lesson"] = {"id": row["id"], "title": row["title"]}

    return {
        course_id: {
            "stats": {
                "total_modules": module_counts.get(course_id, 0),
                "total_lessons": by_course.get(course_id, {}).get("total_lessons", 0),
                "completed_lessons": by_course.get(course_id, {}).get(
                    "completed_lessons", 0
                ),
            },
            "next_lesson": by_course.get(course_id, {}).get("next_lesson"),
        }
        for course_id in course_ids
    }


def get_student_enrolled_course_detail(student, course_id, request=None):
    enrollment = (
        Enrollment.objects.filter(student=student, course_id=course_id)
        .select_related("course", "course__category", "teacher", "teacher__profile")
        .prefetch_related(
            "course__tags",
            "course__instructors__instructor",
            "course__modules__lessons",
            "course__modules__assignments",
            "course__modules__quizzes",
        )
        .first()
    )
    if enrollment is None:
        return None

    course = enrollment.course
    course_progress = CourseProgress.objects.filter(
        student=student, course_id=course_id
    ).first()

    modules = list(course.modules.all())
    module_ids = [module.id for module in modules]
    lesson_ids = list(
        Lesson.objects.filter(module_id__in=module_ids).values_list("id", flat=True)
    )

    module_progress_map = {
        row.module_id: row
        for row in ModuleProgress.objects.filter(student=student, module_id__in=module_ids)
    }
    completed_lesson_ids = set(
        LessonProgress.objects.filter(
            student=student, lesson_id__in=lesson_ids, is_completed=True
        ).values_list("lesson_id", flat=True)
    )
    # Task 18 — computed once for the whole course rather than per module.
    module_lock_map = get_module_lock_map(student, course)
    # The sequential-playback chain runs across the whole course, so it is
    # computed once here rather than per module — asked module by module it
    # would unlock every module's first lesson.
    lesson_locks = course_lesson_locks(student, course)
    watched_lesson_ids = set(
        LessonProgress.objects.filter(
            student=student, lesson_id__in=lesson_ids, video_watched_at__isnull=False
        ).values_list("lesson_id", flat=True)
    )

    modules_data = []
    for module in modules:
        lessons = list(module.lessons.all())
        quizzes = list(module.quizzes.all())
        assignments = list(module.assignments.all())
        completed_lessons = sum(1 for lesson in lessons if lesson.id in completed_lesson_ids)
        module_progress = module_progress_map.get(module.id)
        modules_data.append(
            {
                "id": module.id,
                "title": module.title,
                "description": module.description,
                # The READ_AND_WATCH "what's inside this module" video — see
                # courses.Course.DeliveryMode. The portal's module accordion
                # reads it from here rather than from the course serializer
                # beside it, which carries no per-module rows.
                "overview_video_url": module.overview_video_url,
                "order": module.order,
                "is_locked": module.id in module_lock_map,
                "lock_info": module_lock_map.get(module.id),
                "completion_percentage": (
                    round(float(module_progress.completion_percentage), 2)
                    if module_progress
                    else 0
                ),
                "is_completed": bool(module_progress.is_completed) if module_progress else False,
                "lessons": [
                    {
                        "id": lesson.id,
                        "title": lesson.title,
                        "content_type": lesson.content_type,
                        "duration_minutes": lesson.duration_minutes,
                        "order": lesson.order,
                        "is_completed": lesson.id in completed_lesson_ids,
                        "video_watched": lesson.id in watched_lesson_ids,
                        "is_locked": bool(lesson_locks.get(lesson.id)),
                        "lock_info": lesson_locks.get(lesson.id),
                    }
                    for lesson in lessons
                ],
                "quizzes": [
                    {
                        "id": quiz.id,
                        "title": quiz.title,
                        "status": quiz.status,
                        "order": quiz.order,
                    }
                    for quiz in quizzes
                ],
                "assignments": [
                    {
                        "id": assignment.id,
                        "title": assignment.title,
                        "status": assignment.status,
                        "due_date": assignment.due_date,
                        "order": assignment.order,
                    }
                    for assignment in assignments
                ],
                "stats": {
                    "total_lessons": len(lessons),
                    "completed_lessons": completed_lessons,
                    "total_quizzes": len(quizzes),
                    "total_assignments": len(assignments),
                },
            }
        )

    total_lessons = len(lesson_ids)
    completed_lessons = len(completed_lesson_ids)
    total_quizzes = Quiz.objects.filter(course_id=course_id).count()
    completion_percentage = (
        round(float(course_progress.completion_percentage), 2) if course_progress else 0
    )

    return {
        "enrollment": {
            "id": enrollment.id,
            "status": enrollment.status,
            "enrolled_at": enrollment.enrolled_at,
            "completion_percentage": completion_percentage,
            "is_completed": bool(course_progress.is_completed) if course_progress else False,
            "teacher": (
                EnrollmentTeacherSerializer(
                    enrollment.teacher, context={"request": request}
                ).data
                if enrollment.teacher
                else None
            ),
        },
        "course": CourseDetailSerializer(course, context={"request": request}).data,
        "modules": modules_data,
        "stats": {
            "total_modules": len(modules),
            "completed_modules": sum(1 for module in modules_data if module["is_completed"]),
            "total_lessons": total_lessons,
            "completed_lessons": completed_lessons,
            "total_quizzes": total_quizzes,
            "completion_percentage": completion_percentage,
        },
    }


def remove_enrollment(enrollment):
    """Permanently removes a student's enrollment from a course.

    Also deletes all of the student's data scoped to that course — lesson,
    module, and course progress; learning activity; quiz attempts (and their
    answers/results); and assignment submissions (and their files) — so no
    orphaned records are left behind. EnrollmentHistory rows cascade with the
    enrollment itself.
    """
    student = enrollment.student
    course = enrollment.course

    with transaction.atomic():
        LessonProgress.objects.filter(student=student, lesson__module__course=course).delete()
        ModuleProgress.objects.filter(student=student, module__course=course).delete()
        CourseProgress.objects.filter(student=student, course=course).delete()
        LearningActivity.objects.filter(student=student, course=course).delete()
        QuizAttempt.objects.filter(student=student, quiz__course=course).delete()
        AssignmentSubmission.objects.filter(student=student, assignment__course=course).delete()
        enrollment.delete()


def get_visible_enrollments(course, user):
    """Active enrollments in a course visible to user — all for admins, only their own section for teachers."""
    enrollments = Enrollment.objects.filter(course=course, status=Enrollment.EnrollmentStatus.ACTIVE)
    if not user.is_admin:
        enrollments = enrollments.filter(teacher=user)
    return enrollments


def can_view_student_in_course(user, student_id, course):
    if user.is_admin:
        return Enrollment.objects.filter(student_id=student_id, course=course).exists()
    return Enrollment.objects.filter(student_id=student_id, course=course, teacher=user).exists()


def get_student_certificates(student):
    """The courses this student has finished, as the certificate prints them.

    Every field here is a fact about this student's own run through this
    course. A certificate is a claim about a person, so nothing is invented to
    fill a gap in the layout -- a course outside the client's pathways carries
    no pathway and no level, and `CertificateSheet` closes that gap rather
    than printing a placeholder.

    The date is `CourseProgress.completed_at`, stamped once by
    `progress.services._recompute_course_progress` the first time the course
    was finished and never moved afterwards -- not `updated_at`, which this
    used to send and which moves every time progress is recomputed, so a
    certificate's "date of completion" drifted forward each time the student
    opened a lesson. `updated_at` is kept only as the fallback for a row
    finished before that column was maintained.
    """
    completed = list(
        CourseProgress.objects.filter(student=student, is_completed=True)
        .select_related("course", "course__category")
        .order_by(F("completed_at").desc(nulls_last=True), "-updated_at")
    )
    course_ids = [progress.course_id for progress in completed]
    pathways = _certificate_pathway_names(course_ids)
    instructors = _certificate_instructor_names(student, course_ids)

    return [
        {
            "id": progress.id,
            "course": {
                "id": progress.course_id,
                "title": progress.course.title,
                "code": progress.course.code,
                "category": progress.course.category.name
                if progress.course.category_id
                else None,
                "pathway": pathways.get(progress.course_id, ""),
                "level": parse_level_label(progress.course.description),
            },
            "instructor": instructors.get(progress.course_id, ""),
            "completion_percentage": float(progress.completion_percentage),
            "completed_at": progress.completed_at or progress.updated_at,
        }
        for progress in completed
    ]


def _certificate_pathway_names(course_ids):
    """course id -> the catalog pathway it sits in.

    Read through `catalog_pathways()` like every other pathway-listing
    surface, so a student's own "build your own" bundle can never be printed
    on a certificate as though the programme had awarded it. A course that
    belongs to more than one pathway is named under the first in alphabetical
    order, which is arbitrary but stable -- the same certificate must not
    change its wording between two reads.
    """
    # Imported here rather than at module scope: `pathways.services` imports
    # `assign_teacher_for_course` from this module, so the two only resolve
    # one way round at import time.
    from pathways.services import catalog_pathways

    names = {}
    links = (
        PathwayCourse.objects.filter(
            course_id__in=course_ids, pathway__in=catalog_pathways()
        )
        .select_related("pathway")
        .order_by("pathway__name", "pathway_id")
    )
    for link in links:
        names.setdefault(link.course_id, link.pathway.name)
    return names


def _certificate_instructor_names(student, course_ids):
    """course id -> the name to print as instructor of record.

    The student's own enrolment names the teacher who was assigned to them,
    which is the person who actually taught this student and so the honest
    answer. A course enrolled before a teacher was assigned falls back to its
    lead instructor, and a course with neither prints a blank signature line
    rather than a name nobody can stand behind.
    """
    names = {}
    enrollments = Enrollment.objects.filter(
        student=student, course_id__in=course_ids, teacher__isnull=False
    ).select_related("teacher")
    for enrollment in enrollments:
        teacher = enrollment.teacher
        names[enrollment.course_id] = teacher.name or teacher.username

    missing = [course_id for course_id in course_ids if course_id not in names]
    if missing:
        links = (
            CourseInstructor.objects.filter(course_id__in=missing)
            .select_related("instructor")
            .order_by("-is_lead", "id")
        )
        for link in links:
            names.setdefault(
                link.course_id, link.instructor.name or link.instructor.username
            )
    return names


def purchase_courses(student, course_ids, referral_code=None):
    """Buys one or more courses outright and enrolls the student in each.

    This is the whole purchase path. It replaces the cart's checkout, which
    enrolled a student by draining their cart; courses are now bought one at a
    time from the portal, so the courses to buy are named directly instead of
    being read from a stored basket.

    Each course is handled independently and atomically — a course is either
    fully enrolled or left untouched, never a partial state — so one course
    failing (unpublished, no instructor yet) doesn't block the others. The
    three-way result mirrors the old checkout's, because the frontend tells
    the student a different thing about each outcome.

    There is no payment integration: the UI is explicit that this is a
    prototype checkout, and the only thing that happens here is the enrolment.
    """
    courses = list(Course.objects.filter(id__in=course_ids))
    found_ids = {course.id for course in courses}

    from marketing.services import MarketingError, redeem_referral_pass, referral_pass_for_purchase

    try:
        referral_pass = referral_pass_for_purchase(student, courses, referral_code)
    except MarketingError as exc:
        return {
            "enrolled": [],
            "already_enrolled": [],
            "failed": [
                {
                    "course_id": courses[0].id if courses else None,
                    "course_title": courses[0].title if courses else "",
                    "reason": str(exc),
                }
            ],
        }

    enrolled = []
    already_enrolled = []
    failed = [
        {
            "course_id": course_id,
            "course_title": "",
            "reason": "This course could not be found.",
        }
        for course_id in course_ids
        if course_id not in found_ids
    ]

    for course in courses:
        if course.status != Status.PUBLISHED:
            failed.append(
                {
                    "course_id": course.id,
                    "course_title": course.title,
                    "reason": "This course is no longer available for purchase.",
                }
            )
            continue

        existing = Enrollment.objects.filter(student=student, course=course).first()
        if existing is not None:
            # Membership may already have opened this course. Buying it keeps
            # the enrollment and clears the membership flag so expiry cannot
            # revoke a course the student paid for.
            updates = []
            if existing.status != Enrollment.EnrollmentStatus.ACTIVE:
                existing.status = Enrollment.EnrollmentStatus.ACTIVE
                updates.append("status")
            if existing.granted_by_membership:
                existing.granted_by_membership = False
                updates.append("granted_by_membership")
            if updates:
                existing.save(update_fields=updates + ["updated_at"])
            already_enrolled.append(
                {"course_id": course.id, "course_title": course.title}
            )
            continue

        teacher = assign_teacher_for_course(course)
        if teacher is None:
            failed.append(
                {
                    "course_id": course.id,
                    "course_title": course.title,
                    "reason": "This course doesn't have an instructor assigned yet.",
                }
            )
            continue

        try:
            with transaction.atomic():
                enrollment = Enrollment.objects.create(
                    student=student, course=course, teacher=teacher
                )
        except IntegrityError:
            # Lost a race with a second purchase of the same course in the
            # same instant. The desired end state (enrolled) already holds.
            already_enrolled.append(
                {"course_id": course.id, "course_title": course.title}
            )
            continue

        enrolled.append(
            {
                "course_id": course.id,
                "course_title": course.title,
                "enrollment_id": enrollment.id,
                "teacher": {"id": teacher.id, "name": teacher.name},
            }
        )
        if referral_pass is not None:
            redeem_referral_pass(referral_pass, course)
            referral_pass = None

    if enrolled:
        from marketing.retention import after_course_checkout

        after_course_checkout(student, enrolled)

    return {
        "enrolled": enrolled,
        "already_enrolled": already_enrolled,
        "failed": failed,
    }

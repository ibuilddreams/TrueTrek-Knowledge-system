from django.db import transaction

from progress.services import lesson_locks_for_courses

from .models import Lesson


class LessonReorderError(Exception):
    pass


def reorder_lessons(module_id, lessons_data):
    lesson_ids = [entry["lesson_id"] for entry in lessons_data]

    if len(lesson_ids) != len(set(lesson_ids)):
        raise LessonReorderError("Duplicate lesson ids are not allowed.")

    orders = [entry["order"] for entry in lessons_data]
    if len(orders) != len(set(orders)):
        raise LessonReorderError("Duplicate order values are not allowed.")

    existing_ids = set(Lesson.objects.filter(module_id=module_id).values_list("id", flat=True))
    if set(lesson_ids) != existing_ids:
        raise LessonReorderError(
            "Submitted lesson ids must exactly match the lessons belonging to this module."
        )

    with transaction.atomic():
        for entry in lessons_data:
            Lesson.objects.filter(pk=entry["lesson_id"], module_id=module_id).update(order=entry["order"])

    return (
        Lesson.objects.select_related("module", "module__course")
        .filter(module_id=module_id)
        .order_by("order")
    )


#: What a locked lesson must not hand over. Its title, its position and the
#: reason it is shut still travel — the rail draws them — but nothing a
#: student could read or play does.
LOCKED_LESSON_FIELDS = ("video_url", "file", "content_data")


def apply_student_lesson_locks(student, lessons, rows):
    """Redact the lessons this student has not reached yet, in place.

    Sequential playback is a rule about what a student may *have*, not only
    about which rows the portal draws: without this the next lesson's video
    is one API call away from anybody who can read the network tab. So the
    list endpoint answers a locked lesson with its title and the reason, and
    with no video, no file and no written content.

    Only ever applied to a student's own reading of the list. An instructor
    or an admin is looking at the course they own.
    """
    locks = lesson_locks_for_courses(
        student, {lesson.module.course_id for lesson in lessons}
    )
    for row in rows:
        lock = locks.get(row.get("id"))
        row["is_locked"] = bool(lock)
        row["lock_info"] = lock
        if lock:
            for field in LOCKED_LESSON_FIELDS:
                row[field] = None if field != "content_data" else ""
    return rows

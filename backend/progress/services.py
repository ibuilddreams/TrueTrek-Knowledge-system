from decimal import Decimal

from django.db import transaction
from django.utils import timezone

from common.models import Status
from lessons.models import Lesson
from modules.models import Module
from quizzes.models import Quiz, QuizAttempt, QuizResult

from .models import CourseProgress, LearningActivity, LessonProgress, ModuleProgress

# Task 18 (Phase 5) — a module-linked quiz failed this many times (with no
# later pass) locks every module ordered after it. Matches the requirement
# literally ("if a student fails a quiz twice"). The blocking quiz itself
# stays reachable, but after this many fails a *new* attempt is blocked
# until the student redoes that module's lessons (see quiz retake gate
# below) — no more unlimited blind retries.
MODULE_LOCK_FAILURE_THRESHOLD = 2

# One sitting + two Retakes = three attempts per cycle. After the third
# attempt without a pass, lessons reset and Retake stays closed until the
# student redoes the learning video / marks those lessons complete again.
MAX_QUIZ_ATTEMPTS_PER_CYCLE = 3
MAX_QUIZ_RETAKES_PER_CYCLE = MAX_QUIZ_ATTEMPTS_PER_CYCLE - 1

# Kept as an alias for older call sites / copy that spoke in "fails".
QUIZ_FAIL_RETAKE_THRESHOLD = MAX_QUIZ_ATTEMPTS_PER_CYCLE


def _completion_percentage(completed_items, total_items):
    if not total_items:
        return Decimal("0")
    return Decimal(str(round(completed_items / total_items * 100, 2)))


def _recompute_module_progress(student, module):
    total_lessons = Lesson.objects.filter(module=module).count()
    completed_lessons = LessonProgress.objects.filter(
        student=student, lesson__module=module, is_completed=True
    ).count()
    total_quizzes = Quiz.objects.filter(module=module, status=Status.PUBLISHED).count()
    completed_quizzes = (
        QuizResult.objects.filter(attempt__student=student, attempt__quiz__module=module)
        .values("attempt__quiz")
        .distinct()
        .count()
    )

    total_items = total_lessons + total_quizzes
    completed_items = completed_lessons + completed_quizzes
    is_completed = total_items > 0 and completed_items >= total_items

    existing = ModuleProgress.objects.filter(student=student, module=module).first()
    completed_at = existing.completed_at if existing else None
    if is_completed and not completed_at:
        completed_at = timezone.now()
    elif not is_completed:
        completed_at = None

    ModuleProgress.objects.update_or_create(
        student=student,
        module=module,
        defaults={
            "completion_percentage": _completion_percentage(completed_items, total_items),
            "is_completed": is_completed,
            "completed_at": completed_at,
        },
    )


def _recompute_course_progress(student, course):
    total_lessons = Lesson.objects.filter(module__course=course).count()
    completed_lessons = LessonProgress.objects.filter(
        student=student, lesson__module__course=course, is_completed=True
    ).count()
    total_quizzes = Quiz.objects.filter(course=course, status=Status.PUBLISHED).count()
    completed_quizzes = (
        QuizResult.objects.filter(attempt__student=student, attempt__quiz__course=course)
        .values("attempt__quiz")
        .distinct()
        .count()
    )

    total_items = total_lessons + total_quizzes
    completed_items = completed_lessons + completed_quizzes
    is_completed = total_items > 0 and completed_items >= total_items

    existing = CourseProgress.objects.filter(student=student, course=course).first()
    completed_at = existing.completed_at if existing else None
    if is_completed and not completed_at:
        completed_at = timezone.now()
    elif not is_completed:
        completed_at = None

    CourseProgress.objects.update_or_create(
        student=student,
        course=course,
        defaults={
            "completion_percentage": _completion_percentage(completed_items, total_items),
            "is_completed": is_completed,
            "completed_at": completed_at,
        },
    )


def mark_lesson_complete(student, lesson):
    module = lesson.module
    course = module.course

    with transaction.atomic():
        lesson_progress, _ = LessonProgress.objects.update_or_create(
            student=student,
            lesson=lesson,
            defaults={"is_completed": True, "completed_at": timezone.now()},
        )
        _recompute_module_progress(student, module)
        _recompute_course_progress(student, course)
        LearningActivity.objects.create(
            student=student,
            activity_type=LearningActivity.ActivityType.LESSON_VIEW,
            course=course,
            lesson=lesson,
        )

    return lesson_progress


def get_module_lock_map(student, course):
    """Task 18 (Phase 5) — computes which modules in `course` are currently
    locked for `student`, and why. Always recomputed live from real
    QuizAttempt/QuizResult data (never stored) — same "derived, never set
    directly" convention as ModuleProgress/CourseProgress above, so a lock
    can never go stale or need a separate invalidation step when the
    student retakes and passes the blocking quiz.

    A module becomes a "blocker" once it has a PUBLISHED, module-linked quiz
    the student has failed at least MODULE_LOCK_FAILURE_THRESHOLD times with
    no later pass. Every module ordered after the *earliest* such blocker is
    locked — not just the immediately-next one — since a student can't
    validly be progressing through a module whose prerequisite module they
    were never allowed into. The blocking module itself is never locked, so
    the student can keep reviewing its lessons (the "study guide" for this
    task, per its own content) and retrying the quiz.

    Course-level quizzes (module=None) don't gate module progression — there
    is no "next module" concept for them.

    Returns {module_id: lock_info_dict} — only for locked modules; an
    unlocked module simply doesn't appear as a key.
    """
    modules = list(Module.objects.filter(course=course).order_by("order", "id"))
    if not modules:
        return {}

    module_quizzes = list(
        Quiz.objects.filter(course=course, module__isnull=False, status=Status.PUBLISHED).select_related(
            "module"
        )
    )
    if not module_quizzes:
        return {}

    quiz_ids = [quiz.id for quiz in module_quizzes]
    result_rows = QuizResult.objects.filter(
        attempt__student=student, attempt__quiz_id__in=quiz_ids
    ).values("attempt__quiz_id", "is_passed")

    failed_counts = {}
    passed_quiz_ids = set()
    for row in result_rows:
        quiz_id = row["attempt__quiz_id"]
        if row["is_passed"]:
            passed_quiz_ids.add(quiz_id)
        else:
            failed_counts[quiz_id] = failed_counts.get(quiz_id, 0) + 1

    blocking_quiz = None
    for quiz in module_quizzes:
        if quiz.id in passed_quiz_ids:
            continue
        if failed_counts.get(quiz.id, 0) >= MODULE_LOCK_FAILURE_THRESHOLD:
            if blocking_quiz is None or quiz.module.order < blocking_quiz.module.order:
                blocking_quiz = quiz

    if blocking_quiz is None:
        return {}

    attempts_used = QuizAttempt.objects.filter(student=student, quiz=blocking_quiz).count()
    reason = (
        f"You've failed \"{blocking_quiz.title}\" too many times to continue past "
        f"\"{blocking_quiz.module.title}\". Review that module's lessons, then try again — "
        "each retry gives you a freshly generated set of questions."
    )
    lock_info = {
        "blocking_module_id": blocking_quiz.module_id,
        "blocking_module_title": blocking_quiz.module.title,
        "blocking_quiz_id": blocking_quiz.id,
        "blocking_quiz_title": blocking_quiz.title,
        "attempts_used": attempts_used,
        "reason": reason,
    }

    return {
        module.id: lock_info for module in modules if module.order > blocking_quiz.module.order
    }


def get_module_lock_info(student, module):
    """None if `module` is unlocked for `student`, else the lock_info dict
    from get_module_lock_map."""
    return get_module_lock_map(student, module.course).get(module.id)


def is_module_locked(student, module):
    return get_module_lock_info(student, module) is not None


def _lessons_for_quiz_review(quiz):
    """Lessons the student must redo before retrying `quiz` after fails."""
    if quiz.module_id:
        return list(Lesson.objects.filter(module_id=quiz.module_id).order_by("order", "id"))
    return list(
        Lesson.objects.filter(module__course_id=quiz.course_id).order_by(
            "module__order", "order", "id"
        )
    )


def count_quiz_failures_without_pass(student, quiz):
    """Failed graded results for this quiz while the student has never passed it.

    A later pass clears the retake gate entirely — practice retries after a
    pass are not blocked.
    """
    qs = QuizResult.objects.filter(attempt__student=student, attempt__quiz=quiz)
    if qs.filter(is_passed=True).exists():
        return 0
    return qs.filter(is_passed=False).count()


def quiz_has_ever_passed(student, quiz):
    return QuizResult.objects.filter(
        attempt__student=student, attempt__quiz=quiz, is_passed=True
    ).exists()


def lessons_completed_for_quiz_review(student, quiz):
    """True when every lesson tied to this quiz is marked complete again."""
    lessons = _lessons_for_quiz_review(quiz)
    if not lessons:
        # Nothing to re-watch — don't permanently lock the quiz.
        return True
    completed_ids = set(
        LessonProgress.objects.filter(
            student=student,
            lesson_id__in=[lesson.id for lesson in lessons],
            is_completed=True,
        ).values_list("lesson_id", flat=True)
    )
    return all(lesson.id in completed_ids for lesson in lessons)


def count_attempts_in_current_cycle(student, quiz):
    """Attempts since the student last finished this quiz's learning lessons.

    Completing all lessons starts (or restarts) a cycle of
    MAX_QUIZ_ATTEMPTS_PER_CYCLE sittings. After a full cycle without a pass,
    lessons are cleared; re-completing them opens a fresh cycle.
    """
    attempts = QuizAttempt.objects.filter(student=student, quiz=quiz)
    lessons = _lessons_for_quiz_review(quiz)
    if not lessons:
        return attempts.count()

    progresses = list(
        LessonProgress.objects.filter(
            student=student,
            lesson_id__in=[lesson.id for lesson in lessons],
            is_completed=True,
            completed_at__isnull=False,
        )
    )
    if len(progresses) < len(lessons):
        # Mid-redo: treat the spent cycle as full so Retake stays closed.
        return max(attempts.count(), MAX_QUIZ_ATTEMPTS_PER_CYCLE)

    review_at = max(row.completed_at for row in progresses)
    return attempts.filter(started_at__gte=review_at).count()


def reset_lessons_for_quiz_retry(student, quiz):
    """Clear lesson completion for this quiz's module/course so the student
    must re-open the learning video(s) before the next attempt.

    Called after a failed submit. Recomputes module/course progress so the
    curriculum ticks match what they still need to redo.
    """
    lessons = _lessons_for_quiz_review(quiz)
    if not lessons:
        return 0

    lesson_ids = [lesson.id for lesson in lessons]
    lessons = list(
        Lesson.objects.filter(id__in=lesson_ids).select_related("module", "module__course")
    )

    with transaction.atomic():
        updated = LessonProgress.objects.filter(
            student=student,
            lesson_id__in=lesson_ids,
            is_completed=True,
        ).update(is_completed=False, completed_at=None)

        modules = {lesson.module for lesson in lessons if lesson.module_id}
        for module in modules:
            _recompute_module_progress(student, module)
        course = quiz.course if quiz.course_id else None
        if course is not None:
            _recompute_course_progress(student, course)

    return updated


def get_quiz_retake_gate(student, quiz):
    """Whether the student may start another attempt, and why not if blocked.

    Rules (client Dec 2026):
    - 3 attempts per cycle (1 first sitting + 2 Retakes).
    - After the 3rd attempt without a pass: lessons clear and Retake stays
      closed until the learning video / lessons are completed again.
    - A pass clears the gate. In-progress resumes are never blocked here.
    """
    failed_count = count_quiz_failures_without_pass(student, quiz)
    passed = quiz_has_ever_passed(student, quiz)
    attempts_in_cycle = count_attempts_in_current_cycle(student, quiz)
    lessons_complete = lessons_completed_for_quiz_review(student, quiz)
    cycle_exhausted = (not passed) and attempts_in_cycle >= MAX_QUIZ_ATTEMPTS_PER_CYCLE
    blocked = cycle_exhausted and not lessons_complete
    # Still in a cycle: Retake while under the 3-attempt cap.
    can_retake = passed or (
        lessons_complete and attempts_in_cycle < MAX_QUIZ_ATTEMPTS_PER_CYCLE
    )
    if blocked:
        can_retake = False

    retakes_used = max(0, min(attempts_in_cycle - 1, MAX_QUIZ_RETAKES_PER_CYCLE))
    retakes_remaining = (
        MAX_QUIZ_RETAKES_PER_CYCLE
        if passed
        else max(0, MAX_QUIZ_RETAKES_PER_CYCLE - max(0, attempts_in_cycle - 1))
    )

    reason = ""
    if blocked:
        reason = (
            f"You've used all {MAX_QUIZ_ATTEMPTS_PER_CYCLE} attempts "
            f"({MAX_QUIZ_RETAKES_PER_CYCLE} retakes). Redo the learning lessons "
            "and video for this module, mark them complete, then try again."
        )

    return {
        "failed_count": failed_count,
        "fail_threshold": MAX_QUIZ_ATTEMPTS_PER_CYCLE,
        "max_attempts": MAX_QUIZ_ATTEMPTS_PER_CYCLE,
        "max_retakes": MAX_QUIZ_RETAKES_PER_CYCLE,
        "attempts_in_cycle": attempts_in_cycle,
        "retakes_used": retakes_used,
        "retakes_remaining": retakes_remaining,
        "requires_lesson_review": blocked,
        "lessons_complete": lessons_complete,
        "can_retake": can_retake,
        "blocked_after_fails": blocked,
        "reason": reason,
    }


def assert_quiz_retake_allowed(student, quiz):
    """Raise ValueError with a student-facing message when a new attempt is blocked."""
    gate = get_quiz_retake_gate(student, quiz)
    if not gate["can_retake"]:
        raise ValueError(
            gate["reason"]
            or "Redo the learning lessons for this quiz before starting another attempt."
        )
    return gate

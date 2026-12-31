from decimal import Decimal

from django.db import transaction
from django.db.models import Count
from django.utils import timezone

from assignments.models import Assignment, AssignmentSubmission
from common.models import Status
from lessons.models import Lesson
from modules.models import Module
from quizzes.models import Quiz, QuizAttempt, QuizResult

from .models import CourseProgress, LearningActivity, LessonProgress, ModuleProgress

# Task 18 (Phase 5) — a module-linked quiz failed this many times (with no
# later pass) locks every module ordered after it. Matches the requirement
# literally ("if a student fails a quiz twice"). The blocking quiz itself
# stays reachable so the student can rewatch its previous video and retry.
MODULE_LOCK_FAILURE_THRESHOLD = 2

# One sitting + two Retakes = three attempts per cycle. After the third
# attempt without a pass, the previous lesson video is cleared and Retake
# stays closed until that video is marked complete again. (Later modules
# still lock earlier, at MODULE_LOCK_FAILURE_THRESHOLD = 2 fails.)
MAX_QUIZ_ATTEMPTS_PER_CYCLE = 3
MAX_QUIZ_RETAKES_PER_CYCLE = MAX_QUIZ_ATTEMPTS_PER_CYCLE - 1

# Kept as an alias for older call sites / copy that spoke in "fails".
QUIZ_FAIL_RETAKE_THRESHOLD = MAX_QUIZ_ATTEMPTS_PER_CYCLE


def _completion_percentage(completed_items, total_items):
    if not total_items:
        return Decimal("0")
    return Decimal(str(round(completed_items / total_items * 100, 2)))


def _passed_quiz_count(student, quiz_ids):
    """How many of `quiz_ids` this student has ever passed.

    Three things about this are deliberate. It counts a **pass**, not an
    attempt: attempts are unlimited, so counting any settled attempt would
    have marked a course complete — and printed a certificate for it — for a
    student who failed every quiz in it. It counts "ever passed" rather than
    "the latest attempt passed", the same rule `quiz_has_ever_passed` reads
    the retake gate by, because a student who clears a quiz and then retakes
    it for a better mark has still cleared it. And it counts only over the
    published quiz ids the totals beside it were taken from, so a quiz that
    was passed and later unpublished can never push a percentage past 100.
    """
    if not quiz_ids:
        return 0
    return (
        QuizResult.objects.filter(
            attempt__student=student,
            attempt__quiz_id__in=quiz_ids,
            is_passed=True,
        )
        .values("attempt__quiz_id")
        .distinct()
        .count()
    )


def _graded_assignment_count(student, assignment_ids):
    """How many of `assignment_ids` this student has had **graded**.

    Graded, not submitted, and for the reason the quiz half counts a pass
    rather than an attempt: a course is finished when its work has been
    done *and* assessed, and handing a file in is only half of that. An
    assignment carries no pass mark — `total_marks` and nothing to clear —
    so GRADED is the whole of what "assessed" can mean here; a graded
    submission counts whatever the mark was.

    `grade_submission` is the single funnel that writes that status, for a
    teacher marking by hand and for the AI reviewer alike, so both move the
    figure. Resubmitting clears the grade (`submit_assignment` resets
    `status`, `marks` and `graded_at`), which correctly takes the assignment
    back out of the count until it is marked again. Counted only over the
    published assignment ids the totals beside it were taken from, so an
    assignment graded and later unpublished can never push a percentage
    past 100.
    """
    if not assignment_ids:
        return 0
    return AssignmentSubmission.objects.filter(
        student=student,
        assignment_id__in=assignment_ids,
        status=AssignmentSubmission.SubmissionStatus.GRADED,
    ).count()


def _recompute_module_progress(student, module):
    total_lessons = Lesson.objects.filter(module=module).count()
    completed_lessons = LessonProgress.objects.filter(
        student=student, lesson__module=module, is_completed=True
    ).count()
    quiz_ids = list(
        Quiz.objects.filter(module=module, status=Status.PUBLISHED).values_list("id", flat=True)
    )
    total_quizzes = len(quiz_ids)
    completed_quizzes = _passed_quiz_count(student, quiz_ids)
    assignment_ids = list(
        Assignment.objects.filter(module=module, status=Status.PUBLISHED).values_list(
            "id", flat=True
        )
    )
    total_assignments = len(assignment_ids)
    completed_assignments = _graded_assignment_count(student, assignment_ids)

    total_items = total_lessons + total_quizzes + total_assignments
    completed_items = completed_lessons + completed_quizzes + completed_assignments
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


def _recompute_course_progress(student, course, notify=True):
    total_lessons = Lesson.objects.filter(module__course=course).count()
    completed_lessons = LessonProgress.objects.filter(
        student=student, lesson__module__course=course, is_completed=True
    ).count()
    quiz_ids = list(
        Quiz.objects.filter(course=course, status=Status.PUBLISHED).values_list("id", flat=True)
    )
    total_quizzes = len(quiz_ids)
    completed_quizzes = _passed_quiz_count(student, quiz_ids)
    assignment_ids = list(
        Assignment.objects.filter(course=course, status=Status.PUBLISHED).values_list(
            "id", flat=True
        )
    )
    total_assignments = len(assignment_ids)
    completed_assignments = _graded_assignment_count(student, assignment_ids)

    total_items = total_lessons + total_quizzes + total_assignments
    completed_items = completed_lessons + completed_quizzes + completed_assignments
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
    # `notify=False` is the repair path only (manage.py recompute_progress):
    # re-deriving a figure that was already true months ago must not post a
    # backlog of milestone emails about it. Every live caller leaves it on.
    if notify:
        from marketing.services import evaluate_course_progress

        evaluate_course_progress(student, course)


def recompute_progress_for_quiz(student, quiz, notify=True):
    """Re-derive this student's module and course progress after one of their
    attempts at `quiz` was scored.

    A quiz counts towards both figures (see `_recompute_course_progress`), but
    until this existed nothing recomputed them when a quiz settled — only
    `mark_lesson_complete` did. A student who finished every lesson first and
    then passed every quiz was therefore left on the figure the last lesson
    wrote: all lessons and no quizzes, which on a six-module course with
    eighteen lessons and six quizzes is 18/24, a permanent 75% on a course
    they had finished. There was no way out of it from the student's side
    either, since the only thing that recomputes is completing a lesson and
    there were none left to complete.

    Hung off `QuizResult` in `progress/signals.py` rather than called from
    `quizzes.services`, because every path that settles an attempt's marks —
    the student's own submit, an expiry auto-finalising, and a teacher or the
    AI grader scoring one more short answer days later — writes that row,
    and because `quizzes/services.py` deliberately never imports from
    `progress` (see the note in `quizzes/views.py`).
    """
    with transaction.atomic():
        if quiz.module_id:
            _recompute_module_progress(student, quiz.module)
        _recompute_course_progress(student, quiz.course, notify=notify)


def recompute_progress_for_assignment(student, assignment, notify=True):
    """Re-derive this student's module and course progress after one of their
    submissions to `assignment` was written.

    Hung off `AssignmentSubmission` in `progress/signals.py` for the reason
    the quiz half is hung off `QuizResult`: every path that changes whether
    this assignment counts writes that row — the student handing work in, a
    teacher marking it, the AI reviewer marking it, and a resubmission
    clearing the grade again — and `assignments/services.py` does not import
    from `progress` any more than `quizzes/services.py` does.
    """
    with transaction.atomic():
        if assignment.module_id:
            _recompute_module_progress(student, assignment.module)
        _recompute_course_progress(student, assignment.course, notify=notify)


def recompute_student_course_progress(student, course, notify=True):
    """Re-derive every module figure in `course` for `student`, then the
    course figure itself. The repair path (manage.py recompute_progress) and
    the one call anything outside this module should need for a full rebuild.
    """
    with transaction.atomic():
        for module in Module.objects.filter(course=course):
            _recompute_module_progress(student, module)
        _recompute_course_progress(student, course, notify=notify)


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


def _lessons_queryset_for_quiz(quiz):
    if quiz.module_id:
        return Lesson.objects.filter(module_id=quiz.module_id)
    return Lesson.objects.filter(module__course_id=quiz.course_id)


def _previous_review_lesson(quiz):
    """The single lesson video the student must rewatch after a full cycle.

    Prefer the latest VIDEO ordered before this quiz in the same module
    (or course for a course-level quiz). If nothing is ordered before the
    quiz — common when the quiz sits at the end and shares coarse order —
    fall back to the module's / course's last VIDEO, then any last lesson.
    """
    qs = _lessons_queryset_for_quiz(quiz)
    prior = qs.filter(order__lt=quiz.order).order_by("-order", "-id")
    video = prior.filter(content_type=Lesson.ContentType.VIDEO).first()
    if video is not None:
        return video
    any_prior = prior.first()
    if any_prior is not None:
        return any_prior

    fallback = qs.order_by("-order", "-id")
    return (
        fallback.filter(content_type=Lesson.ContentType.VIDEO).first()
        or fallback.first()
    )


def _lessons_for_quiz_review(quiz):
    """Lesson(s) the student must redo before retrying `quiz` after fails.

    Product rule: rewatch the previous video above the quiz — not every
    lesson in the module.
    """
    lesson = _previous_review_lesson(quiz)
    return [lesson] if lesson is not None else []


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
        # No completed review baseline yet — either they never finished the
        # previous video, or reset_lessons_for_quiz_retry cleared it after a
        # spent cycle. Use the real attempt count; never invent a full cycle
        # (that was showing 3/3 + "used all attempts" on brand-new enrollments).
        return attempts.count()

    review_at = max(row.completed_at for row in progresses)
    return attempts.filter(started_at__gte=review_at).count()


def reset_lessons_for_quiz_retry(student, quiz):
    """Clear completion on the previous review video so the student must
    re-open and mark it complete before the next attempt.

    Called after a failed submit once the cycle is exhausted. Recomputes
    module/course progress so the curriculum ticks match what they still
    need to redo.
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

    Rules:
    - 3 attempts per cycle (1 first sitting + 2 Retakes).
    - After the 3rd attempt without a pass: the previous lesson video clears
      and Retake stays closed until that video is marked complete again.
    - Later modules lock earlier at MODULE_LOCK_FAILURE_THRESHOLD (2 fails)
      until a pass — separate from this retake cycle.
    - A pass clears the gate. In-progress resumes are never blocked here.
    """
    review_lessons = _lessons_for_quiz_review(quiz)
    failed_count = count_quiz_failures_without_pass(student, quiz)
    passed = quiz_has_ever_passed(student, quiz)
    attempts_in_cycle = count_attempts_in_current_cycle(student, quiz)
    lessons_complete = lessons_completed_for_quiz_review(student, quiz)
    cycle_exhausted = (not passed) and attempts_in_cycle >= MAX_QUIZ_ATTEMPTS_PER_CYCLE
    # Rewatch is required only after a spent cycle (lessons cleared). A new
    # student who hasn't watched the previous video yet must still be able to
    # take their first attempt — don't conflate that with mid-redo lockout.
    blocked = cycle_exhausted and not lessons_complete
    can_retake = passed or (
        (not blocked) and attempts_in_cycle < MAX_QUIZ_ATTEMPTS_PER_CYCLE
    )

    retakes_used = max(0, min(attempts_in_cycle - 1, MAX_QUIZ_RETAKES_PER_CYCLE))
    retakes_remaining = (
        MAX_QUIZ_RETAKES_PER_CYCLE
        if passed
        else max(0, MAX_QUIZ_RETAKES_PER_CYCLE - max(0, attempts_in_cycle - 1))
    )

    review_title = review_lessons[0].title if review_lessons else "the previous lesson video"
    reason = ""
    if blocked:
        reason = (
            f"You've used all {MAX_QUIZ_ATTEMPTS_PER_CYCLE} attempts "
            f"({MAX_QUIZ_RETAKES_PER_CYCLE} retakes). "
            f'Rewatch "{review_title}", mark it complete, then try again. '
            "Later lessons stay locked until you pass."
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
        "review_lesson_ids": [lesson.id for lesson in review_lessons],
        "review_lesson_titles": [lesson.title for lesson in review_lessons],
        "can_retake": can_retake,
        "blocked_after_fails": blocked,
        "reason": reason,
    }


# How many outstanding modules a gate's `reason` names before it stops
# listing them. A sentence carrying eleven module titles is one nobody reads;
# the full list travels beside it for a screen with room to render it.
FINAL_EXAM_REASON_MODULE_LIMIT = 3


def _course_module_completion(student, course):
    """`[(module, completed_items, total_items)]` for every module of
    `course`, in the order a student meets them.

    Counts exactly what `_recompute_module_progress` counts — every lesson of
    the module, its PUBLISHED quizzes (passed) and its PUBLISHED assignments
    (graded) — because the gate below and the progress ring beside it must
    agree about what "finished" means.

    **Derived live, never read off `ModuleProgress`**, which is the same rule
    `get_module_lock_map` follows and for the same reason: a stored row is
    written by whatever last recomputed it, and a student locked out of their
    own final exam by a figure that went stale has no way to clear it from
    their side. Live costs a fixed handful of queries for the whole course
    rather than one set per module, so a course with twenty modules is no
    dearer to answer than one with three.
    """
    modules = list(Module.objects.filter(course=course).order_by("order", "id"))
    if not modules:
        return []

    lesson_totals = {
        row["module_id"]: row["total"]
        for row in Lesson.objects.filter(module__course=course)
        .values("module_id")
        .annotate(total=Count("id"))
    }
    lessons_done = {
        row["lesson__module_id"]: row["total"]
        for row in LessonProgress.objects.filter(
            student=student, lesson__module__course=course, is_completed=True
        )
        .values("lesson__module_id")
        .annotate(total=Count("id"))
    }

    quiz_modules = dict(
        Quiz.objects.filter(module__course=course, status=Status.PUBLISHED).values_list(
            "id", "module_id"
        )
    )
    passed_quiz_ids = set(
        QuizResult.objects.filter(
            attempt__student=student,
            attempt__quiz_id__in=list(quiz_modules),
            is_passed=True,
        ).values_list("attempt__quiz_id", flat=True)
    )

    assignment_modules = dict(
        Assignment.objects.filter(
            module__course=course, status=Status.PUBLISHED
        ).values_list("id", "module_id")
    )
    graded_assignment_ids = set(
        AssignmentSubmission.objects.filter(
            student=student,
            assignment_id__in=list(assignment_modules),
            status=AssignmentSubmission.SubmissionStatus.GRADED,
        ).values_list("assignment_id", flat=True)
    )

    quiz_totals, quizzes_done = {}, {}
    for quiz_id, module_id in quiz_modules.items():
        quiz_totals[module_id] = quiz_totals.get(module_id, 0) + 1
        if quiz_id in passed_quiz_ids:
            quizzes_done[module_id] = quizzes_done.get(module_id, 0) + 1

    assignment_totals, assignments_done = {}, {}
    for assignment_id, module_id in assignment_modules.items():
        assignment_totals[module_id] = assignment_totals.get(module_id, 0) + 1
        if assignment_id in graded_assignment_ids:
            assignments_done[module_id] = assignments_done.get(module_id, 0) + 1

    rows = []
    for module in modules:
        total = (
            lesson_totals.get(module.id, 0)
            + quiz_totals.get(module.id, 0)
            + assignment_totals.get(module.id, 0)
        )
        completed = (
            lessons_done.get(module.id, 0)
            + quizzes_done.get(module.id, 0)
            + assignments_done.get(module.id, 0)
        )
        # Clamped for the same reason `_passed_quiz_count` counts only over the
        # ids its total was taken from: a figure that can exceed its own total
        # would quietly open a gate that should be shut.
        rows.append((module, min(completed, total), total))
    return rows


def get_final_exam_gate(student, quiz):
    """Whether this student may sit `quiz`, and what is left if not.

    `None` for anything that is not a final exam, so a caller can annotate a
    mixed list of quizzes without asking first.

    The rule is the plain one: a final exam is sat **after the course**, so it
    opens once every module of that course is finished — finished meaning what
    it means everywhere else here (its lessons completed, its published
    quizzes passed, its published assignments graded).

    Two things it deliberately does not do. **An empty module cannot be
    finished, so it is not counted** — `_recompute_module_progress` leaves a
    module with nothing in it at `is_completed=False` for ever, and gating on
    that would shut a course's exam permanently because somebody created a
    module and never filled it. And it **says nothing about course-level
    work**: an assignment that belongs to no module is not part of any module
    to finish, and holding the exam on one would be a rule nobody was told.
    """
    if not quiz.is_final_exam or not quiz.course_id:
        return None

    rows = [
        (module, completed, total)
        for module, completed, total in _course_module_completion(student, quiz.course)
        if total > 0
    ]
    outstanding = [module for module, completed, total in rows if completed < total]

    modules_total = len(rows)
    modules_completed = modules_total - len(outstanding)
    can_start = not outstanding

    reason = ""
    if outstanding:
        named = [module.title for module in outstanding[:FINAL_EXAM_REASON_MODULE_LIMIT]]
        hidden = len(outstanding) - len(named)
        listed = ", ".join(f'"{title}"' for title in named)
        if hidden:
            listed += f" and {hidden} more"
        reason = (
            "The final exam opens once you've finished every module in this course. "
            f"You've finished {modules_completed} of {modules_total}. "
            f"Still to finish: {listed}."
        )

    return {
        "can_start": can_start,
        "modules_total": modules_total,
        "modules_completed": modules_completed,
        "remaining_module_ids": [module.id for module in outstanding],
        "remaining_module_titles": [module.title for module in outstanding],
        "reason": reason,
    }


def assert_final_exam_allowed(student, quiz):
    """Raise ValueError with a student-facing message when the course's
    modules are not finished yet. A no-op for every other quiz."""
    gate = get_final_exam_gate(student, quiz)
    if gate is not None and not gate["can_start"]:
        raise ValueError(
            gate["reason"]
            or "Finish every module in this course before sitting the final exam."
        )
    return gate


def assert_quiz_retake_allowed(student, quiz):
    """Raise ValueError with a student-facing message when a new attempt is blocked."""
    gate = get_quiz_retake_gate(student, quiz)
    if not gate["can_retake"]:
        raise ValueError(
            gate["reason"]
            or "Redo the learning lessons for this quiz before starting another attempt."
        )
    return gate

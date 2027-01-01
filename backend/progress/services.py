from decimal import Decimal

from django.db import transaction
from django.db.models import Count
from django.utils import timezone

from assignments.models import Assignment, AssignmentSubmission
from common.models import Status
from lessons.models import Lesson
from modules.models import Module
from quizzes.models import Quiz, QuizAttempt, QuizResult

from .models import (
    CourseProgress,
    LearningActivity,
    LessonProgress,
    ModuleProgress,
    ModuleRecapReview,
)

# Task 18 (Phase 5) — a module-linked quiz failed this many times (with no
# later pass) locks every module ordered after it. Matches the requirement
# literally ("if a student fails a quiz twice"). The blocking quiz itself
# stays reachable so the student can rewatch its previous video and retry.
MODULE_LOCK_FAILURE_THRESHOLD = 2

# One sitting + two Retakes = three attempts per cycle. After the third
# attempt without a pass, the previous lesson video is cleared and Retake
# stays closed until that video is marked complete again and the module recap
# has been read. (Later modules still lock earlier, at
# MODULE_LOCK_FAILURE_THRESHOLD = 2 fails.)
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


def quiz_review_baseline(student, quiz):
    """When this student last finished the *whole* review step for `quiz`, or
    None if they have not.

    The review step is two halves and a cycle only re-opens once both are
    done: the previous lesson video rewatched and marked complete, and the
    module recap read (`modules/recap.py`).

    The baseline is the **earlier** of the two, which is not the obvious
    choice and is the whole of what makes the gate hold. Take a student who
    read the recap a fortnight ago, spent three attempts, and has now
    rewatched the video: counting from the later half (the rewatch) would
    leave those three attempts behind the line and hand them a fresh cycle on
    the strength of a read that happened before they failed anything. Counting
    from the earlier half keeps every attempt that happened between the two in
    the cycle, so a cycle can only reset once *both* halves have been done
    since its last sitting.

    None means "no baseline": either half outstanding, or a student who has
    simply never needed one. Callers read that as "count every attempt", which
    is what keeps a brand-new enrolment from being handed an invented full
    cycle and what holds a spent one shut until the review is actually done.
    """
    lesson_at = None
    lessons = _lessons_for_quiz_review(quiz)
    if lessons:
        progresses = list(
            LessonProgress.objects.filter(
                student=student,
                lesson_id__in=[lesson.id for lesson in lessons],
                is_completed=True,
                completed_at__isnull=False,
            )
        )
        if len(progresses) < len(lessons):
            # Either they never finished the previous video, or
            # reset_lessons_for_quiz_retry cleared it after a spent cycle.
            return None
        lesson_at = max(row.completed_at for row in progresses)

    if module_recap_required_for(quiz):
        recap_at = module_recap_reviewed_at(student, quiz.module)
        if recap_at is None:
            return None
        return min(lesson_at, recap_at) if lesson_at is not None else recap_at

    return lesson_at


def count_attempts_in_current_cycle(student, quiz):
    """Attempts since the student last finished this quiz's review step.

    Finishing it starts (or restarts) a cycle of MAX_QUIZ_ATTEMPTS_PER_CYCLE
    sittings. After a full cycle without a pass, the previous video's
    completion is cleared and the recap has to be read again; doing both opens
    a fresh cycle.
    """
    attempts = QuizAttempt.objects.filter(student=student, quiz=quiz)
    baseline = quiz_review_baseline(student, quiz)
    if baseline is None:
        return attempts.count()
    return attempts.filter(started_at__gte=baseline).count()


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


def mark_module_recap_reviewed(student, module):
    """Record that this student has just read `module`'s recap.

    Rewrites the one row rather than appending, because the only question
    asked of it is *when they last read it* — see `ModuleRecapReview`.
    """
    review, _ = ModuleRecapReview.objects.update_or_create(
        student=student, module=module, defaults={"reviewed_at": timezone.now()}
    )
    return review


def module_recap_reviewed_at(student, module):
    if module is None:
        return None
    return (
        ModuleRecapReview.objects.filter(student=student, module=module)
        .values_list("reviewed_at", flat=True)
        .first()
    )


def module_recap_required_for(quiz):
    """Whether this quiz's retake gate asks for a module recap at all.

    Two quizzes are exempt and for different reasons. A **course-level quiz**
    — the final exam among them — covers material no single module holds, and
    has a gate of its own (`get_final_exam_gate`). And a module with **no
    lessons in it** has no recap to read: asking somebody to revise an empty
    page would be a gate with nothing behind it and no way through.
    """
    if not quiz.module_id:
        return False
    return Lesson.objects.filter(module_id=quiz.module_id).exists()


def recap_reviewed_since_last_attempt(student, quiz):
    """Has the student been back through the module recap since they last sat
    this quiz?

    Three rules, each of them load-bearing.

    **A quiz that asks for no recap is never held on one** — see
    `module_recap_required_for`.

    **Reading it before the attempts does not count.** The recap re-opens a
    spent cycle because the student went back through the material *knowing
    what they got wrong*; a page opened a fortnight earlier, before the first
    sitting, is not that. So the read has to be later than the last attempt
    they started.

    **A student with no attempts has nothing to clear**, which is what keeps a
    first sitting from asking for revision of material nobody has been tested
    on yet.
    """
    if not module_recap_required_for(quiz):
        return True

    last_attempt_at = (
        QuizAttempt.objects.filter(student=student, quiz=quiz)
        .order_by("-started_at")
        .values_list("started_at", flat=True)
        .first()
    )
    if last_attempt_at is None:
        return True

    reviewed_at = module_recap_reviewed_at(student, quiz.module)
    return bool(reviewed_at and reviewed_at > last_attempt_at)


#: A video lesson counts as watched — and so completes, and opens the next
#: lesson — on either of two things: this much of it actually played, or the
#: playhead reaching the end however it got there. The second is deliberate:
#: skipping forward in ten- and thirty-second jumps is a normal way through a
#: video, and a gate that refused those students forever would be a worse
#: problem than the one it solves.
#:
#: Nine tenths rather than all of it, so a student watching straight through
#: never waits at the finish.
#:
#: **These numbers are read here but measured in the browser**
#: (`frontend/src/constants/lessons.js`), which is the only place that can see
#: a video play. This module writes the percentage into the lock's own
#: message, so the two must stay in step.
LESSON_WATCHED_RATIO = 0.9

#: How close to the end counts as the end, and the floor under the ratio on a
#: short clip — the client's original "two or three seconds before the
#: current one ends".
VIDEO_UNLOCK_SECONDS_BEFORE_END = 3


def mark_lesson_video_watched(student, lesson):
    """Record that this student watched `lesson`'s video, and complete it.

    **Watching a video lesson is what completes it.** There is no longer a
    "Mark as complete" button on one: the student has watched the thing the
    lesson is, and asking them to confirm it afterwards is a second action for
    something already known. Lessons that are *not* video keep the button,
    because nothing measures reading.

    The watch timestamp is write-once — a rewatch does not move it, and
    `reset_lessons_for_quiz_retry` clears completion without touching it, so
    failing a quiz makes somebody rewatch a video without re-locking the
    lessons after it.
    """
    progress, _ = LessonProgress.objects.get_or_create(student=student, lesson=lesson)
    if progress.video_watched_at is None:
        progress.video_watched_at = timezone.now()
        progress.save(update_fields=["video_watched_at", "updated_at"])
    # Completing recomputes the module and course percentages, so it is done
    # through the one function that knows how (never by writing the flag here).
    return mark_lesson_complete(student, lesson)


def gates_the_next_lesson(lesson):
    """Whether this lesson has to be watched before the next one opens.

    **Only an uploaded video gates.** A lesson carrying a link is usually a
    YouTube or Vimeo embed, which plays inside an iframe this app cannot see
    into — there is no way to know whether it was watched, and locking a
    student behind something we cannot watch them do is a trap with no way
    out. A linked video therefore opens the next lesson straight away. The
    catalog's own filmed lessons are uploads, which is the case this is for.
    """
    return bool(lesson.content_type == Lesson.ContentType.VIDEO and lesson.file)


def _lesson_sequence_key(lesson):
    """The order a student meets lessons in: by module, then within it.

    `module.order` first, so the chain runs across the whole course rather
    than restarting at each module — the first lesson of module 2 waits on
    the last lesson of module 1.
    """
    module = lesson.module
    return (module.order, module.id, lesson.order, lesson.id)


def lesson_locks_for_courses(student, course_ids):
    """`{lesson_id: lock_info or None}` across several courses at once.

    Each course is chained on its own — a lesson can only ever wait on
    another lesson of the same course — so the lessons are grouped before the
    rule is applied. One query for the lot, which is what lets a list
    endpoint serving a page of lessons from several courses answer without a
    round trip each.
    """
    course_ids = list(course_ids)
    if not course_ids:
        return {}

    by_course = {}
    for lesson in Lesson.objects.filter(
        module__course_id__in=course_ids
    ).select_related("module"):
        by_course.setdefault(lesson.module.course_id, []).append(lesson)

    locks = {}
    for lessons in by_course.values():
        locks.update(lesson_lock_map(student, lessons))
    return locks


def course_lesson_locks(student, course):
    """`lesson_lock_map` over every lesson of `course`, in the order a student
    meets them. The one call a caller wants: the chain is course-wide, so
    asking it module by module would unlock each module's first lesson."""
    return lesson_locks_for_courses(student, [getattr(course, "pk", course)])


def lesson_lock_map(student, lessons):
    """`{lesson_id: lock_info or None}` for a run of lessons, in order.

    The rule is a chain: a video lesson holds everything after it until it has
    been watched (which is also what completes it). `lessons` should be every
    lesson of the course — the chain does not restart at a module boundary,
    so the first lesson of a module waits on the last lesson of the one
    before it. The course's very first lesson is always open, and a lesson
    that is not a gating video never holds anything up.

    **Ground already covered stays open.** Anything at or before the furthest
    lesson the student has finished is never locked — which is what keeps a
    student who was partway through a course before this existed from finding
    the lessons behind them shut.
    """
    ordered = sorted(lessons, key=_lesson_sequence_key)
    if not ordered:
        return {}

    progress = {
        row.lesson_id: row
        for row in LessonProgress.objects.filter(
            student=student, lesson_id__in=[lesson.id for lesson in ordered]
        )
    }

    def satisfied(lesson):
        row = progress.get(lesson.id)
        return bool(row and (row.is_completed or row.video_watched_at))

    reached_index = -1
    for index, lesson in enumerate(ordered):
        if satisfied(lesson):
            reached_index = index

    locks = {}
    blocker = None
    for index, lesson in enumerate(ordered):
        locks[lesson.id] = (
            {
                "reason": (
                    f'Watch "{blocker.title}" first — the next lesson opens once '
                    f"{int(LESSON_WATCHED_RATIO * 100)}% of it has played, or as "
                    "soon as you reach the end."
                ),
                "blocked_by_lesson_id": blocker.id,
                "blocked_by_lesson_title": blocker.title,
            }
            if blocker is not None
            else None
        )

        # Only a lesson the student has actually arrived at can hold up the
        # ones after it. An unwatched video *behind* their furthest finished
        # lesson is ground they have already covered — blocking on it would
        # shut a student out of the lesson they were about to take next
        # because of one they sat through before any of this existed.
        if (
            blocker is None
            and index > reached_index
            and gates_the_next_lesson(lesson)
            and not satisfied(lesson)
        ):
            blocker = lesson

    return locks


def get_quiz_retake_gate(student, quiz):
    """Whether the student may start another attempt, and why not if blocked.

    Rules:
    - 3 attempts per cycle (1 first sitting + 2 Retakes).
    - After the 3rd attempt without a pass: the previous lesson video clears,
      and Retake stays closed until that video is marked complete again *and*
      the module recap — every lesson summarised plus the cheat sheet drawn
      from them — has been read (`modules/recap.py`). Both halves, because a
      fourth attempt on material nobody has been back through teaches nothing;
      reading it opens a fresh cycle of 3.
    - Later modules lock earlier at MODULE_LOCK_FAILURE_THRESHOLD (2 fails)
      until a pass — separate from this retake cycle.
    - A pass clears the gate. In-progress resumes are never blocked here.
    """
    review_lessons = _lessons_for_quiz_review(quiz)
    failed_count = count_quiz_failures_without_pass(student, quiz)
    passed = quiz_has_ever_passed(student, quiz)
    attempts_in_cycle = count_attempts_in_current_cycle(student, quiz)
    lessons_complete = lessons_completed_for_quiz_review(student, quiz)
    recap_reviewed = recap_reviewed_since_last_attempt(student, quiz)
    cycle_exhausted = (not passed) and attempts_in_cycle >= MAX_QUIZ_ATTEMPTS_PER_CYCLE
    # Rewatch and re-read are required only after a spent cycle (lessons
    # cleared). A new student who hasn't watched the previous video yet must
    # still be able to take their first attempt — don't conflate that with
    # mid-redo lockout.
    needs_rewatch = cycle_exhausted and not lessons_complete
    # The second half of the same idea: watch it again, then read the module
    # back — the summary of every lesson and the cheat sheet drawn from them
    # (`modules/recap.py`). A fourth attempt straight after three failures on
    # material nobody has been back through teaches nothing.
    needs_recap = cycle_exhausted and not recap_reviewed
    blocked = needs_rewatch or needs_recap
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
        # Names only what is actually outstanding: a student who has already
        # rewatched the video and is held on the recap must not be told to go
        # and do the thing they have just done.
        steps = []
        if needs_rewatch:
            steps.append(f'rewatch "{review_title}" and mark it complete')
        if needs_recap:
            steps.append("read the module recap — every lesson summarised, plus the cheat sheet")
        reason = (
            f"You've used all {MAX_QUIZ_ATTEMPTS_PER_CYCLE} attempts "
            f"({MAX_QUIZ_RETAKES_PER_CYCLE} retakes). "
            f"To open another {MAX_QUIZ_ATTEMPTS_PER_CYCLE}, {' and '.join(steps)}. "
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
        "requires_lesson_review": needs_rewatch,
        "lessons_complete": lessons_complete,
        "review_lesson_ids": [lesson.id for lesson in review_lessons],
        "review_lesson_titles": [lesson.title for lesson in review_lessons],
        # The recap half of the same gate. `recap_module_id` is what the
        # portal opens the recap screen with, and is null for a course-level
        # quiz, which is never gated on one.
        "requires_recap_review": needs_recap,
        "recap_reviewed": recap_reviewed,
        "recap_module_id": quiz.module_id,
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

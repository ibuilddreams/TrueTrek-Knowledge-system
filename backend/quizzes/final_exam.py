"""The course's final exam: one paper sampled from its modules' own quizzes.

A final exam is an ordinary `Quiz` row carrying `is_final_exam=True` and no
module — the course-level quiz this codebase has always allowed. Nothing
about sitting it, grading it, reviewing it or counting it towards progress
is special, and deliberately so: there is no second kind of attempt, no
second grading path and no branch in `progress`. What *is* its own is where
the questions come from. It authors none, and every attempt is sampled from
the template questions of the course's published, module-linked quizzes.

Four properties are the feature rather than details of it, and an edit that
drops one changes what the exam is.

**It covers the modules rather than re-running one of them.** Questions are
dealt round-robin across the source quizzes — every quiz contributes one
before any contributes a second — so a twenty-question exam over six module
quizzes takes three or four from each instead of emptying the first two.
Which quizzes get the extra question (and, when a course has more module
quizzes than the exam has questions, which miss out altogether) is drawn
from the attempt's own seed, so it is different each sitting rather than
always the last few on the list.

**It is a sample, not a reprint.** `Quiz.number_of_questions` is the whole
paper — `FINAL_EXAM_MIN_QUESTIONS`..`FINAL_EXAM_MAX_QUESTIONS`, its own
bounds and not the per-quiz ones — drawn from a pool that is normally
several times that size. That is what makes sitting the exam different from
re-reading the module quizzes, and it is why `publish_quiz` refuses an exam
whose pool is smaller than the paper it advertises.

**Each attempt owns its questions.** The sampled rows are *copied* onto the
attempt (`Question.attempt`, the same attempt-scoped shape an AI-regenerated
retry already uses) rather than pointed at. Copying is what lets
`services._resolve_answer_entry` keep its rule that a submitted question
belongs to the quiz being sat, and it is what freezes the paper: editing or
deleting a module quiz's question afterwards cannot rewrite an exam somebody
has already sat, and unpublishing its quiz cannot empty one in progress. A
retake re-samples, so it is a genuinely different paper rather than the same
one in a new order.

**Nothing here calls an AI provider.** A retry on an ordinary quiz generates
a fresh set (`quizzes/ai_generation.py`) because there is nowhere else for
one to come from; an exam already has a pool, so a retake costs nothing, can
never fail with a 503, and is not throttled as a paid call in
`StartQuizAttemptView`.
"""

from django.db.models import Count

from common.models import Status

from .models import Choice, Question, Quiz
from .randomization import shuffled

# What a student is told when the exam has nothing to draw on — every module
# quiz is still a draft, or the published ones hold no questions. Said in
# terms of the course rather than of this app's internals, because the person
# reading it is sitting an exam, not maintaining one.
EMPTY_POOL_MESSAGE = (
    "This final exam has no questions yet — its course's module quizzes are "
    "still being prepared. Please try again later."
)


def source_quizzes(exam):
    """The quizzes this exam draws on: every PUBLISHED, module-linked quiz of
    its course, in the order a student meets them.

    Published only, for the reason `progress` counts published quizzes only —
    a draft quiz is work in progress and its questions may not be answerable
    yet (`publish_quiz` is what checks each has a correct option). Module-linked
    only, so the exam cannot draw on itself or on another course-level quiz.
    """
    return list(
        Quiz.objects.filter(
            course_id=exam.course_id,
            module__isnull=False,
            status=Status.PUBLISHED,
        ).order_by("module__order", "order", "id")
    )


def source_quiz_count(exam):
    return (
        Quiz.objects.filter(
            course_id=exam.course_id,
            module__isnull=False,
            status=Status.PUBLISHED,
        )
        .values("id")
        .count()
    )


def _pool_filter(course_ids):
    """Every question a final exam on one of `course_ids` may draw on.

    `attempt__isnull=True` is the template set — the questions a teacher
    authored or AI course generation wrote. The attempt-scoped rows beside
    them belong to one student's one sitting (an AI retry, or an earlier
    final exam paper) and must never be dealt back out to anybody.
    """
    return Question.objects.filter(
        quiz__course_id__in=course_ids,
        quiz__module__isnull=False,
        quiz__status=Status.PUBLISHED,
        attempt__isnull=True,
    )


def pool_counts_by_course(course_ids):
    """{course_id: how many questions a final exam there could draw on}, in one
    query — so a student's quiz list can price every one of their courses'
    exams without a round trip each."""
    course_ids = list(course_ids)
    if not course_ids:
        return {}
    rows = _pool_filter(course_ids).values("quiz__course_id").annotate(total=Count("id"))
    return {row["quiz__course_id"]: row["total"] for row in rows}


def pool_question_count(exam):
    return pool_counts_by_course([exam.course_id]).get(exam.course_id, 0)


def questions_per_attempt(exam, pool_count=None):
    """How many questions this exam's next paper will actually hold.

    The configured count, or the whole pool when the pool is smaller. A
    published exam's pool was at least its configured count at the moment it
    was published (`services.publish_quiz`), but a module quiz can be
    unpublished or have questions deleted afterwards — and a short paper the
    student is told about up front is better than refusing them the exam. It
    still scores correctly either way, because `_quiz_total_marks` reads the
    attempt's own question set rather than the quiz's configured one.

    Pass `pool_count` to reuse a count already in hand.
    """
    if pool_count is None:
        pool_count = pool_question_count(exam)
    return min(exam.number_of_questions, pool_count)


def _pool_by_source_quiz(exam):
    """The exam's pool as one list of questions per source quiz, quizzes with
    nothing to offer left out, each question carrying its choices."""
    quizzes = source_quizzes(exam)
    if not quizzes:
        return []

    grouped = {quiz.id: [] for quiz in quizzes}
    questions = (
        _pool_filter([exam.course_id])
        .filter(quiz_id__in=list(grouped))
        .prefetch_related("choices")
        .order_by("quiz_id", "order", "id")
    )
    for question in questions:
        grouped[question.quiz_id].append(question)

    return [grouped[quiz.id] for quiz in quizzes if grouped[quiz.id]]


def sample_questions(exam, seed):
    """This exam's paper for one sitting: up to `questions_per_attempt(exam)`
    questions, dealt round-robin across the source quizzes.

    `seed` is the attempt's own `question_seed`, so two sittings of one exam —
    and two students sitting it at the same moment — get different papers. It
    shuffles twice, under separate namespaces: the source quizzes among
    themselves (which decides who contributes the odd question out, and who is
    dropped entirely when there are more quizzes than questions) and each
    quiz's own questions (which decides *which* of them it contributes).

    Returns the questions themselves, unsaved and unmodified — the caller
    copies them onto an attempt. Empty when the course has no published module
    quiz holding a question, which is the one state that refuses a sitting.
    """
    groups = _pool_by_source_quiz(exam)
    if not groups:
        return []

    groups = shuffled(
        seed,
        groups,
        key=lambda group: group[0].quiz_id,
        namespace="final-exam:quizzes",
    )
    groups = [
        shuffled(
            seed,
            group,
            key=lambda question: question.pk,
            # Namespaced per source quiz, or every quiz would hand over the
            # questions sitting at the same offsets in its own list.
            namespace=f"final-exam:questions:{group[0].quiz_id}",
        )
        for group in groups
    ]

    target = min(exam.number_of_questions, sum(len(group) for group in groups))
    picked = []
    depth = 0
    # One pass per round: the nth question from every quiz that still has one,
    # until the paper is full. `depth` can only reach the longest group's
    # length, and `target` never exceeds the pool, so this always terminates.
    while len(picked) < target:
        for group in groups:
            if depth >= len(group):
                continue
            picked.append(group[depth])
            if len(picked) == target:
                break
        depth += 1

    return picked


def copy_questions_onto_attempt(attempt, questions):
    """Write `questions` onto `attempt` as its own paper.

    Copies rather than references — see this module's docstring. Must run
    inside the transaction that creates the attempt, so a half-dealt paper
    can never outlive the failure that interrupted it.

    `grading_notes` travels with the question because it is the guidance the
    AI short-answer grader reads (`quizzes/ai_grading.py`): a short answer
    sampled onto an exam has to be marked against what its author wrote, not
    against nothing.
    """
    for order, source in enumerate(questions, start=1):
        question = Question.objects.create(
            quiz_id=attempt.quiz_id,
            attempt=attempt,
            text=source.text,
            question_type=source.question_type,
            marks=source.marks,
            grading_notes=source.grading_notes,
            order=order,
        )
        Choice.objects.bulk_create(
            [
                Choice(question=question, text=choice.text, is_correct=choice.is_correct)
                # By pk, which is the authored order in practice. The order a
                # student actually sees is the attempt's own
                # (`services.get_attempt_question_set`); this only decides what
                # an unshuffled read falls back to.
                for choice in sorted(source.choices.all(), key=lambda choice: choice.pk)
            ]
        )
    return len(questions)

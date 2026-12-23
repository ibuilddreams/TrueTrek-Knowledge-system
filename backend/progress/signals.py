"""Keeps a student's stored module/course progress in step with the quiz
results that feed it.

`ModuleProgress`/`CourseProgress` are derived rows, but they are derived at
write time rather than on read, so something has to recompute them whenever
one of their inputs moves. Lessons do that themselves, inside
`mark_lesson_complete`. The other two halves of the formula could not:
neither `quizzes/services.py` nor `assignments/services.py` imports from
`progress` (the note in `quizzes/views.py` spells that rule out), so there
was nowhere for them to call from and the quiz half simply never landed — a
course whose lessons were all finished stayed on the percentage the last
lesson wrote, however many of its quizzes the student went on to pass.

Two `post_save` receivers close that without either app importing the other,
and each catches every path that moves its half at once:

* `QuizResult` — written by everything that settles an attempt's marks,
  since all of it funnels through `quizzes.services._recompute_quiz_result`:
  the student's own submit, an expiry auto-finalising, and a teacher or the
  AI grader scoring one more short answer days later.
* `AssignmentSubmission` — written by the student handing work in, by a
  teacher or the AI reviewer grading it (both through
  `assignments.services.grade_submission`), and by a resubmission, which
  clears the grade and so takes the assignment back out of the count.

It is the same shape `tiers/signals.py` already uses to hang tier progress
off `CourseProgress`.

There is deliberately **no `post_delete` twin** for either. `enrollments.
services.remove_enrollment` deletes a student's `CourseProgress` *before* it
deletes their `QuizAttempt` and submission rows, so a receiver firing on
those cascaded deletions would recreate the very progress rows that function
had just removed.
"""

from django.db.models.signals import post_save
from django.dispatch import receiver

from assignments.models import AssignmentSubmission
from quizzes.models import QuizResult

from .services import recompute_progress_for_assignment, recompute_progress_for_quiz


@receiver(post_save, sender=QuizResult, dispatch_uid="progress.recompute_on_quiz_result")
def recompute_progress_on_quiz_result(sender, instance, **kwargs):
    attempt = instance.attempt
    recompute_progress_for_quiz(attempt.student, attempt.quiz)


@receiver(
    post_save,
    sender=AssignmentSubmission,
    dispatch_uid="progress.recompute_on_assignment_submission",
)
def recompute_progress_on_assignment_submission(sender, instance, **kwargs):
    recompute_progress_for_assignment(instance.student, instance.assignment)

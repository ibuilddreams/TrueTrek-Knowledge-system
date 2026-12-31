"use client";

import { useState } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { Edit3, GraduationCap, Plus, Send, Trash2 } from "lucide-react";
import StatusBadge from "@/components/ui/StatusBadge";
import ConfirmDialog from "@/components/ui/ConfirmDialog";
import { deleteQuiz, getCourseFinalExam, publishQuiz } from "@/services/quizzesService";
import { getApiErrorMessage } from "@/lib/apiErrors";
import { toastError, toastSuccess } from "@/lib/toast";
import FinalExamFormModal from "./FinalExamFormModal";
import { finalExamQueryKey } from "./finalExamQueries";

const ICON_BUTTON_CLASS =
  "w-7 h-7 flex items-center justify-center rounded-lg border border-cn-p-line bg-cn-p-card text-cn-p-ink-2 hover:bg-cn-p-page transition cursor-pointer disabled:opacity-60 disabled:cursor-not-allowed";

/**
 * The course's final exam, on the admin's and the teacher's course-content
 * screens alike.
 *
 * It sits outside the module list rather than inside it, because that is what
 * it is: one paper covering the whole course, sampled from the module quizzes
 * (`quizzes/final_exam.py`). The panel's job beyond the usual add/edit/publish
 * is to say **what the exam is drawing on** — how many module quizzes, how
 * many questions between them, how long a paper that makes — because an exam
 * is only as good as the published quizzes behind it, and nothing else on the
 * screen would tell somebody that the exam they just created is still short of
 * what it needs to go live.
 *
 * One component for both portals; see the note in `FinalExamFormModal`.
 */
export default function FinalExamPanel({ courseId }) {
  const numericCourseId = Number(courseId);
  const queryClient = useQueryClient();

  const [isFormOpen, setIsFormOpen] = useState(false);
  const [isConfirmingDelete, setIsConfirmingDelete] = useState(false);

  const examQuery = useQuery({
    queryKey: finalExamQueryKey(numericCourseId),
    queryFn: () => getCourseFinalExam(numericCourseId),
    enabled: Number.isFinite(numericCourseId),
  });
  const exam = examQuery.data || null;

  const invalidate = () => {
    queryClient.invalidateQueries({ queryKey: finalExamQueryKey(numericCourseId) });
  };

  const publishMutation = useMutation({
    mutationFn: () => publishQuiz(exam.id),
    onSuccess: (response) => {
      invalidate();
      toastSuccess(response?.message || "Final exam published successfully.");
    },
    onError: (error) => {
      // The server's own message names the shortfall ("draws 20 questions …
      // which hold 12 between them"), so it is shown rather than replaced.
      toastError(getApiErrorMessage(error, "Unable to publish the final exam."));
    },
  });

  const deleteMutation = useMutation({
    mutationFn: () => deleteQuiz(exam.id),
    onSuccess: (response) => {
      invalidate();
      setIsConfirmingDelete(false);
      toastSuccess(response?.message || "Final exam deleted successfully.");
    },
    onError: (error) => {
      toastError(getApiErrorMessage(error, "Unable to delete the final exam."));
    },
  });

  const summary = exam?.final_exam;
  const sourceCount = summary?.source_quiz_count ?? 0;
  const poolCount = summary?.pool_question_count ?? 0;
  const perAttempt = summary?.questions_per_attempt ?? exam?.number_of_questions ?? 0;
  const canPublish = Boolean(summary?.can_publish);

  return (
    <div className="space-y-4">
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-3">
        <div>
          <h3 className="text-lg font-bold tracking-[-0.01em] text-cn-p-ink">Final exam</h3>
          <p className="text-sm text-cn-p-ink-2">
            One paper for the whole course, drawn from its module quizzes
          </p>
        </div>
        {!exam && !examQuery.isLoading && (
          <button
            type="button"
            onClick={() => setIsFormOpen(true)}
            className="inline-flex h-9 shrink-0 cursor-pointer items-center gap-1.5 rounded-cn-p-sm border border-cn-p-line-2 bg-cn-p-card px-3 text-[13px] font-semibold text-cn-p-ink transition hover:border-cn-p-ink"
          >
            <Plus className="w-3.5 h-3.5" />
            Add final exam
          </button>
        )}
      </div>

      {examQuery.isLoading ? (
        <div
          className="h-24 rounded-2xl bg-cn-p-page animate-pulse"
          aria-busy="true"
          aria-label="Loading the final exam"
        />
      ) : !exam ? (
        <div className="rounded-2xl border border-dashed border-cn-p-line bg-cn-p-card p-5">
          <p className="text-sm text-cn-p-ink-2">
            This course has no final exam yet. Add one and it will draw its questions from
            the published module quizzes — spread across all of them, and a different paper
            each time a student sits it. Students can sit it once they have finished every
            module in the course.
          </p>
        </div>
      ) : (
        <div className="rounded-2xl border border-cn-p-line bg-cn-p-card p-4">
          <div className="flex items-start gap-3">
            <div className="w-9 h-9 rounded-lg bg-cn-p-soft border border-cn-p-soft text-cn-p-soft-ink flex items-center justify-center shrink-0">
              <GraduationCap className="w-4 h-4" />
            </div>
            <div className="min-w-0 flex-1">
              <div className="flex items-center gap-2 flex-wrap">
                <p className="text-sm font-semibold text-cn-p-ink truncate">{exam.title}</p>
                <StatusBadge tone="cobalt" size="lg" status={exam.status} />
              </div>
              <p className="text-[11px] text-cn-p-ink-2 mt-0.5 flex items-center gap-1 flex-wrap">
                <span>
                  {perAttempt} question{perAttempt === 1 ? "" : "s"} per attempt
                </span>
                <span>·</span>
                <span>{exam.passing_score}% to pass</span>
                <span>·</span>
                <span>
                  {exam.time_limit_minutes
                    ? `${exam.time_limit_minutes} min`
                    : "No time limit"}
                </span>
              </p>
            </div>
            <div className="flex items-center gap-1.5 shrink-0">
              {exam.status === "DRAFT" && (
                <button
                  type="button"
                  onClick={() => publishMutation.mutate()}
                  disabled={publishMutation.isPending}
                  title={
                    canPublish
                      ? "Publish final exam"
                      : `Needs ${exam.number_of_questions} questions across the published module quizzes — there ${poolCount === 1 ? "is" : "are"} ${poolCount}`
                  }
                  aria-label="Publish final exam"
                  className={`${ICON_BUTTON_CLASS} text-cn-p-ok hover:bg-cn-p-ok-bg`}
                >
                  <Send className="w-3.5 h-3.5" />
                </button>
              )}
              <button
                type="button"
                onClick={() => setIsFormOpen(true)}
                title="Edit final exam"
                aria-label="Edit final exam"
                className={ICON_BUTTON_CLASS}
              >
                <Edit3 className="w-3.5 h-3.5" />
              </button>
              <button
                type="button"
                onClick={() => setIsConfirmingDelete(true)}
                title="Delete final exam"
                aria-label="Delete final exam"
                className={`${ICON_BUTTON_CLASS} text-cn-p-bad hover:bg-cn-p-bad-bg`}
              >
                <Trash2 className="w-3.5 h-3.5" />
              </button>
            </div>
          </div>

          <div className="mt-3 pt-3 border-t border-cn-p-line text-[12px] text-cn-p-ink-2">
            {sourceCount === 0 ? (
              <p className="text-cn-p-bad">
                No published module quiz to draw on yet. Publish a module quiz with
                questions in it, then publish this exam.
              </p>
            ) : (
              <>
                <p>
                  Drawing on {sourceCount} published module quiz
                  {sourceCount === 1 ? "" : "zes"} holding {poolCount} question
                  {poolCount === 1 ? "" : "s"} between them.
                </p>
                {!canPublish && (
                  <p className="mt-1 text-cn-p-bad">
                    A {exam.number_of_questions}-question paper needs at least that many to
                    draw on. Add questions to the published module quizzes, or publish more
                    of them.
                  </p>
                )}
                {/* Staff would otherwise have no way of knowing why a student
                    cannot see a published exam. */}
                <p className="mt-1">
                  Students can sit it once they have finished every module in the course.
                </p>
              </>
            )}
          </div>
        </div>
      )}

      <FinalExamFormModal
        isOpen={isFormOpen}
        onClose={() => setIsFormOpen(false)}
        courseId={numericCourseId}
        exam={exam}
      />

      <ConfirmDialog
        isOpen={isConfirmingDelete}
        onClose={() => setIsConfirmingDelete(false)}
        onConfirm={() => deleteMutation.mutate()}
        isConfirming={deleteMutation.isPending}
        title="Delete final exam"
        message={`Are you sure you want to delete "${exam?.title}"? Students' past attempts at it go with it. This cannot be undone.`}
        confirmLabel="Delete"
      />
    </div>
  );
}

"use client";

import { AlertCircle, RotateCcw, Sparkles } from "lucide-react";
import Loader from "@/components/ui/Loader";
import { useQuizAttemptResult } from "@/hooks/student/useQuizAttempt";
import { PortalButton, PortalRing } from "../shell/PortalUI";

export default function QuizResultPanel({
  attemptId,
  onClose,
  onRetake,
  isRetaking = false,
}) {
  const { data: result, isLoading, isError } = useQuizAttemptResult(attemptId);
  // `attempt_status` is the backend's own authoritative signal
  // (_recompute_quiz_result sets SUBMITTED while any answer is still
  // PENDING_GRADING, GRADED once every answer — including AI-graded short
  // answers — has a final mark) rather than guessing from question types,
  // which can't tell a still-pending answer apart from one AI already graded.
  const hasPendingGrading = result?.attempt_status === "SUBMITTED";
  const gate = result?.retake_gate;
  const canRetake = Boolean(onRetake) && (gate?.can_retake !== false);
  // Whatever half of the review step is outstanding — the video, the module
  // recap, or both. Read off `blocked_after_fails` rather than
  // `requires_lesson_review`, which is only the video half: a student held on
  // the recap alone would otherwise be shown a Retake button and no reason.
  const needsReview = Boolean(gate?.blocked_after_fails);

  if (isLoading) {
    return (
      <div className="flex justify-center py-10" aria-busy="true">
        <Loader fullScreen={false} tone="portal" label="Grading your attempt..." />
      </div>
    );
  }

  if (isError || !result) {
    return (
      <div className="flex flex-col items-center gap-4 py-8 text-center">
        <AlertCircle aria-hidden="true" className="h-6 w-6 text-cn-p-bad" />
        <p className="text-sm text-cn-p-ink-2">
          Your attempt was submitted, but the result isn&apos;t ready yet — check back shortly.
        </p>
        <PortalButton variant="sec" onClick={onClose}>
          Close
        </PortalButton>
      </div>
    );
  }

  const percentage = Math.round(Number(result.percentage));
  // Read off the ledger by the API, so this is what the student was actually
  // paid rather than what the score band says they should have been — 0 for a
  // third attempt, or for a band awarded before a re-grade (quizzes/points.py).
  const pointsAwarded = Number(result.points_awarded) || 0;

  return (
    <div className="flex flex-col items-center gap-5 text-center">
      <PortalRing value={percentage} size={140} label={`${percentage}%`} />

      <h3 className="text-2xl font-bold tracking-[-0.015em] text-cn-p-ink">
        {result.is_passed ? "You passed" : "Not passed this time"}
      </h3>

      <p className="text-cn-p-ink-2">
        Score: {result.score} · Attempt {result.attempt_number} ·{" "}
        {result.is_passed ? "Passed" : "Not passed"}
      </p>

      {pointsAwarded > 0 && (
        <p className="flex items-center gap-2 rounded-xl bg-cn-p-ok-bg px-3.5 py-2.5 text-[13px] font-semibold text-cn-p-ok">
          <Sparkles aria-hidden="true" className="h-4 w-4 flex-none" />
          <span>+{pointsAwarded.toLocaleString()} reward points for this score</span>
        </p>
      )}

      {hasPendingGrading && (
        <p className="rounded-xl bg-cn-p-warn-bg px-3.5 py-2.5 text-[13px] text-cn-p-warn">
          Some short-answer responses are pending manual grading — your score may change once
          they&apos;re reviewed.
        </p>
      )}

      {!result.is_passed && needsReview && (
        <p className="max-w-[42ch] rounded-xl bg-cn-p-warn-bg px-3.5 py-2.5 text-[13px] text-cn-p-warn">
          {gate?.reason ||
            "Rewatch the previous lesson video, read the module recap, then tap Retake."}
        </p>
      )}

      <div className="flex flex-wrap items-center justify-center gap-2">
        {onRetake && (
          <PortalButton
            onClick={onRetake}
            disabled={!canRetake || isRetaking}
            title={
              canRetake
                ? undefined
                : gate?.reason ||
                  "Rewatch the previous lesson video before you retake this quiz."
            }
          >
            <RotateCcw className={`h-4 w-4 ${isRetaking ? "animate-spin" : ""}`} />
            {isRetaking ? "Starting…" : "Retake"}
          </PortalButton>
        )}
        <PortalButton variant="sec" onClick={onClose}>
          Close
        </PortalButton>
      </div>
    </div>
  );
}

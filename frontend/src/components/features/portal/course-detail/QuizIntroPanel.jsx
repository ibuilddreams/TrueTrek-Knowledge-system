"use client";

import {
  BookOpen,
  GraduationCap,
  Loader2,
  Lock,
  Play,
  ShieldAlert,
  Shuffle,
  Sparkles,
} from "lucide-react";
import {
  getFinalExamGate,
  getPortalQuizStatus,
  getQuizQuestionCount,
  isFinalExam,
} from "@/lib/curriculumMeta";
import {
  PortalButton,
  PortalKv,
  PortalKvItem,
  PortalPill,
} from "../shell/PortalUI";
import { formatDateLong } from "@/lib/datetime";

function formatDeadline(value) {
  return formatDateLong(value) || "No deadline";
}

export default function QuizIntroPanel({
  quiz,
  canInteract,
  isStarting,
  onStart,
  // Off when the frame around this already names the quiz — the attempt
  // dialog puts the title in its own header, and printing it again directly
  // underneath is the same sentence twice. The lesson view renders this panel
  // bare, with no frame and no other heading, so it stays on by default.
  showTitle = true,
  // Opens the module recap. Passed only by the screen that can actually
  // render one (the lesson view); where it is absent the gate's reason still
  // says what to read, it just is not a button.
  onOpenRecap,
}) {
  const isUnavailable = !quiz.is_available;
  const hasInProgress = quiz.latest_attempt?.status === "IN_PROGRESS";
  const status = getPortalQuizStatus(quiz);
  const retakeGate = quiz.retake_gate;
  // 3 attempts per cycle (2 Retakes). After the third without a pass, Retake
  // waits on rewatching the previous lesson video *and* reading the module
  // recap (progress.services.get_quiz_retake_gate). Resume is never blocked.
  const needsRecapReview = Boolean(retakeGate?.requires_recap_review);

  // The final exam opens once the course's modules are finished
  // (progress.services.get_final_exam_gate). Resuming an attempt already in
  // progress is never blocked, exactly as the retake gate below isn't.
  const examGate = getFinalExamGate(quiz);
  const isExamGated = Boolean(!hasInProgress && examGate && examGate.can_start === false);

  let disabledReason = null;
  if (!canInteract) disabledReason = "Your enrollment for this course isn't active.";
  else if (isUnavailable) disabledReason = "This quiz isn't currently available.";
  else if (isExamGated) {
    // Asked before the retake gate, matching the server's order: somebody who
    // has not finished the modules has no attempts to have used up.
    disabledReason =
      examGate.reason || "Finish every module in this course before sitting the final exam.";
  } else if (!hasInProgress && retakeGate && retakeGate.can_retake === false) {
    disabledReason =
      retakeGate.reason ||
      "Rewatch the previous lesson video, mark it complete, then try again.";
  }

  const best = quiz.latest_attempt?.percentage;
  const questionCount = getQuizQuestionCount(quiz);
  const isExam = isFinalExam(quiz);
  // The reward rule comes from the server's own band table (quizzes/points.py),
  // never restated here — copy that says "100 points" while the table pays
  // something else is worse than no copy at all.
  const scoreReward = quiz.score_reward;
  const topBand = scoreReward?.bands?.length
    ? scoreReward.bands.reduce((best, band) => (band.points > best.points ? band : best))
    : null;

  return (
    <div className="flex flex-col gap-5">
      <div className="flex flex-wrap items-center gap-2">
        <PortalPill tone="blue">{isExam ? "Final exam" : "Quiz"}</PortalPill>
        <PortalPill tone={status.tone}>{status.label}</PortalPill>
      </div>

      {showTitle && (
        <h2 className="text-[28px] leading-[1.2] font-bold tracking-[-0.015em] text-cn-p-ink">
          {quiz.title}
        </h2>
      )}

      <p className="text-base text-cn-p-ink-2">
        {quiz.description ||
          (isExam
            ? `${questionCount} question${
                questionCount === 1 ? "" : "s"
              } drawn from across this course's module quizzes. Answer them all, then submit for an instant score.`
            : `${questionCount} question${
                questionCount === 1 ? "" : "s"
              } on this module's lessons. Answer them all, then submit for an instant score.`)}
      </p>

      {isExam && (
        // Said before they start rather than discovered afterwards: a student
        // who expects questions they have never seen reads a familiar one as
        // a mistake, and one who expects their last paper back reads a new
        // one the same way.
        <p className="flex items-start gap-2 rounded-xl bg-cn-p-soft px-3.5 py-3 text-[13px] text-cn-p-ink-2">
          <GraduationCap aria-hidden="true" className="mt-0.5 h-4 w-4 flex-none" />
          <span>
            This is the course&apos;s final exam. Its questions come from the quizzes in
            the modules you have worked through — spread across all of them, and only a
            few from each. Revising those quizzes is how you revise for this.
          </span>
        </p>
      )}

      {isExamGated && (
        // The modules themselves rather than the sentence naming three of
        // them: this is the screen with room for the whole list, and what a
        // student wants here is the list of what is left to go and do.
        <div className="flex items-start gap-2 rounded-xl bg-cn-p-warn-bg px-3.5 py-3 text-[13px] text-cn-p-warn">
          <Lock aria-hidden="true" className="mt-0.5 h-4 w-4 flex-none" />
          <div className="min-w-0">
            <p className="font-semibold">
              The final exam opens once you&apos;ve finished every module in this course.
            </p>
            <p className="mt-0.5">
              You&apos;ve finished {examGate.modules_completed} of {examGate.modules_total}.
              {examGate.remaining_module_titles?.length ? " Still to finish:" : ""}
            </p>
            {examGate.remaining_module_titles?.length > 0 && (
              <ul className="mt-1.5 list-disc space-y-0.5 pl-5">
                {/* Keyed on the module id, not its title: two modules in one
                    course may well be called the same thing. */}
                {examGate.remaining_module_titles.map((title, index) => (
                  <li key={examGate.remaining_module_ids?.[index] ?? `${index}-${title}`}>
                    {title}
                  </li>
                ))}
              </ul>
            )}
          </div>
        </div>
      )}

      <PortalKv>
        <PortalKvItem label="Passing score" value={`${quiz.passing_score}%`} />
        <PortalKvItem
          label="Time limit"
          value={quiz.time_limit_minutes ? `${quiz.time_limit_minutes} min` : "No limit"}
        />
        <PortalKvItem
          label="Attempts"
          value={`${quiz.retake_gate?.attempts_in_cycle ?? quiz.attempts_used ?? 0} / ${quiz.retake_gate?.max_attempts ?? 3}`}
        />
        <PortalKvItem
          label="Best score"
          value={best != null ? `${Math.round(Number(best))}%` : "—"}
        />
      </PortalKv>

      {quiz.available_until && (
        <p className="text-[13px] text-cn-p-ink-2">
          Available until {formatDeadline(quiz.available_until)}.
        </p>
      )}

      {hasInProgress && (
        <p className="flex items-start gap-2 rounded-xl bg-cn-p-warn-bg px-3.5 py-3 text-[13px] text-cn-p-warn">
          <ShieldAlert aria-hidden="true" className="mt-0.5 h-4 w-4 flex-none" />
          <span>
            You have an attempt in progress. Continuing will resume it exactly where you left
            off — it won&apos;t count as a new attempt.
          </span>
        </p>
      )}

      {!hasInProgress && Boolean(quiz.attempts_used) && !disabledReason && (
        // Said up front rather than discovered on the next screen: a student who
        // expects their last paper back and gets different questions reads it as a
        // bug. An ordinary quiz's retry is a fresh AI-written set and an exam's is
        // a fresh draw from the module quizzes, but either way every attempt is
        // also ordered for itself (quizzes/randomization.py).
        <p className="flex items-start gap-2 rounded-xl bg-cn-p-soft px-3.5 py-3 text-[13px] text-cn-p-ink-2">
          <Shuffle aria-hidden="true" className="mt-0.5 h-4 w-4 flex-none" />
          <span>
            {isExam
              ? "A new attempt is dealt its own paper from the same module quizzes — not the one you sat last time."
              : "A new attempt gets a fresh set of questions on the same material, in a new order — not the paper you sat last time."}
          </span>
        </p>
      )}

      {topBand && scoreReward?.can_earn_on_next_attempt && (
        <p className="flex items-start gap-2 rounded-xl bg-cn-p-ok-bg px-3.5 py-3 text-[13px] text-cn-p-ok">
          <Sparkles aria-hidden="true" className="mt-0.5 h-4 w-4 flex-none" />
          <span>
            Score {topBand.min_percentage}% or higher and you earn{" "}
            {topBand.points.toLocaleString()} reward points — on your first{" "}
            {scoreReward.max_rewarded_attempt_number === 1
              ? "attempt"
              : `${scoreReward.max_rewarded_attempt_number} attempts`}{" "}
            only.
          </span>
        </p>
      )}

      {disabledReason && !isExamGated && (
        <p className="text-[13px] text-cn-p-bad">{disabledReason}</p>
      )}

      {/* The way out of the gate, not just a description of it: a student
          told to read the recap should not then have to go and find it. */}
      {needsRecapReview && onOpenRecap && (
        <div>
          <PortalButton variant="sec" onClick={onOpenRecap}>
            <BookOpen aria-hidden="true" className="h-4 w-4" />
            Open the module recap
          </PortalButton>
        </div>
      )}

      <div>
        <PortalButton
          onClick={onStart}
          disabled={Boolean(disabledReason) || isStarting}
        >
          {isStarting ? (
            <Loader2 className="h-4 w-4 animate-spin" />
          ) : (
            <Play className="h-4 w-4" />
          )}
          {hasInProgress
            ? "Resume attempt"
            : quiz.attempts_used
              ? "Retake"
              : "Start attempt"}
        </PortalButton>
      </div>
    </div>
  );
}

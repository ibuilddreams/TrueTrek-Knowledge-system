"use client";

import { useState } from "react";
import { CircleHelp } from "lucide-react";
import Modal from "@/components/ui/Modal";
import { useStartQuizAttempt, useSubmitQuizAttempt } from "@/hooks/student/useQuizAttempt";
import { useExamConditions } from "@/hooks/student/useExamIntegrity";
import { useExamProctoring } from "@/hooks/student/useExamProctoring";
import { toastInfo } from "@/lib/toast";
import PortalCard from "../shell/PortalCard";
import { PortalButton, PortalCrumbs, PortalPageHead } from "../shell/PortalUI";
import ExamConsentPanel from "../exam-integrity/ExamConsentPanel";
import ExamIntegrityBanner from "../exam-integrity/ExamIntegrityBanner";
import ExamRecordingGate from "../exam-integrity/ExamRecordingGate";
import ExamScreenShield from "../exam-integrity/ExamScreenShield";
import QuizIntroPanel from "./QuizIntroPanel";
import QuizAttemptRunner from "./QuizAttemptRunner";
import QuizResultPanel from "./QuizResultPanel";

/**
 * Sitting a quiz, opened from the Quizzes tab.
 *
 * The two halves are deliberately different shapes, because they are asking
 * for different things.
 *
 * **Deciding** is a dialog. Opening a quiz from the list is a question — this
 * one, 70% to pass, 12 minutes, start? — and the list behind it is the
 * context for that question.
 *
 * **Sitting it** is a screen *inside the portal*, in place of the quiz list.
 * It is not a viewport takeover: the sidebar, the top bar and the student's
 * own navigation all stay exactly where they were. A quiz is coursework, not
 * a call — there is nothing here that breaks if the student can see the rest
 * of their portal, and hiding it only made the page feel like it had gone
 * wrong. (The classroom and War Room Live *do* take the viewport, because a
 * live call genuinely owns the device's camera and microphone.)
 *
 * `phase` is owned by the caller rather than here, because it decides a
 * layout the caller renders: the list stays up behind the intro dialog and is
 * replaced once the attempt starts, and one source of truth is what keeps
 * those two from disagreeing.
 *
 * The three panels are the same ones the lesson view's `QuizPlayerPanel`
 * renders inline, so a quiz behaves identically wherever a student reaches
 * it. Only the frame differs.
 *
 * **A supervised paper adds a fourth state in front of the intro and a
 * frame around the runner**, and neither changes anything for an ordinary
 * quiz: `useExamProctoring` is called unconditionally and no-ops without a
 * session, `attempt.integrity` is null unless the quiz carries a policy,
 * and every proctoring panel below renders nothing in that case. What it
 * adds when there *is* a policy is the consent gate (which the server
 * refuses the attempt without anyway), the screen-share gate, the banner
 * that says in words what is being recorded, and the shield that covers the
 * paper when the window is not in front.
 */
export default function QuizAttemptScreen({
  quiz,
  canInteract,
  phase,
  onPhaseChange,
  onClose,
}) {
  const [attempt, setAttempt] = useState(null);
  // Raised when a supervised paper hits its violation limit. The runner
  // watches it and hands in its own answers; this screen does not have
  // them, and submitting blank would zero a student over a heuristic.
  const [forceSubmitSignal, setForceSubmitSignal] = useState(0);

  const startAttemptMutation = useStartQuizAttempt();
  const submitAttemptMutation = useSubmitQuizAttempt();

  // Asked only while the intro is up: once the attempt has started, the
  // policy travels on the attempt itself and a second source would be one
  // that can disagree with it.
  const { data: conditions, isLoading: isLoadingConditions } = useExamConditions(
    quiz?.id,
    { enabled: Boolean(quiz?.id) && phase === "intro" },
  );

  const proctoring = useExamProctoring({
    integrity: attempt?.integrity,
    onMustEnd: () => setForceSubmitSignal((count) => count + 1),
  });

  if (!quiz) return null;

  function closeAttempt() {
    setAttempt(null);
    setForceSubmitSignal(0);
    onClose();
  }

  function handleLeaveAttempt() {
    if (phase === "in_progress") {
      const confirmed = window.confirm(
        "Your progress is saved automatically, so you can resume this attempt later. Leave for now?",
      );
      if (!confirmed) return;
      // `end: false` on purpose — saving and leaving is not handing in, and
      // closing the sitting here would end a session the student is coming
      // back to. What is recorded so far still goes up.
      if (proctoring.isProctored) proctoring.flushRecording({ end: false });
    }
    closeAttempt();
  }

  function handleStart() {
    startAttemptMutation.mutate(quiz.id, {
      onSuccess: (response) => {
        setAttempt(response?.data || null);
        onPhaseChange("in_progress");
        if (response?.data?.resumed) {
          toastInfo("Resuming your in-progress attempt.");
        }
      },
    });
  }

  async function handleSubmit(payload) {
    if (!attempt) return;
    // Awaited before the paper goes: at this moment the last slice of the
    // recording is still being written, and `end: true` is what closes the
    // sitting server-side. A failure here is swallowed by the recorder
    // itself — a lost slice is the teacher's problem later, never a reason
    // to refuse somebody's submission.
    if (proctoring.isProctored) {
      await proctoring.flushRecording({ end: true });
    }
    submitAttemptMutation.mutate(
      { attemptId: attempt.attempt_id, payload },
      { onSuccess: () => onPhaseChange("result") },
    );
  }

  if (phase === "intro") {
    // A supervised paper the student has not agreed to shows the conditions
    // instead of a Start button — the server refuses the attempt in that
    // state anyway, and offering a button that is about to 403 is the one
    // thing this screen must not do.
    const needsConsent =
      conditions?.is_proctored && conditions?.consent?.satisfied === false;

    return (
      <Modal
        isOpen
        onClose={closeAttempt}
        icon={CircleHelp}
        title={quiz.title}
        subtitle={quiz.course?.title || quiz.module?.title || undefined}
        maxWidth="max-w-lg"
      >
        {needsConsent ? (
          <ExamConsentPanel
            quizId={quiz.id}
            conditions={conditions}
            isLoading={isLoadingConditions}
          />
        ) : (
          <QuizIntroPanel
            quiz={quiz}
            canInteract={canInteract}
            isStarting={startAttemptMutation.isPending}
            onStart={handleStart}
            showTitle={false}
          />
        )}
      </Modal>
    );
  }

  const isRunning = phase === "in_progress";
  // The questions wait on the screen share rather than being shown beside a
  // request for it: a paper somebody can read while deciding whether to
  // share is a paper they can read without sharing.
  const needsScreenShare =
    proctoring.isProctored && proctoring.recordingRequired && !proctoring.isRecording;

  return (
    // A measured column rather than the full content width: the portal is up
    // to 1440px wide, and answer rows stretched across all of it are harder to
    // read, not easier. The head is inside the column too, so the page title
    // and the questions share one left edge.
    <div className="mx-auto grid w-full max-w-3xl grid-cols-[minmax(0,1fr)] gap-5">
      <PortalPageHead
        title={quiz.title}
        subtitle={
          isRunning
            ? "Your answers are saved as you go, so you can come back to an unfinished attempt."
            : undefined
        }
        crumbs={
          <PortalCrumbs
            items={[
              { label: "Quizzes", onClick: handleLeaveAttempt },
              { label: isRunning ? "Attempt in progress" : "Your result" },
            ]}
          />
        }
      >
        <PortalButton variant="sec" onClick={handleLeaveAttempt}>
          {isRunning ? "Save and exit" : "Back to quizzes"}
        </PortalButton>
      </PortalPageHead>

      {isRunning && proctoring.isProctored && (
        <ExamIntegrityBanner
          isRecording={proctoring.isRecording}
          recordingRequired={proctoring.recordingRequired}
          violationCount={proctoring.violationCount}
        />
      )}

      {/* `relative`, so the shield covers this card and not the viewport:
          a student who switched away has to be able to come back, and a
          full-screen cover over the portal's own navigation would be a
          trap rather than a safeguard. */}
      <PortalCard className="relative p-5 sm:p-7">
        {isRunning && attempt && needsScreenShare && (
          <ExamRecordingGate
            state={proctoring.recordingState}
            error={proctoring.recordingError}
            onStart={proctoring.startRecording}
          />
        )}
        {isRunning && attempt && !needsScreenShare && (
          <QuizAttemptRunner
            attempt={attempt}
            isSubmitting={submitAttemptMutation.isPending}
            onSubmit={handleSubmit}
            forceSubmitSignal={forceSubmitSignal}
          />
        )}
        {isRunning && <ExamScreenShield isObscured={proctoring.isObscured} />}
        {phase === "result" && attempt && (
          <QuizResultPanel
            attemptId={attempt.attempt_id}
            onClose={closeAttempt}
            onRetake={canInteract ? handleStart : undefined}
            isRetaking={startAttemptMutation.isPending}
          />
        )}
      </PortalCard>
    </div>
  );
}

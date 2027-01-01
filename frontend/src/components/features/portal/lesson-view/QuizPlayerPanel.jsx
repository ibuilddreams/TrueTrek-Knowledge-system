"use client";

import { useState } from "react";
import { useStartQuizAttempt, useSubmitQuizAttempt } from "@/hooks/student/useQuizAttempt";
import { toastInfo } from "@/lib/toast";
import QuizIntroPanel from "../course-detail/QuizIntroPanel";
import QuizAttemptRunner from "../course-detail/QuizAttemptRunner";
import QuizResultPanel from "../course-detail/QuizResultPanel";

export default function QuizPlayerPanel({ quiz, canInteract, onSelectItem }) {
  const [phase, setPhase] = useState("intro");
  const [attempt, setAttempt] = useState(null);

  const startAttemptMutation = useStartQuizAttempt();
  const submitAttemptMutation = useSubmitQuizAttempt();

  function handleStart() {
    startAttemptMutation.mutate(quiz.id, {
      onSuccess: (response) => {
        setAttempt(response?.data || null);
        setPhase("in_progress");
        if (response?.data?.resumed) {
          toastInfo("Resuming your in-progress attempt.");
        }
      },
    });
  }

  function handleSubmit(payload) {
    if (!attempt) return;
    submitAttemptMutation.mutate(
      { attemptId: attempt.attempt_id, payload },
      { onSuccess: () => setPhase("result") },
    );
  }

  function handleResultClose() {
    setPhase("intro");
    setAttempt(null);
  }

  function handleRetake() {
    startAttemptMutation.mutate(quiz.id, {
      onSuccess: (response) => {
        setAttempt(response?.data || null);
        setPhase("in_progress");
        if (response?.data?.resumed) {
          toastInfo("Resuming your in-progress attempt.");
        }
      },
    });
  }

  if (phase === "in_progress" && attempt) {
    return (
      <QuizAttemptRunner
        attempt={attempt}
        isSubmitting={submitAttemptMutation.isPending}
        onSubmit={handleSubmit}
      />
    );
  }

  if (phase === "result" && attempt) {
    return (
      <QuizResultPanel
        attemptId={attempt.attempt_id}
        onClose={handleResultClose}
        onRetake={canInteract ? handleRetake : undefined}
        isRetaking={startAttemptMutation.isPending}
      />
    );
  }

  // A course-level quiz belongs to no module and so has no recap behind it —
  // the server says the same thing (`module_recap_required_for`).
  const recapModuleId = quiz.retake_gate?.recap_module_id ?? quiz.module?.id ?? null;

  return (
    <QuizIntroPanel
      quiz={quiz}
      canInteract={canInteract}
      isStarting={startAttemptMutation.isPending}
      onStart={handleStart}
      onOpenRecap={
        recapModuleId && onSelectItem
          ? () => onSelectItem("RECAP", recapModuleId)
          : undefined
      }
    />
  );
}

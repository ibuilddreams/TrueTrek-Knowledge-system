"use client";

import { useCallback, useEffect, useRef } from "react";
import { useExamLockdown } from "./useExamLockdown";
import { useExamScreenRecorder } from "./useExamScreenRecorder";
import { acknowledgeExamSession } from "@/services/examIntegrityService";

/**
 * Everything a supervised sitting needs, as one hook.
 *
 * It exists so the screen can call it **unconditionally**. Both halves
 * underneath no-op without a session id, so an ordinary quiz passes
 * `integrity: null` and nothing happens — which is what keeps the attempt
 * screen free of the conditional hooks that a `proctored ? useX() : null`
 * would otherwise force.
 *
 * The two halves stay separate files because they are separable: the
 * lockdown is useful on a paper nobody records, and the recorder is the
 * part a deployment might one day want on something else.
 */
export function useExamProctoring({ integrity, onMustEnd } = {}) {
  const sessionId = integrity?.session_id || null;
  const policy = integrity?.policy || null;
  const capture = integrity?.capture || null;
  const acknowledgedRef = useRef(false);

  const handleRefused = useCallback(() => {
    // Refusing or stopping the share is already logged as a violation by
    // the server (`set_recording_status`). Nothing is done to the paper
    // here: ending somebody's exam because a screen-share dropped would
    // punish a flaky laptop exactly as hard as a cheat.
  }, []);

  const recorder = useExamScreenRecorder({
    sessionId,
    capture,
    onRefused: handleRefused,
  });

  const lockdown = useExamLockdown({
    sessionId,
    policy,
    enabled: Boolean(sessionId),
    onMustEnd,
  });

  // The acknowledgement is per sitting and the consent is standing, so this
  // records "they saw the notice on *this* paper" — sent once, and never
  // retried, because failing to log an acknowledgement must not be the
  // thing that stops an exam.
  useEffect(() => {
    if (!sessionId || acknowledgedRef.current || integrity?.acknowledged) return;
    acknowledgedRef.current = true;
    acknowledgeExamSession(sessionId).catch(() => {});
  }, [sessionId, integrity?.acknowledged]);

  return {
    isProctored: Boolean(sessionId),
    sessionId,
    policy,
    recordingRequired: Boolean(policy?.require_screen_recording),
    isObscured: lockdown.isObscured,
    violationCount: Math.max(
      lockdown.violationCount,
      integrity?.violation_count || 0,
    ),
    isRecording: recorder.isRecording,
    recordingState: recorder.state,
    recordingError: recorder.error,
    startRecording: recorder.start,
    /**
     * Awaited before the paper is handed in. `end: true` is what closes the
     * sitting server-side — at the moment a student presses Submit the last
     * slice is still being written, so a recorder that merely stopped would
     * lose the minutes most worth having.
     */
    flushRecording: recorder.stopAndFlush,
  };
}

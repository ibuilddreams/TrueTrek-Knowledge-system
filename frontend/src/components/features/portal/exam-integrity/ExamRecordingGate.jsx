"use client";

import { Loader2, MonitorPlay, RefreshCw } from "lucide-react";
import { PortalButton } from "../shell/PortalUI";

/**
 * Asks the student to share their screen, as a second, explicit gesture.
 *
 * **This is a button rather than something that happens on mount, and that
 * is a browser constraint rather than a preference.** `getDisplayMedia`
 * throws without a user gesture, and the gesture that started the attempt
 * has already been spent by the time the server has answered with a session
 * id — so a `useEffect` here would fail on every browser and read as a bug
 * in the exam.
 *
 * It asks for the **whole screen** in words, because the browser's own
 * picker offers a single tab beside it and a student who shares only the
 * exam tab has complied with the letter of this while recording nothing
 * worth having. What they actually chose is reported either way; nobody's
 * paper is refused over which button they pressed in an OS dialog.
 */
export default function ExamRecordingGate({ state, error, onStart }) {
  const isRequesting = state === "REQUESTING";
  const hasFailed = state === "REFUSED" || state === "FAILED" || state === "STOPPED";

  return (
    <div className="flex flex-col items-center gap-3 rounded-xl border border-dashed border-cn-p-line-2 bg-cn-p-page px-5 py-8 text-center">
      <span className="grid h-11 w-11 place-items-center rounded-full bg-cn-p-soft text-cn-p-soft-ink">
        <MonitorPlay aria-hidden="true" className="h-5 w-5" />
      </span>
      <p className="m-0 text-base font-bold tracking-[-0.015em] text-cn-p-ink">
        Share your screen to begin
      </p>
      <p className="m-0 max-w-[46ch] text-[13px] leading-[1.55] text-cn-p-ink-2">
        Your browser will ask what to share — choose your{" "}
        <strong className="font-bold text-cn-p-ink">whole screen</strong>, not
        just this tab. Recording starts when you do and stops the moment you
        hand in.
      </p>

      {hasFailed && error && (
        <p className="m-0 max-w-[46ch] text-[13px] leading-[1.5] text-cn-p-bad">{error}</p>
      )}

      <PortalButton
        as="button"
        type="button"
        onClick={onStart}
        disabled={isRequesting}
      >
        {isRequesting ? (
          <Loader2 aria-hidden="true" className="h-4 w-4 animate-spin" />
        ) : hasFailed ? (
          <RefreshCw aria-hidden="true" className="h-4 w-4" />
        ) : (
          <MonitorPlay aria-hidden="true" className="h-4 w-4" />
        )}
        {hasFailed ? "Try sharing again" : "Share my screen"}
      </PortalButton>
    </div>
  );
}

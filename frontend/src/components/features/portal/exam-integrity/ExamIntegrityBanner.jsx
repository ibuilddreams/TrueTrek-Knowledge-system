"use client";

import { AlertTriangle, MonitorPlay, ShieldCheck } from "lucide-react";
import { PortalPill } from "../shell/PortalUI";

/**
 * Says, in words, that the exam is being supervised — for as long as it is.
 *
 * **This is consent, not decoration, and it is not a control.** It is the
 * same rule `ClassroomStage` follows for its REC pill: the student cannot
 * switch any of this off, so the least the product owes them is to stop
 * pretending it isn't happening. Do not make it dismissible.
 *
 * The violation count is shown once there is one. Printing "0 violations"
 * over somebody who has done nothing wrong turns a notice into an
 * accusation, which is both unpleasant and the thing most likely to make a
 * student stop reading it.
 */
export default function ExamIntegrityBanner({
  isRecording,
  recordingRequired,
  violationCount = 0,
}) {
  return (
    <div className="flex flex-wrap items-center gap-2.5 rounded-xl border border-cn-p-line bg-cn-p-page px-3.5 py-2.5">
      <span className="inline-flex items-center gap-1.5 text-[13px] font-bold text-cn-p-ink">
        <ShieldCheck aria-hidden="true" className="h-4 w-4" />
        Supervised exam
      </span>

      {recordingRequired && (
        <PortalPill tone={isRecording ? "bad" : "warn"}>
          <MonitorPlay aria-hidden="true" className="h-3 w-3" />
          {isRecording ? "Screen recording" : "Waiting for your screen"}
        </PortalPill>
      )}

      <span className="text-[13px] text-cn-p-ink-2">
        Copy, paste and screenshots are noted while this paper is open.
      </span>

      {violationCount > 0 && (
        <PortalPill tone="bad" className="ml-auto">
          <AlertTriangle aria-hidden="true" className="h-3 w-3" />
          {violationCount} noted
        </PortalPill>
      )}
    </div>
  );
}

"use client";

import { ArrowRight, PlayCircle } from "lucide-react";
import { PortalButton } from "../shell/PortalUI";

// "Up next" — shown when a lesson's video has played to the end and the next
// lesson is open.
//
// The lesson moves on by itself, which is what a student watching a course
// straight through wants: finishing a video and then hunting for a button is
// the one bit of friction a sequential player exists to remove.
//
// **It counts down in the open rather than jumping.** The page under it
// carries the lesson's written notes, and a screen that vanished the instant
// the audio stopped would pull them away from somebody still reading. A few
// seconds with the next lesson named, and a way to stay, is the difference
// between automatic and abrupt.
export default function NextLessonCountdown({ title, seconds, onGoNow, onStay }) {
  return (
    <div className="mt-5 flex flex-wrap items-center gap-3 rounded-cn-p border border-cn-p-accent/30 bg-cn-p-soft px-4 py-3.5">
      <PlayCircle aria-hidden="true" className="h-5 w-5 flex-none text-cn-p-accent" />
      <p className="min-w-0 flex-1 text-sm text-cn-p-soft-ink">
        <span className="font-semibold">Up next: {title}</span>
        <span className="ml-1.5 text-cn-p-ink-2">
          {`starting in ${seconds} second${seconds === 1 ? "" : "s"}…`}
        </span>
      </p>
      <div className="flex flex-none flex-wrap items-center gap-2">
        <PortalButton size="sm" variant="sec" onClick={onStay}>
          Stay here
        </PortalButton>
        <PortalButton size="sm" onClick={onGoNow}>
          Go now
          <ArrowRight aria-hidden="true" className="h-3.5 w-3.5" />
        </PortalButton>
      </div>
    </div>
  );
}

"use client";

import { EyeOff } from "lucide-react";

/**
 * Covers the paper whenever the exam window is not in front.
 *
 * **This is the only measure in the whole feature that genuinely frustrates
 * a screenshot**, and it does it without claiming to block one: the
 * commonest capture is switching away, pressing the shortcut and coming
 * back, and what that photographs is this panel.
 *
 * It is rendered *over* the questions rather than replacing them, for the
 * same reason the whiteboard's canvas is overlaid rather than hidden —
 * unmounting the paper would throw away the answers typed into it and reset
 * every field the moment somebody checked their email.
 *
 * It is `absolute` within the card rather than `fixed`, so the portal's own
 * navigation stays reachable: a student who has switched away must be able
 * to come back, and a full-viewport cover would be a trap.
 */
export default function ExamScreenShield({ isObscured }) {
  if (!isObscured) return null;

  return (
    <div
      role="status"
      aria-live="polite"
      className="absolute inset-0 z-20 flex flex-col items-center justify-center gap-3 rounded-cn-p bg-cn-p-card/95 p-8 text-center backdrop-blur-md"
    >
      <span className="grid h-12 w-12 place-items-center rounded-full bg-cn-p-soft text-cn-p-soft-ink">
        <EyeOff aria-hidden="true" className="h-6 w-6" />
      </span>
      <p className="m-0 text-lg font-bold tracking-[-0.015em] text-cn-p-ink">
        Paper hidden
      </p>
      <p className="m-0 max-w-[40ch] text-sm leading-[1.6] text-cn-p-ink-2">
        The questions are covered while this exam isn&apos;t the window in front.
        Click back in to carry on — your answers are exactly where you left them,
        and the clock is still running.
      </p>
    </div>
  );
}

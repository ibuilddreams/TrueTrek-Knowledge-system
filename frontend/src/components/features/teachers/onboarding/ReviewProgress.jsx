"use client";

import { Check } from "lucide-react";
import { APPLICATION_STATUS } from "@/constants/teacherOnboarding";

/**
 * Where an application has got to, as three stages.
 *
 * A status badge says *what* the state is; this says **what is left**, which
 * is the only question somebody waiting actually has. Three stages rather
 * than one per status, because DRAFT and CHANGES_REQUESTED never reach a
 * screen that renders this (the wizard takes those), and APPROVED and
 * REJECTED are the same stage with different outcomes.
 *
 * The last stage is deliberately not called "Approved": printing the hoped-for
 * outcome as a step on the road to it is a promise nobody here can make.
 *
 * **Shared with the advisor application** (`../advisor-onboarding/`) **and the
 * student one** (`features/portal/student-onboarding/`), which have the same
 * six statuses and the same three stages. It is reused rather than copied
 * because the statuses are the same strings — all three apps mirror each
 * other's `ApplicationStatus` — and three renderings of "what is left"
 * drifting apart would mean three answers to the same question.
 */
const STAGES = [
  { key: "sent", label: "Sent", detail: "Your application reached us" },
  { key: "reading", label: "Being read", detail: "A reviewer checks your evidence" },
  { key: "decision", label: "Decision", detail: "You hear by email, and here" },
];

function stageIndexFor(status) {
  if (status === APPLICATION_STATUS.APPROVED || status === APPLICATION_STATUS.REJECTED) return 2;
  if (status === APPLICATION_STATUS.UNDER_REVIEW) return 1;
  return 0;
}

export default function ReviewProgress({ status }) {
  const activeIndex = stageIndexFor(status);
  const isFinished =
    status === APPLICATION_STATUS.APPROVED || status === APPLICATION_STATUS.REJECTED;
  const isRejected = status === APPLICATION_STATUS.REJECTED;

  return (
    <ol className="grid gap-3 sm:grid-cols-3" aria-label="Review progress">
      {STAGES.map((stage, index) => {
        const isDone = index < activeIndex || (index === activeIndex && isFinished);
        const isCurrent = index === activeIndex && !isFinished;
        const failed = isRejected && index === 2;

        return (
          <li
            key={stage.key}
            aria-current={isCurrent ? "step" : undefined}
            className={`flex min-w-0 items-start gap-2.5 rounded-xl border px-3 py-2.5 ${
              failed
                ? "border-cn-p-warn-bg bg-cn-p-bad-bg"
                : isCurrent
                  ? "border-cn-p-accent-soft bg-cn-p-card"
                  : isDone
                    ? "border-cn-p-accent-soft bg-cn-p-ok-bg"
                    : "border-cn-p-line bg-cn-p-card"
            }`}
          >
            <span
              className={`grid h-6 w-6 flex-none place-items-center rounded-full text-[11px] font-bold ${
                failed
                  ? "bg-cn-p-warn text-white"
                  : isDone
                    ? "bg-cn-p-accent text-white"
                    : isCurrent
                      ? "border-[1.5px] border-cn-p-accent text-cn-p-accent"
                      : "border-[1.5px] border-cn-p-line text-cn-p-muted"
              }`}
            >
              {isDone && !failed ? <Check className="h-3.5 w-3.5" /> : index + 1}
            </span>
            <span className="min-w-0">
              <span className="block text-[13px] font-semibold text-cn-p-ink">{stage.label}</span>
              <span className="block text-[11px] leading-snug font-light text-cn-p-ink-2">
                {/* The middle stage is the only one whose copy changes: while
                    it is the current one, "checks" is happening rather than
                    scheduled. */}
                {isCurrent && stage.key === "reading" ? "Happening now" : stage.detail}
              </span>
            </span>
          </li>
        );
      })}
    </ol>
  );
}

"use client";

import { PortalBar } from "../shell/PortalCard";

export default function QuestProgressBar({ completed = 0, total = 0 }) {
  const percent = total > 0 ? Math.round((completed / total) * 100) : 0;

  return (
    <div>
      <div className="mb-2 flex items-baseline justify-between gap-3">
        <span className="text-xs font-semibold text-cn-p-ink-2">
          Today&apos;s progress
        </span>
        <span className="text-xs tabular-nums text-cn-p-ink-2">{percent}%</span>
      </div>
      {/* The portal's own rail, wrapped so the figure it draws is announced:
          `PortalBar` is a presentational span and carries no role of its own. */}
      <div
        role="progressbar"
        aria-valuenow={percent}
        aria-valuemin={0}
        aria-valuemax={100}
        aria-label="Today's quest completion"
      >
        <PortalBar value={percent} />
      </div>
    </div>
  );
}

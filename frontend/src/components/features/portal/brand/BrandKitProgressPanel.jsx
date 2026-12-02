"use client";

import { useEffect, useState } from "react";
import { FileSignature, Loader2, PenLine, ShieldCheck } from "lucide-react";

// The backend runs the build as one model call and then hands the PDF to the
// reviewer, so these labels are an honest narration of what is happening
// rather than a fake percentage — the panel never claims a completion figure
// it does not have, the same rule ReviewProgressPanel follows.
const STAGES = [
  { icon: PenLine, label: "Writing your kit from your answers" },
  { icon: FileSignature, label: "Laying it out as a one-page PDF" },
  { icon: ShieldCheck, label: "Handing it to a sponsor to review" },
];

const STAGE_INTERVAL_MS = 5000;

export default function BrandKitProgressPanel() {
  const [stageIndex, setStageIndex] = useState(0);

  useEffect(() => {
    const timer = setInterval(() => {
      // Stops on the last stage instead of looping, so a slow build doesn't
      // appear to restart from the beginning.
      setStageIndex((current) => Math.min(current + 1, STAGES.length - 1));
    }, STAGE_INTERVAL_MS);
    return () => clearInterval(timer);
  }, []);

  return (
    <div className="relative overflow-hidden rounded-2xl border border-cn-p-line bg-cn-p-card p-8 shadow-sm">
      <div className="mb-7 flex flex-col items-center gap-3 text-center">
        <div className="flex h-12 w-12 items-center justify-center rounded-2xl border border-cn-p-warn-bg bg-cn-p-warn-bg text-cn-p-warn">
          <Loader2 className="h-5 w-5 animate-spin" />
        </div>
        <h3 className="text-lg font-bold text-cn-p-ink">Building your media kit</h3>
        <p className="max-w-sm text-xs leading-relaxed font-light text-cn-p-ink-2">
          This usually takes a minute or two. You can leave this tab — it keeps running and
          will be here when you come back.
        </p>
      </div>

      <ol className="mx-auto max-w-sm space-y-3">
        {STAGES.map((entry, index) => {
          const StageIcon = entry.icon;
          const isActive = index === stageIndex;
          const isDone = index < stageIndex;

          return (
            <li
              key={entry.label}
              className={`flex items-center gap-3 rounded-xl border px-4 py-3 transition-colors ${
                isActive
                  ? "border-cn-p-accent-soft bg-cn-p-soft"
                  : isDone
                    ? "border-cn-p-line bg-cn-p-page"
                    : "border-cn-p-line bg-cn-p-card opacity-50"
              }`}
            >
              <StageIcon
                className={`h-4 w-4 shrink-0 ${isActive ? "text-cn-p-accent" : "text-cn-p-ink-2"}`}
              />
              <span
                className={`text-xs font-light ${isActive ? "text-cn-p-ink" : "text-cn-p-ink-2"}`}
              >
                {entry.label}
              </span>
              {isActive && <Loader2 className="ml-auto h-3.5 w-3.5 animate-spin text-cn-p-accent" />}
            </li>
          );
        })}
      </ol>
    </div>
  );
}

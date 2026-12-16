"use client";

import { Check, CircleDashed, Lock } from "lucide-react";

/**
 * What a step will not let an applicant past, said *before* they press the
 * button rather than after.
 *
 * Every one of the three applications already refuses an unfinished step on
 * Continue (`validateStep`), and the review step prints the server's own
 * `missing_requirements` at the end. Neither of those tells somebody standing
 * on the documents step, looking at an upload form they could reasonably take
 * for optional, that Save and continue is closed until a file is attached —
 * the first only speaks once they have already been turned back, and the
 * second only at the very end. This is the standing version of the same
 * sentence: it names the requirement while there is still something to do
 * about it, and ticks off as each one is satisfied.
 *
 * It is deliberately **not** `role="alert"`: nothing has gone wrong and
 * nothing has just changed when it first renders, so announcing it would talk
 * over the step itself. The refusal at the top of the card keeps that job.
 *
 * `requirements` is `[{ label, met }]` and is derived from the same values
 * the wizard's own `validateStep` reads, so the two cannot disagree about
 * whether a step is finished. A step with nothing to list (every field on it
 * is an ordinary one, or the requirement does not apply to this applicant)
 * passes an empty list and renders nothing at all.
 *
 * `pendingTitle` / `readyTitle` let a step name the real action when the
 * default wording would mislead — e.g. documents, where choosing a file is
 * not enough until Add document has attached it.
 */
export default function StepRequirementNotice({
  requirements = [],
  pendingTitle,
  readyTitle,
}) {
  if (requirements.length === 0) return null;

  const isReady = requirements.every((requirement) => requirement.met);

  return (
    <div
      // The two tones the portal already uses for exactly these two states:
      // the review step's "your application is complete" panel, and the flat
      // tinted box every warning in the wizard is drawn in.
      className={`rounded-xl border p-4 ${
        isReady
          ? "border-cn-p-accent-soft bg-cn-p-ok-bg"
          : "border-cn-p-warn-bg bg-cn-p-warn-bg"
      }`}
    >
      <div className="flex items-start gap-3">
        {isReady ? (
          <Check className="mt-0.5 h-4 w-4 shrink-0 text-cn-p-accent" />
        ) : (
          <Lock className="mt-0.5 h-4 w-4 shrink-0 text-cn-p-warn" />
        )}
        <div className="min-w-0 space-y-2">
          <p
            className={`text-sm font-semibold ${
              isReady ? "text-cn-p-accent" : "text-cn-p-warn"
            }`}
          >
            {isReady
              ? readyTitle ||
                "This step has everything it needs — you can save and continue."
              : pendingTitle ||
                "You can't save and continue until this step has:"}
          </p>
          <ul className="space-y-1.5">
            {requirements.map((requirement) => (
              <li
                key={requirement.label}
                className="flex items-start gap-2 text-sm leading-relaxed font-light text-cn-p-ink"
              >
                {requirement.met ? (
                  <Check
                    aria-hidden="true"
                    className="mt-[3px] h-3.5 w-3.5 shrink-0 text-cn-p-accent"
                  />
                ) : (
                  <CircleDashed
                    aria-hidden="true"
                    className="mt-[3px] h-3.5 w-3.5 shrink-0 text-cn-p-warn"
                  />
                )}
                <span className={requirement.met ? "text-cn-p-ink-2" : undefined}>
                  {requirement.label}
                  <span className="sr-only">
                    {requirement.met ? " — done" : " — still to do"}
                  </span>
                </span>
              </li>
            ))}
          </ul>
        </div>
      </div>
    </div>
  );
}

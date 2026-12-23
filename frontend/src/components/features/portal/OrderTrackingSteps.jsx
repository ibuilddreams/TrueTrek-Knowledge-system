"use client";

import { Check, PackageX } from "lucide-react";
import { orderTrackingState } from "@/lib/products";

/**
 * Where a merch order has got to, drawn as a rail.
 *
 * It answers the one question somebody opens this screen with — "where is my
 * stuff" — which a status word on its own does not: "Processing" says nothing
 * about what is left. So all five steps are always visible, the ones behind
 * are ticked, and the one you are on is named in a sentence beneath.
 *
 * **Horizontal rather than a vertical list**, which is what this replaced.
 * Five stacked rows with a caption each ran taller than the modal they sat in,
 * so the receipt above them scrolled out of view to show a road that is mostly
 * empty. On a rail the whole journey reads in one glance and costs four lines.
 *
 * The labels under the dots are the steps' `short` spellings and are allowed
 * to wrap rather than truncate: at the narrowest this modal gets, five columns
 * are about 50px each, and a clipped "Deliver…" would hide the only word that
 * tells two steps apart. Wrapping makes the row two lines tall instead, which
 * costs nothing.
 *
 * A **cancelled** order shows the same rail with nothing lit, and says so.
 * Hiding the steps would leave the reader unsure the order ever existed;
 * lighting them would be a lie.
 *
 * Nothing here is a courier's tracking number — the shop has none to give, and
 * a "3-5 days" estimate would be a promise this product cannot keep.
 */
export default function OrderTrackingSteps({ status }) {
  const { steps, isCancelled, current, position, total } = orderTrackingState(status);

  return (
    <div className="grid gap-4">
      {isCancelled && (
        <p className="flex items-start gap-2.5 rounded-cn-p-sm bg-cn-p-neutral-bg px-3 py-2.5 text-[13px] leading-relaxed text-cn-p-ink-2">
          <PackageX
            aria-hidden="true"
            className="mt-px h-4 w-4 flex-none text-cn-p-muted"
          />
          This order was cancelled, so it did not go any further. If you were
          charged, the refund goes back to the way you paid.
        </p>
      )}

      {/* `grid-cols-5` rather than flex: equal columns are what keep the dots
          evenly spaced however long the label under each one is. */}
      <ol
        className="m-0 grid list-none grid-cols-5 p-0"
        aria-label={
          position ? `Step ${position} of ${total}` : "Order progress"
        }
      >
        {steps.map((step, index) => {
          const isFirst = index === 0;
          const isLast = index === steps.length - 1;
          return (
            <li
              key={step.status}
              aria-current={step.isCurrent ? "step" : undefined}
              className="grid justify-items-center gap-2"
            >
              {/* The dot sits on its own row with the two half-rails either
                  side of it, so the connecting line meets the dot's centre
                  rather than running under the label.

                  A segment is filled when the step on its *far* side has been
                  reached — never when merely the step behind it has. Keyed on
                  the previous step instead, the rail ran blue out of the
                  current dot and into the next one, which draws progress the
                  order has not made. */}
              <div className="grid w-full grid-cols-[1fr_auto_1fr] items-center">
                <span
                  aria-hidden="true"
                  className={`h-0.5 ${
                    isFirst
                      ? "bg-transparent"
                      : step.isDone
                        ? "bg-cn-p-accent"
                        : "bg-cn-p-line"
                  }`}
                />
                <span
                  aria-hidden="true"
                  className={`grid h-6 w-6 place-items-center rounded-full text-[10px] font-bold transition-colors duration-150 ${
                    step.isDone
                      ? "bg-cn-p-accent text-white"
                      : "border border-cn-p-line bg-cn-p-card text-cn-p-muted"
                  } ${
                    // A ring, not a bigger dot: the rail stays level while the
                    // step you are on still reads first.
                    step.isCurrent ? "ring-4 ring-cn-p-soft" : ""
                  }`}
                >
                  {step.isDone ? <Check className="h-3.5 w-3.5" /> : index + 1}
                </span>
                <span
                  aria-hidden="true"
                  className={`h-0.5 ${
                    isLast
                      ? "bg-transparent"
                      : steps[index + 1].isDone
                        ? "bg-cn-p-accent"
                        : "bg-cn-p-line"
                  }`}
                />
              </div>

              <span
                className={`px-0.5 text-center text-[10px] leading-[1.2] font-semibold ${
                  step.isCurrent
                    ? "text-cn-p-accent"
                    : step.isDone
                      ? "text-cn-p-ink-2"
                      : "text-cn-p-muted"
                }`}
              >
                {step.short}
              </span>
            </li>
          );
        })}
      </ol>

      {current && (
        <p className="text-center text-[13px] leading-relaxed text-cn-p-ink-2">
          <b className="font-semibold text-cn-p-ink">{current.label}.</b>{" "}
          {current.hint}
        </p>
      )}
    </div>
  );
}

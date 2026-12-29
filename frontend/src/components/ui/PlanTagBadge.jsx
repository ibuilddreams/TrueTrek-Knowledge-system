"use client";

import { planTierClass, planTierMarkClass } from "@/lib/planTiers";

// The chip that names a plan's rung of the metal ladder — one component for
// the three cards and three bundle cards on /pricing, the bundle rails on
// /curriculum and each bundle's own page, the way `DeliveryModeBadge` is the
// one chip for a course's type. A reader meets the same words in the same
// colour on all four surfaces, which is the whole value of a ladder.
//
// The label and the tier both come from the card's own data, and the colour
// is derived from the tier rather than passed in, so a plan cannot be given a
// name from one rung and the colour of another.
//
// It is deliberately *not* dimmed or re-coloured when its card is selected:
// the colour here says which rung the plan is, which does not change with
// what the reader has clicked. Selection is shown by the card's own border
// and shadow.
//
// `tone="raised"` is the bundle page's banner, where the chip sits on paper
// rather than on a white card and so needs its own edge — a shadow, and an
// icon disc in the tier's colour reversed. The default `flat` tone is the
// card chip. Both are the same words in the same colour; only the lift
// differs, so the two can never read as two different labels.

const TONES = {
  flat: "px-3 py-1",
  raised: "py-1 pr-3 pl-1 shadow-cn-1",
};

export default function PlanTagBadge({
  label,
  tier,
  icon: Icon,
  tone = "flat",
  className = "",
}) {
  if (!label) return null;

  const isRaised = tone === "raised";

  return (
    <span
      // `justify-center text-center` is for the narrowest phones only: the
      // longest of these labels ("Platinum pathway membership") is about
      // 248px set, which fits one line in a card from 375px up and wraps
      // below it. Centred, a wrapped chip reads as a tidy two-line lozenge
      // instead of a ragged one — which is also why the raised tone sets a
      // *minimum* height rather than a fixed one.
      className={`inline-flex w-fit max-w-full items-center justify-center gap-2 rounded-full border text-center text-cn-xs font-semibold tracking-[0.08em] uppercase ${
        TONES[tone] || TONES.flat
      } ${isRaised ? "min-h-[30px]" : ""} ${planTierClass(
        tier,
      )} ${className}`}
    >
      {isRaised && Icon && (
        <span
          className={`grid h-[22px] w-[22px] flex-none place-items-center rounded-full ${planTierMarkClass(
            tier,
          )}`}
        >
          <Icon aria-hidden="true" className="h-3 w-3" />
        </span>
      )}
      {label}
    </span>
  );
}

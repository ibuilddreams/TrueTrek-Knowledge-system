"use client";

import Link from "next/link";
import { CN_BTN_PRIMARY, CN_BTN_SECONDARY } from "@/components/ui/cobaltStyles";
import { UNAVAILABLE_LABEL, UNAVAILABLE_NOTE } from "@/data/pricingPlans";

// One plan on the pricing page: the kind of payment it is, what it opens, the
// headline figure, what it includes and its one action.
//
// A plan that is not sellable yet renders its action as a disabled control
// reading "Coming soon" with the reason under it, rather than a button that
// would take a payment nothing behind it can honour. That is decided by the
// plan's own `isAvailable`, so the card never has to know which plans those
// are.
export default function PricingPlanCard({ plan, revealDelay = 0 }) {
  const isLink = plan.isAvailable && plan.href;

  return (
    <article
      id={`pricing-plan-${plan.id}`}
      data-cn-reveal
      style={{ "--cn-d": revealDelay }}
      className={`cn-reveal flex flex-col gap-4 rounded-cn-lg bg-white p-8 ${
        plan.isFeatured
          ? "border-2 border-cn-accent shadow-cn-3"
          : "border border-cn-rule shadow-cn-1"
      }`}
    >
      <span
        className={`inline-flex w-fit items-center rounded-full px-3 py-1 text-cn-xs font-semibold tracking-[0.08em] uppercase ${
          plan.isFeatured
            ? "bg-cn-accent text-white"
            : "bg-cn-paper-2 text-cn-ink-2"
        }`}
      >
        {plan.kind}
      </span>

      <div className="grid gap-1.5">
        <h3 className="text-cn-xl font-bold tracking-[-0.02em] text-cn-ink">
          {plan.name}
        </h3>
        <p className="text-cn-sm text-cn-ink-2">{plan.summary}</p>
      </div>

      <div>
        <p className="flex flex-wrap items-baseline gap-2">
          <span className="text-cn-3xl font-extrabold tracking-[-0.03em] text-cn-ink tabular-nums">
            {plan.price}
          </span>
          <span className="text-cn-sm font-medium text-cn-muted">
            {plan.priceSuffix}
          </span>
        </p>
        {plan.priceNote && (
          <p className="mt-1 text-cn-sm text-cn-muted">{plan.priceNote}</p>
        )}
      </div>

      <ul className="m-0 grid list-none gap-2.5 p-0 text-cn-sm text-cn-ink-2">
        {plan.features.map((feature) => (
          <li key={feature} className="flex items-start gap-3">
            <span
              aria-hidden="true"
              className="mt-[7px] h-1.5 w-1.5 flex-none rounded-full bg-cn-accent"
            />
            {feature}
          </li>
        ))}
      </ul>

      {/* `mt-auto` holds every card's action on one line however long the
          list above it runs. */}
      <div className="mt-auto grid gap-2 pt-2">
        {isLink ? (
          <Link
            href={plan.href}
            className={`${plan.isFeatured ? CN_BTN_PRIMARY : CN_BTN_SECONDARY} w-full no-underline`}
          >
            {plan.actionLabel}
          </Link>
        ) : (
          <>
            {/* Neutral rather than a faded copy of the live action: a greyed
                primary still reads as a button somebody should press, and the
                point of this state is that there is nothing to press yet. */}
            <button
              type="button"
              disabled
              aria-describedby={`pricing-plan-${plan.id}-note`}
              className="inline-flex h-[50px] w-full cursor-not-allowed items-center justify-center gap-2 rounded-cn-sm border border-cn-rule bg-cn-paper-2 px-6 text-sm font-semibold text-cn-muted"
            >
              {UNAVAILABLE_LABEL}
            </button>
            <p
              id={`pricing-plan-${plan.id}-note`}
              className="m-0 text-center text-cn-xs text-cn-muted"
            >
              {UNAVAILABLE_NOTE}
            </p>
          </>
        )}
      </div>
    </article>
  );
}

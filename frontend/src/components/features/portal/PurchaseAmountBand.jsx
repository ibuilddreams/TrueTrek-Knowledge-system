"use client";

import StatusBadge from "@/components/ui/StatusBadge";

/**
 * The figure and the state, at the top of a purchase dialog.
 *
 * One band rather than a loose number beside a loose pill: what somebody
 * checks first is how much and whether it went through, and those two belong
 * on the same surface so the eye lands on them together.
 *
 * The amount is `tabular-nums` because this sits directly above a column of
 * line prices, and proportional digits make the two disagree about where the
 * decimal point is.
 */
export default function PurchaseAmountBand({ label = "Total paid", amount, status }) {
  return (
    <div className="flex flex-wrap items-center justify-between gap-3 rounded-cn-p-sm border border-cn-p-line bg-cn-p-page px-4 py-3.5">
      <div className="grid gap-0.5">
        <span className="text-[11px] font-semibold tracking-[0.08em] text-cn-p-muted uppercase">
          {label}
        </span>
        <span className="text-[28px] leading-none font-extrabold tracking-[-0.02em] tabular-nums text-cn-p-ink">
          {amount}
        </span>
      </div>
      <StatusBadge tone="cobalt" size="lg" status={status} />
    </div>
  );
}

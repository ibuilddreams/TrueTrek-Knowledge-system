"use client";

import PurchaseThumbnail from "./PurchaseThumbnail";

/**
 * What a purchase was made of, as rows.
 *
 * `lines` is `{ key, name, meta, quantity, amount, item, icon }`, built by the
 * caller — a payment's items and an order's items are two different shapes on
 * the server, and normalising them here would mean this file knowing about
 * both. `item` is whatever `PurchaseThumbnail` needs to find a picture; a
 * caller that passes none gets the icon tile, which is the right answer for a
 * membership.
 *
 * The quantity is a chip rather than "×2" glued to the name, because the name
 * is what you scan down and a number tucked inside it is the thing people
 * miss when they are checking they were charged for the right count.
 */
export default function PurchaseLineItems({ lines = [], total, totalLabel = "Total" }) {
  return (
    <div className="grid gap-3">
      {lines.map((line) => (
        <div key={line.key} className="flex items-center justify-between gap-3">
          <span className="flex min-w-0 items-center gap-3">
            <PurchaseThumbnail
              item={line.item}
              icon={line.icon}
              alt={line.name}
              size="h-10 w-10"
            />
            <span className="min-w-0">
              <b className="block text-sm font-semibold text-cn-p-ink">{line.name}</b>
              {line.meta && (
                <span className="block text-[13px] text-cn-p-muted">{line.meta}</span>
              )}
            </span>
          </span>
          <span className="flex flex-none items-center gap-2.5">
            {line.quantity > 1 && (
              <span className="inline-flex h-5 items-center rounded-full bg-cn-p-neutral-bg px-2 text-[11px] font-semibold text-cn-p-ink-2">
                ×{line.quantity}
              </span>
            )}
            <span className="text-sm font-semibold tabular-nums text-cn-p-ink">
              {line.amount}
            </span>
          </span>
        </div>
      ))}

      {total && (
        <div className="flex items-center justify-between gap-4 border-t border-cn-p-line pt-2.5">
          <b className="text-sm text-cn-p-ink">{totalLabel}</b>
          <b className="text-sm tabular-nums text-cn-p-ink">{total}</b>
        </div>
      )}
    </div>
  );
}

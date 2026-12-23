"use client";

/**
 * A titled block inside a purchase dialog.
 *
 * Exists so the two dialogs that show a purchase — the payment's and the
 * order's — cannot drift into two different rhythms. The heading row carries
 * an optional `aside` for the thing that belongs beside a title rather than
 * inside the block ("Step 2 of 5", an item count), which is what keeps those
 * out of the body and off a line of their own.
 *
 * `bare` drops the panel for a block that is already a list of rows with their
 * own rules — a panel around a panel reads as a mistake.
 */
export default function PurchaseSection({ title, aside, bare = false, children }) {
  return (
    <section className="grid gap-2">
      <div className="flex items-baseline justify-between gap-3">
        <h3 className="text-[13px] font-semibold text-cn-p-ink">{title}</h3>
        {aside && <span className="text-[13px] text-cn-p-muted">{aside}</span>}
      </div>
      {bare ? (
        children
      ) : (
        <div className="rounded-cn-p-sm border border-cn-p-line bg-cn-p-page p-3.5">
          {children}
        </div>
      )}
    </section>
  );
}

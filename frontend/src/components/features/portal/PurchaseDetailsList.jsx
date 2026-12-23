"use client";

/**
 * The identifiers and the payment facts, as a definition list.
 *
 * Two columns on anything but a phone, because these are four short pairs and
 * stacking them makes a tall column of mostly whitespace — which is what the
 * single-column version of this screen looked like.
 *
 * A `<dl>` rather than rows of `<span>`s: these genuinely are term/definition
 * pairs, and a screen reader announcing "Order number, CN-QUR3E8L8" is the
 * whole reason the markup exists.
 *
 * Entries whose value is empty are dropped by the caller, not hidden here, so
 * a half-filled list never leaves a label standing over nothing.
 */
export default function PurchaseDetailsList({ items = [] }) {
  const visible = items.filter((item) => item.value);
  if (visible.length === 0) return null;

  return (
    <dl className="m-0 grid gap-x-6 gap-y-3 sm:grid-cols-2">
      {visible.map((item) => (
        <div key={item.label} className="grid gap-0.5">
          <dt className="text-[11px] font-semibold tracking-[0.06em] text-cn-p-muted uppercase">
            {item.label}
          </dt>
          <dd
            className={`m-0 text-sm font-medium break-words text-cn-p-ink ${
              item.mono ? "font-mono tracking-tight" : ""
            }`}
          >
            {item.value}
          </dd>
        </div>
      ))}
    </dl>
  );
}

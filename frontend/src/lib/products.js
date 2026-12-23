// Everything the store and the admin portal need to say about a product, in
// one place — the same reason `lib/courseLevel.js` and
// `lib/courseDeliveryMode.js` exist for the catalog.

/** Prints money the way `formatCoursePrice` does: no cents unless there are any. */
export function formatProductPrice(amount) {
  const value = Number(amount);
  if (!Number.isFinite(value)) return "—";
  if (value <= 0) return "Free";
  const hasCents = !Number.isInteger(value);
  return `$${value.toLocaleString(undefined, {
    minimumFractionDigits: hasCents ? 2 : 0,
    maximumFractionDigits: 2,
  })}`;
}

/**
 * What a card prints over its buttons.
 *
 * A listing whose options cost different amounts is advertised as a floor
 * ("From $19.24"), never as one of its prices — the client's own listings read
 * that way, and printing the cheapest variant's price flat would be a price a
 * buyer picking any other option never sees.
 */
export function formatProductPriceRange(product) {
  const from = formatProductPrice(product?.price_from);
  if (!product?.has_price_range) return from;
  return `From ${from}`;
}

/**
 * "Available in 3 colors · 1 size" — the line under the price.
 *
 * Returns null when there is nothing to say (a one-size mug), so a card never
 * carries an empty row where another card has a real one.
 */
export function formatOptionSummary(summary) {
  if (!summary) return null;
  const parts = [];
  if (summary.colors > 0) {
    parts.push(`${summary.colors} color${summary.colors === 1 ? "" : "s"}`);
  }
  if (summary.sizes > 0) {
    parts.push(`${summary.sizes} size${summary.sizes === 1 ? "" : "s"}`);
  }
  if (parts.length === 0) return null;
  return `Available in ${parts.join(" · ")}`;
}

/*
 * There is deliberately no hardcoded category list here any more.
 *
 * Categories became a table an admin maintains (`products.ProductCategory`),
 * so a list in the bundle would go stale the moment somebody added one. Every
 * screen that needs them fetches `productsService.getProductCategories()`
 * instead. What stays here are the vocabularies the *server* defines and no
 * admin can change — the two status lists below.
 */

export const PRODUCT_STATUS_OPTIONS = [
  { value: "DRAFT", label: "Draft" },
  { value: "PUBLISHED", label: "Published" },
  { value: "ARCHIVED", label: "Archived" },
];

/** The lifecycle an order moves through, in the order an admin moves it. */
/**
 * The journey a merch order takes, as a buyer reads it.
 *
 * Deliberately **not** `ORDER_STATUS_OPTIONS` reordered: that list is the
 * admin's vocabulary, where every status is a thing you can set. This is a
 * progression, and `CANCELLED` is missing from it on purpose — a cancelled
 * order did not reach a step on this road, it left it, which is why
 * `orderTrackingState` reports that separately rather than as a sixth dot.
 *
 * `PENDING` is "placed, not yet paid". It is the first step rather than a
 * failure state because that is exactly what it is: the order exists and the
 * stock is held; the payment is what has not landed.
 */
export const ORDER_TRACKING_STEPS = [
  {
    status: "PENDING",
    // `short` is what fits under a dot on a rail five columns wide; `label`
    // is the sentence that names where the order actually is. Two spellings
    // rather than one truncated with an ellipsis, which would hide the only
    // word that distinguishes two steps.
    short: "Placed",
    label: "Order placed",
    hint: "We have your order and your items are reserved.",
  },
  {
    status: "PAID",
    short: "Paid",
    label: "Payment received",
    hint: "Your payment has cleared.",
  },
  {
    status: "PROCESSING",
    short: "Prepared",
    label: "Being prepared",
    hint: "Your order is being made and packed.",
  },
  {
    status: "SHIPPED",
    short: "Shipped",
    label: "On its way",
    hint: "Your order has left us.",
  },
  {
    status: "DELIVERED",
    short: "Delivered",
    label: "Delivered",
    hint: "Your order has arrived.",
  },
];

/**
 * Where an order has got to, as steps a tracker can render.
 *
 * Every step up to and including the current one is `isDone`; the current one
 * is also `isCurrent`. A status this list has never heard of leaves nothing
 * marked rather than guessing — a tracker that invents progress is worse than
 * one that shows none.
 */
export function orderTrackingState(status) {
  const isCancelled = status === "CANCELLED";
  const index = ORDER_TRACKING_STEPS.findIndex((step) => step.status === status);
  const steps = ORDER_TRACKING_STEPS.map((step, position) => ({
    ...step,
    // A cancelled order shows the road it was on, with nothing lit.
    isDone: !isCancelled && index >= 0 && position <= index,
    isCurrent: !isCancelled && position === index,
  }));
  return {
    isCancelled,
    isComplete: status === "DELIVERED",
    steps,
    current: index >= 0 && !isCancelled ? steps[index] : null,
    // 1-based, for "Step 2 of 5". Null rather than 0 when there is no step to
    // be on, so a caller renders nothing instead of "Step 0".
    position: index >= 0 && !isCancelled ? index + 1 : null,
    total: ORDER_TRACKING_STEPS.length,
  };
}

export const ORDER_STATUS_OPTIONS = [
  { value: "PENDING", label: "Pending" },
  { value: "PAID", label: "Paid" },
  { value: "PROCESSING", label: "Processing" },
  { value: "SHIPPED", label: "Shipped" },
  { value: "DELIVERED", label: "Delivered" },
  { value: "CANCELLED", label: "Cancelled" },
];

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
export const ORDER_STATUS_OPTIONS = [
  { value: "PENDING", label: "Pending" },
  { value: "PAID", label: "Paid" },
  { value: "PROCESSING", label: "Processing" },
  { value: "SHIPPED", label: "Shipped" },
  { value: "DELIVERED", label: "Delivered" },
  { value: "CANCELLED", label: "Cancelled" },
];

import { BookOpen, Package, Route, Sparkles } from "lucide-react";

/**
 * The payments vocabulary, in one place.
 *
 * Held in the client for the same reason `lib/courseDeliveryMode.js` and
 * `lib/warRoom.js` are: these are labels and icons the admin screen renders,
 * they have no server-side counterpart worth fetching, and a filter dropdown
 * that had to wait on a request would be a dropdown that pops in.
 *
 * Mirrors `payments.models.Payment.Kind` / `.Status`.
 */

export const PAYMENT_STATUS_OPTIONS = [
  { value: "PENDING", label: "Pending" },
  { value: "PAID", label: "Paid" },
  { value: "FAILED", label: "Failed" },
  { value: "CANCELLED", label: "Cancelled" },
  { value: "REFUNDED", label: "Refunded" },
];

export const PAYMENT_KIND_OPTIONS = [
  { value: "COURSE", label: "Course" },
  { value: "PATHWAY", label: "Pathway" },
  { value: "MEMBERSHIP", label: "Membership" },
  { value: "PRODUCT_ORDER", label: "Store order" },
];

/** What a row's kind chip shows. */
export const PAYMENT_KIND_META = {
  COURSE: { label: "Course", icon: BookOpen },
  PATHWAY: { label: "Pathway", icon: Route },
  MEMBERSHIP: { label: "Membership", icon: Sparkles },
  PRODUCT_ORDER: { label: "Store order", icon: Package },
};

export function paymentKindMeta(kind) {
  return PAYMENT_KIND_META[kind] || { label: kind || "Payment", icon: Sparkles };
}

/**
 * An amount with its currency, for a table that may one day hold two.
 *
 * Whole figures print without cents, as every other price in the product
 * does (`lib/store.formatCoursePrice`), but zero prints as "$0.00" rather
 * than "Free": on a ledger, a payment of nothing is a fact about that row,
 * not an offer.
 */
export function formatPaymentAmount(amount, currency = "USD", { exact = false } = {}) {
  const value = Number(amount);
  if (!Number.isFinite(value)) return "—";
  try {
    return new Intl.NumberFormat("en-US", {
      style: "currency",
      currency: (currency || "USD").toUpperCase(),
      // A whole amount prints as "$249" in a table, where a column of
      // ".00" is noise. `exact` is for the one place that sits beside a
      // figure somebody else rendered — the payment dialog, where Stripe's
      // own frame writes "$249.00" two inches away and two spellings of one
      // number reads as two numbers.
      minimumFractionDigits: !exact && Number.isInteger(value) && value !== 0 ? 0 : 2,
      maximumFractionDigits: 2,
    }).format(value);
  } catch {
    // An unknown currency code should still print a number.
    return `${(currency || "").toUpperCase()} ${value.toFixed(2)}`;
  }
}

/**
 * How a payment was made, for a receipt line.
 *
 * Not every payment is a card: Stripe Checkout offers Link, Cash App Pay and a
 * bank debit, and for those there is no last four to print — only the method's
 * name. Returns null when Stripe told us neither, so the row is left out
 * rather than printing an empty one.
 */
export function formatPaymentMethod(payment) {
  const brand = (payment?.card_brand || "").trim();
  const last4 = (payment?.card_last4 || "").trim();
  if (last4) return `${brand || "Card"} \u00b7\u00b7\u00b7\u00b7${last4}`;
  if (!brand) return null;
  // "visa" from Stripe, "Link" from our own table — both read as a name here.
  return brand.charAt(0).toUpperCase() + brand.slice(1);
}

/**
 * What a purchase row should be called.
 *
 * The things bought, not the payment's own description — which for merch is
 * "Store order CN-QUR3E8L8" and told a buyer nothing they could recognise,
 * while repeating a reference the row prints underneath it anyway. A tumbler
 * is a tumbler.
 *
 * Falls back to the description, then to the kind, so a line-less payment
 * (none exist, but nothing here depends on that) still has a name.
 */
export function purchaseTitle(purchase) {
  const items = purchase?.items || [];
  if (items.length === 1) return items[0].label;
  if (items.length > 1) {
    return `${items[0].label} + ${items.length - 1} more`;
  }
  return purchase?.description || paymentKindMeta(purchase?.kind).label;
}

/**
 * The line under it: what kind of thing this was, and its order number when
 * there is a parcel to quote one for.
 */
export function purchaseSubtitle(purchase) {
  return [paymentKindMeta(purchase?.kind).label, purchase?.order?.reference]
    .filter(Boolean)
    .join(" \u00b7 ");
}

/**
 * The single sentence a row's delivery state reads as.
 *
 * `status` is about money and `fulfilled_at` is about what the buyer got, and
 * the pair that matters is "paid, and still not delivered" — the only state on
 * this table somebody has to act on.
 */
export function paymentFulfilmentLabel(payment) {
  if (!payment) return "";
  if (payment.needs_attention) return "Needs attention";
  if (payment.is_fulfilled) return "Delivered";
  if (payment.status === "PENDING") return "Awaiting payment";
  if (payment.status === "REFUNDED") return "Refunded";
  return "Not delivered";
}

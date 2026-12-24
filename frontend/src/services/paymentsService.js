import { backendClient } from "./apiClient";

/**
 * Payments — Stripe hosted Checkout.
 *
 * Every purchase in the product goes through `startCheckout`: a course, a
 * pathway bundle, a membership period and a Store order. The browser names
 * **what** it is buying and never what it costs — the server prices it
 * (`backend/payments/quotes.py`) — and the answer is a URL on Stripe's own
 * domain to send the buyer to.
 *
 * That redirect is the point: the card is typed on Stripe's page, so no card
 * number ever reaches this app, there is nothing here to validate and nothing
 * to store. See `constants/checkout.js` for the wording the screens carry.
 */

/** The kinds the server will sell. Mirrors `payments.models.Payment.Kind`. */
export const PAYMENT_KINDS = {
  COURSE: "COURSE",
  PATHWAY: "PATHWAY",
  MEMBERSHIP: "MEMBERSHIP",
  PRODUCT_ORDER: "PRODUCT_ORDER",
};

/**
 * Open a checkout and get back where to send the browser.
 *
 * `payload` is `{ kind, ...fields for that kind }`:
 *   COURSE         → `course_ids`, optional `referral_code`
 *   PATHWAY        → `pathway_ids`, optional `voucher_code`, or `bundle` (`core` | `pro` | `flagship`)
 *   MEMBERSHIP     → `plan`, `interval`, optional `sponsor_code`
 *   PRODUCT_ORDER  → `order_id`
 */
export async function startCheckout(payload) {
  return backendClient.post("/payments/checkout/", payload);
}

/** Read a payment back by its reference — what the return page polls. */
export async function getPayment(reference) {
  return backendClient.get(`/payments/${reference}/`);
}

/**
 * Settle a payment now rather than waiting for Stripe's webhook.
 *
 * The return page calls this on arrival. It is not a convenience: a
 * deployment with no public webhook endpoint would otherwise take money and
 * grant nothing, and a webhook that is merely slow would leave the buyer on a
 * spinner. The server runs both paths through one lock, so whichever lands
 * first does the work.
 *
 * The timeout is the point at which waiting stops being useful rather than a
 * verdict on the payment: this call settles the money *and* hands over what
 * was bought, so a request still open after this long is one the buyer should
 * stop staring at — the return page simply asks again, and a server that was
 * merely slow has finished by then. Dropping the connection costs nothing,
 * because the work is idempotent and whoever gets there first does it.
 */
export async function confirmPayment(reference) {
  return backendClient.post(`/payments/${reference}/`, {}, { timeoutMs: 25000 });
}

/**
 * Everything this account has paid for, newest first.
 *
 * Declined cards and abandoned baskets are left out server-side — a purchase
 * history that listed them would be a log, not a history. A merch purchase
 * carries the parcel it paid for on `order`, read live rather than from the
 * payment's own snapshot of the moment it landed.
 */
export async function getMyPayments({ page = 1, pageSize = 10 } = {}) {
  const params = new URLSearchParams();
  params.set("page", page);
  params.set("page_size", pageSize);
  return backendClient.get(`/payments/my/?${params.toString()}`);
}

// --- Admin -----------------------------------------------------------------

export async function getAdminPayments({
  page = 1,
  pageSize = 10,
  search,
  status,
  kind,
  needsAttention,
  dateFrom,
  dateTo,
} = {}) {
  const params = new URLSearchParams();
  params.set("page", page);
  params.set("page_size", pageSize);
  if (search) params.set("search", search);
  if (status) params.set("status", status);
  if (kind) params.set("kind", kind);
  if (needsAttention) params.set("needs_attention", "1");
  if (dateFrom) params.set("date_from", dateFrom);
  if (dateTo) params.set("date_to", dateTo);
  return backendClient.get(`/payments/admin/?${params.toString()}`);
}

export async function getAdminPaymentStats() {
  return backendClient.get("/payments/admin/stats/");
}

/** Hand over what a paid payment bought, after it failed to the first time. */
export async function retryPaymentFulfilment(paymentId) {
  return backendClient.post(`/payments/admin/${paymentId}/fulfil/`, {});
}

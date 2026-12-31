// The membership offer printed beside a pathway's price: what a pathway is
// worth, struck through, against what a member pays for it.
//
// Every figure the product charges still comes from the catalog
// (`pathway.base_price`) or from `pricingPlans.js`. Nothing here is ever
// charged — this module only decides what is *shown next to* a price, which
// is the same job `planWasPrice` already does for the membership cards, and
// it follows that function's rule: a comparison figure is printed only when
// it is genuinely higher than what is being asked for.
//
// Keep `PATHWAY_LIST_PRICE` in step with the client's own pricing sheet. It
// is deliberately one figure for the whole catalog rather than a multiple of
// each bundle's price: it is the value a pathway is quoted at, not a discount
// worked out per row, so a reader comparing two pathways is reading the same
// anchor twice.

import { PRICING_PLANS } from "./pricingPlans";
import { formatCoursePrice } from "@/lib/store";

/** What a pathway is quoted at before any discount — the struck-through figure. */
export const PATHWAY_LIST_PRICE = 2000;

/** What one course works out at on a membership, lowest plan first.
 *
 * The client's line is "with membership, it's only $10 or $5 a course": $10 on
 * the entry membership and $5 once a second pathway is open on the plan above
 * it. Printed as a range rather than one figure because which of the two a
 * reader gets depends on the plan they choose.
 */
export const MEMBER_COURSE_PRICE_HIGH = 10;
export const MEMBER_COURSE_PRICE_LOW = 5;

/** The cheapest membership that opens a pathway, as a monthly figure.
 *
 * Read off `PRICING_PLANS` rather than written down again, so a change to the
 * Personal Plan's price moves this line with it instead of leaving two numbers
 * on one page disagreeing. Returns null if no plan carries a monthly price,
 * in which case the membership line is simply not printed.
 */
export function membershipMonthlyFrom() {
  const monthly = PRICING_PLANS.map((plan) => Number(plan.monthlyPrice)).filter(
    (price) => Number.isFinite(price) && price > 0,
  );
  return monthly.length > 0 ? Math.min(...monthly) : null;
}

/** The struck-through figure to print beside a pathway's price, or null.
 *
 * Null when the pathway costs the same as the anchor or more — a struck figure
 * that is not above the price beside it is either meaningless or a claim about
 * a saving nobody is making. Custom pathways (`is_custom`) are priced by adding
 * their courses up, so they are never quoted against the catalog's anchor.
 */
export function pathwayListPrice(pathway) {
  if (pathway?.is_custom) return null;
  const price = Number(pathway?.base_price);
  if (!Number.isFinite(price) || price <= 0) return null;
  return PATHWAY_LIST_PRICE > price ? PATHWAY_LIST_PRICE : null;
}

/** "$2,000", ready to print. */
export function formatListPrice() {
  return formatCoursePrice(PATHWAY_LIST_PRICE);
}

/** The sentence under a pathway's price, or null when there is no plan to quote.
 *
 * One wording, written once, so the pricing page, the pathway page, the store
 * cards and the portal picker cannot drift apart on what membership costs.
 */
export function membershipOfferText() {
  const monthly = membershipMonthlyFrom();
  if (monthly === null) return null;
  return `With membership, from ${formatCoursePrice(monthly)} a month.`;
}

/** The same offer in as few words as a card footer has room for. */
export function membershipOfferShortText() {
  const monthly = membershipMonthlyFrom();
  if (monthly === null) return null;
  return `${formatCoursePrice(monthly)}/mo with membership`;
}

/** The single-course version of the offer: what one course works out at on a
 * membership. Printed on the one-time plan's card, where a bundle's
 * "$59 a month" would be the wrong unit.
 */
export function membershipCourseOfferText() {
  return `On a membership that works out at about ${formatCoursePrice(
    MEMBER_COURSE_PRICE_HIGH,
  )} — ${formatCoursePrice(MEMBER_COURSE_PRICE_LOW)} a course.`;
}

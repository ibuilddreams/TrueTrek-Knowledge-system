// The three ways to pay, in one place, for the pricing page to render.
//
// Membership prices are also published by `/memberships/plans/`; this file is
// the page's copy of that offer so the cards can render before the catalog
// request returns. Keep the two in step when a figure changes.
//
// Personal is the lower membership and Team Access the higher one. Yearly is
// eleven months' price on Team Access — the client's "one month free" — and
// $625 on Personal, which is the figure the client named rather than a
// multiple of the monthly price.
//
// Each card carries its own `tag` and `tier`: the tag is the words in the
// chip and the tier is the rung of the metal ladder it is coloured by, both
// resolved through `lib/planTiers.js` so the wording and the colour cannot
// drift apart.
//
// `wasPrice` / `monthlyWasPrice` are the struck-through figure printed beside
// the price: what the plan used to cost, shown only so the current price can
// be read against it. Nothing is ever charged from them — every real figure
// is `price` / `monthlyPrice` / `yearlyPrice` — and the yearly prices carry
// no such figure, because only the monthly ones have come down.

import { ROUTES } from "@/constants/routes";
import { PLAN_TIERS } from "@/lib/planTiers";

/** The one-time plan's price range, and the floor a single course starts at.
 *
 * Written as a range rather than read off the catalog because it is a headline
 * for the whole shelf, and because per-pathway prices are shown to signed-in
 * accounts only (`usePathwayPricing`) — the exact figures live in the table
 * further down the page, behind that same rule. Keep it in step with the
 * seeded `base_price` spread in `PATHWAY_DEFS`.
 */
export const PATHWAY_PRICE_RANGE = "$199–$549";
export const SINGLE_COURSE_FROM = "$20";
export const SINGLE_COURSE_WAS = "$65";

export const BILLING_INTERVALS = {
  MONTHLY: "MONTHLY",
  YEARLY: "YEARLY",
};

export const PRICING_PLANS = [
  {
    id: "single-course",
    tag: "One-time visit",
    tier: PLAN_TIERS.ONE_TIME,
    name: "Single course",
    summary: "Buy one course and start there.",
    price: SINGLE_COURSE_FROM,
    wasPrice: SINGLE_COURSE_WAS,
    priceSuffix: "once",
    priceNote: "Includes a free diagnostic and a daily drill preview",
    features: [
      "One course, paid once",
      "Free diagnostic",
      "Daily drill preview",
    ],
    actionLabel: "Browse courses",
    // `/courses` is only a course's own page (`/courses/<slug>`). The public
    // catalog lists courses inside each pathway, so this is the shelf a
    // visitor can actually open.
    href: ROUTES.PATHWAYS,
    isAvailable: true,
    isFeatured: false,
  },
  {
    id: "personal",
    plan: "PERSONAL",
    tag: "Bronze membership",
    tier: PLAN_TIERS.BRONZE,
    name: "Personal Plan",
    summary: "An included pathway while you stay subscribed.",
    monthlyPrice: 59,
    monthlyWasPrice: 110,
    yearlyPrice: 625,
    features: [
      "Access to one pathway",
      "Every course in that pathway, ready to learn",
      "Live classes for enrolled courses",
      "Cancel anytime — access to period end",
    ],
    actionLabel: "Start Personal",
    isAvailable: true,
    isFeatured: true,
  },
  {
    id: "all-access",
    plan: "ALL_ACCESS",
    tag: "Copper membership",
    tier: PLAN_TIERS.COPPER,
    name: "Team Access",
    summary: "Two pathways of your choice, for the whole team.",
    monthlyPrice: 119,
    monthlyWasPrice: 230,
    yearlyPrice: 1309,
    // Eleven months' price, so the line under the yearly figure can say what
    // the client asked it to say rather than a saving worked out on the page.
    yearlyNote: "One month free compared with paying monthly",
    features: [
      "Access to 2 pathways of your choice",
      "Every course in those pathways, ready to learn",
      "Advisor access free once a month; a fee applies after that",
      "Cancel anytime — access to period end",
    ],
    actionLabel: "Start Team Access",
    isAvailable: true,
    isFeatured: false,
  },
];

export function planPrice(plan, interval) {
  if (!plan?.monthlyPrice) return null;
  return interval === BILLING_INTERVALS.YEARLY ? plan.yearlyPrice : plan.monthlyPrice;
}

/** The struck-through figure to print beside a membership's price, or null.
 *
 * Monthly only: the yearly prices are unchanged, so a yearly card has nothing
 * to strike through. Returns null when the old figure is missing or is not
 * actually higher than what is charged now.
 */
export function planWasPrice(plan, interval) {
  if (interval === BILLING_INTERVALS.YEARLY) return null;
  const was = Number(plan?.monthlyWasPrice);
  const now = Number(plan?.monthlyPrice);
  if (!Number.isFinite(was) || !Number.isFinite(now)) return null;
  return was > now ? was : null;
}

export function planPriceSuffix(interval) {
  return interval === BILLING_INTERVALS.YEARLY ? "/ year" : "/ month";
}

/** What a year saves against twelve monthly payments, or null when the plan
 * has no yearly price or yearly is not actually cheaper.
 *
 * Worked out rather than written down, because the two plans no longer save
 * the same amount — Personal's yearly figure is the client's own number and
 * Team Access's is eleven months' price, so a single hard-coded sentence
 * ("two months free") was wrong on both the moment those figures changed.
 */
export function planYearlySaving(plan) {
  const monthly = Number(plan?.monthlyPrice);
  const yearly = Number(plan?.yearlyPrice);
  if (!Number.isFinite(monthly) || !Number.isFinite(yearly)) return null;
  const saving = monthly * 12 - yearly;
  return saving > 0 ? Math.round(saving * 100) / 100 : null;
}

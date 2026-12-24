// The three ways to pay, in one place, for the pricing page to render.
//
// Membership prices are also published by `/memberships/plans/`; this file is
// the page's copy of that offer so the cards can render before the catalog
// request returns. Keep the two in step when a figure changes.
//
// Personal is the limited membership (Tiers 1–4). All Access is the higher
// plan and opens every published pathway. Yearly is ten months' price until
// the client names the live annual figures.

import { ROUTES } from "@/constants/routes";

/** The one-time plan's price range, and the floor a single course starts at.
 *
 * Written as a range rather than read off the catalog because it is a headline
 * for the whole shelf, and because per-pathway prices are shown to signed-in
 * accounts only (`usePathwayPricing`) — the exact figures live in the table
 * further down the page, behind that same rule. Keep it in step with the
 * seeded `base_price` spread in `PATHWAY_DEFS`.
 */
export const PATHWAY_PRICE_RANGE = "$199–$549";
export const SINGLE_COURSE_FROM = "about $20";

export const BILLING_INTERVALS = {
  MONTHLY: "MONTHLY",
  YEARLY: "YEARLY",
};

export const PRICING_PLANS = [
  {
    id: "single-course",
    kind: "One-time",
    name: "Single course",
    summary: "Buy one course and start there.",
    price: SINGLE_COURSE_FROM,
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
    kind: "Membership",
    name: "Personal Plan",
    summary: "Included pathways while you stay subscribed.",
    monthlyPrice: 59,
    yearlyPrice: 590,
    features: [
      "Pathways in Tiers 1–4",
      "Every course in those pathways, ready to learn",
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
    kind: "Membership",
    name: "All Access",
    summary: "The full Cool Nerdz pathway catalog.",
    monthlyPrice: 119,
    yearlyPrice: 1190,
    features: [
      "All published pathways and tiers",
      "Every course in the catalog, ready to learn",
      "Advisor access while subscribed",
      "Cancel anytime — access to period end",
    ],
    actionLabel: "Start All Access",
    isAvailable: true,
    isFeatured: false,
  },
];

export function planPrice(plan, interval) {
  if (!plan?.monthlyPrice) return null;
  return interval === BILLING_INTERVALS.YEARLY ? plan.yearlyPrice : plan.monthlyPrice;
}

export function planPriceSuffix(interval) {
  return interval === BILLING_INTERVALS.YEARLY ? "/ year" : "/ month";
}

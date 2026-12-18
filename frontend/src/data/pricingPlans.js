// The three ways to pay, in one place, for the pricing page to render.
//
// This is marketing copy rather than anything the backend knows about — the
// same rule `schoolLicensing.js` follows, and for the same reason: there is no
// plan model server-side, so editing this file is how the offer changes.
//
// **Only the one-time plan is live.** A pathway (and a single course) is a
// one-time purchase that enrolls the buyer for good — `pathways.checkout_pathways`
// and `enrollments.purchase_courses` are the whole of what this product sells
// today. The two memberships below are the published plan and have no
// subscription model, no recurring billing and nothing gating a course behind
// them, so they carry `isAvailable: false` and the page renders their action
// as a disabled "Coming soon" rather than a button that takes a payment it
// cannot honour. When subscriptions are built, flip the flag and give the plan
// an `href`; nothing else on the page has to change.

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

export const PRICING_PLANS = [
  {
    id: "one-time",
    kind: "One-time",
    name: "Buy a pathway",
    summary: "Own the courses in that pathway forever.",
    price: PATHWAY_PRICE_RANGE,
    priceSuffix: "once",
    priceNote: `Single courses from ${SINGLE_COURSE_FROM}`,
    features: [
      "Lifetime access to what you buy",
      "Lessons and assignments anytime",
      "Cart discount when you buy 2–5 pathways",
    ],
    actionLabel: "Browse pathways",
    href: ROUTES.PATHWAYS,
    isAvailable: true,
    isFeatured: false,
  },
  {
    id: "personal",
    kind: "Membership",
    name: "Personal Plan",
    summary: "Included pathways while you stay subscribed.",
    price: "$59",
    priceSuffix: "/ month",
    priceNote: "Annual option available",
    features: [
      "Pathways in Tiers 1–4",
      "Live classes for enrolled courses",
      "Cancel anytime — access to period end",
    ],
    actionLabel: "Start Personal",
    href: null,
    isAvailable: false,
    isFeatured: true,
  },
  {
    id: "all-access",
    kind: "Membership",
    name: "All Access",
    summary: "The full Cool Nerdz pathway catalog.",
    price: "$119",
    priceSuffix: "/ month",
    priceNote: "Annual option available",
    features: [
      "All published pathways and tiers",
      "Advisor access while subscribed",
      "Cancel anytime — access to period end",
    ],
    actionLabel: "Start All Access",
    href: null,
    isAvailable: false,
    isFeatured: false,
  },
];

/** What a card says in place of its action while a plan is not yet sellable. */
export const UNAVAILABLE_LABEL = "Coming soon";
export const UNAVAILABLE_NOTE =
  "Memberships aren't live yet. Buy a pathway outright and keep it for life.";

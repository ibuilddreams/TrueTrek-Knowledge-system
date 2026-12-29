// Pathway bundles the client added under the three current plans.
//
// Core $199, Pro $349, Flagship $549. Pro includes every Core pathway, and
// Flagship includes every published pathway. Individual pathway prices stay
// as they are in the catalog.
//
// Only the pathways named in the pricing meeting are filed here. A pathway
// Oumar did not place stays on the full price list until that list is
// confirmed, so a bundle never claims a pathway nobody assigned to it.
//
// Each bundle also carries the chip at the top of its card — its `tag` and
// the `tier` that colours it, resolved through `lib/planTiers.js`, the same
// table the membership cards above them read. The three bundles are the top
// three rungs of that one ladder (silver, gold, platinum), which is why the
// colours are not chosen here: a bundle named for a metal and painted in
// another would be two sources for one fact.

import { PLAN_TIERS } from "@/lib/planTiers";

export const PATHWAY_BUNDLES = [
  {
    id: "core",
    name: "Core",
    tag: "Silver pathway membership",
    tier: PLAN_TIERS.SILVER,
    price: 199,
    summary: "Foundation pathways to start with.",
    // Not "the foundation pathways named for Core" — a bundle page printing
    // its own name back as the explanation of itself tells a reader nothing.
    // Deliberately says nothing about *which* pathways, so it cannot go stale
    // when the list below is confirmed.
    includes: "The foundation pathways, and where most people start.",
  },
  {
    id: "pro",
    name: "Pro",
    tag: "Gold pathway membership",
    tier: PLAN_TIERS.GOLD,
    price: 349,
    summary: "Core, plus the specialty pathways.",
    includes: "Everything in Core, plus athletic recruiting, AI fluency, financial literacy and mental toughness.",
  },
  {
    id: "flagship",
    name: "Flagship",
    tag: "Platinum pathway membership",
    tier: PLAN_TIERS.PLATINUM,
    price: 549,
    summary: "Every published pathway.",
    includes: "Access to all new and old pathways.",
    // Flagship is the catch-all: `pathwaysInBundle` gives it every published
    // pathway and `pathwaysAddedByBundle` every one nobody filed under Core
    // or Pro — twenty-seven today, and a number that grows with the catalog
    // rather than with a decision anybody made. So its card *states* what it
    // opens instead of listing it, which is what `opensEverything` switches
    // on. Nothing about the purchase changes: `included` is still the full
    // set, and that is what is bought and what the checkout itemises.
    opensEverything: true,
    // What the card prints in place of the list. The first line is the one
    // the client asked for; the two under it are what a reader loses by not
    // seeing names — how far the bundle reaches, and on what terms. Written
    // here beside the bundle rather than in the card, so the one place a
    // bundle is described stays the one place to edit.
    //
    // Nothing here promises a pathway published *after* the purchase: a
    // bundle buys the pathways that exist when it is bought, which is what
    // `pathwaysInBundle` hands the checkout, so "new and old" is the whole
    // catalog as it stands rather than a subscription to the next one.
    opensEverythingPoints: [
      "Access to all new and old pathways",
      "Every course inside every pathway",
      "One payment, no subscription — yours for life",
    ],
  },
];

const CORE_SLUGS = new Set([
  "the-coaching-pathway",
  "the-cool-nerds-pathway",
  "the-entrepreneur-pathway",
]);

const PRO_SLUGS = new Set([
  "the-athletic-recruiting-nil-agent-literacy-pathway",
  "the-recruiting-readiness-pathway",
  "the-ai-fluency-future-proof-digital-skills-pathway",
  "the-financial-literacy-taxes-wealth-protection-pathway",
  "the-mental-toughness-pathway",
]);

const FLAGSHIP_SLUGS = new Set([
  "the-post-sport-career-identity-transition-pathway",
]);

export function getPathwayBundle(bundleId) {
  return PATHWAY_BUNDLES.find((bundle) => bundle.id === bundleId) || null;
}

export function bundleIdForPathway(pathway) {
  const slug = pathway?.slug || "";
  if (CORE_SLUGS.has(slug)) return "core";
  if (PRO_SLUGS.has(slug)) return "pro";
  if (FLAGSHIP_SLUGS.has(slug)) return "flagship";
  return null;
}

/** The bundles a bundle already contains: nothing for Core, Core for Pro,
 * Core and Pro for Flagship.
 *
 * Derived from the order of `PATHWAY_BUNDLES` rather than listed on each
 * bundle, because the ladder is cumulative by construction — `pathwaysInBundle`
 * builds Pro out of Core and Flagship out of everything — so a hand-written
 * list here would be a second statement of the same fact, free to disagree
 * with the one the card is actually filled from.
 */
export function bundlesIncludedIn(bundleId) {
  const index = PATHWAY_BUNDLES.findIndex((bundle) => bundle.id === bundleId);
  return index > 0 ? PATHWAY_BUNDLES.slice(0, index) : [];
}

/** "Everything in Core and Pro", or null for the bundle at the bottom.
 *
 * Joined by hand rather than with `Intl.ListFormat`, which reads the
 * browser's locale and would put a German reader's "und" in the middle of an
 * English sentence — the same reason nothing here calls `toLocaleDateString`.
 */
export function includedBundlesLabel(bundleId) {
  const names = bundlesIncludedIn(bundleId).map((bundle) => bundle.name);
  if (names.length === 0) return null;
  const last = names[names.length - 1];
  const rest = names.slice(0, -1);
  return `Everything in ${rest.length ? `${rest.join(", ")} and ${last}` : last}`;
}

/** What this bundle adds that the bundles below it did not already open.
 *
 * The card lists this rather than `pathwaysInBundle`, which is cumulative:
 * Flagship printed all eighteen published pathways while Core printed three,
 * so the three cards were wildly different heights and two thirds of the
 * longest was a repeat of the two beside it. What a reader comparing the
 * ladder wants from a rung is what that rung *adds*; what the bundle opens
 * in full is on its own page. The purchase is still made from the cumulative
 * list — this only decides what is printed.
 *
 * Flagship is "everything not already in Core or Pro" rather than
 * `FLAGSHIP_SLUGS`, because `pathwaysInBundle` puts an unfiled pathway in
 * Flagship: a pathway nobody has placed is still sold by the top bundle, and
 * must therefore be listed by it.
 */
export function pathwaysAddedByBundle(pathways, bundleId) {
  const list = pathways || [];
  if (bundleId === "flagship") {
    return list.filter((pathway) => {
      const id = bundleIdForPathway(pathway);
      return id !== "core" && id !== "pro";
    });
  }
  return list.filter((pathway) => bundleIdForPathway(pathway) === bundleId);
}

export function pathwaysInBundle(pathways, bundleId) {
  const list = pathways || [];
  if (bundleId === "flagship") return list;
  if (bundleId === "pro") {
    return list.filter((pathway) => {
      const id = bundleIdForPathway(pathway);
      return id === "core" || id === "pro";
    });
  }
  return list.filter((pathway) => bundleIdForPathway(pathway) === "core");
}

export function costPerCourse(price, courseCount) {
  const amount = Number(price);
  const count = Number(courseCount);
  if (!Number.isFinite(amount) || !Number.isFinite(count) || count <= 0) return null;
  return Math.round((amount / count) * 100) / 100;
}

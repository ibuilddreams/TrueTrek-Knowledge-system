// Pathway bundles the client added under the three current plans.
//
// Core $199, Pro $349, Flagship $549. Pro includes every Core pathway, and
// Flagship includes every published pathway. Individual pathway prices stay
// as they are in the catalog.
//
// Only the pathways named in the pricing meeting are filed here. A pathway
// Oumar did not place stays on the full price list until that list is
// confirmed, so a bundle never claims a pathway nobody assigned to it.

export const PATHWAY_BUNDLES = [
  {
    id: "core",
    name: "Core",
    price: 199,
    summary: "Foundation pathways to start with.",
    includes: "The foundation pathways named for Core.",
  },
  {
    id: "pro",
    name: "Pro",
    price: 349,
    summary: "Core, plus the specialty pathways.",
    includes: "Everything in Core, plus athletic recruiting, AI fluency, financial literacy and mental toughness.",
  },
  {
    id: "flagship",
    name: "Flagship",
    price: 549,
    summary: "Every published pathway.",
    includes: "Everything in Core and Pro, plus the premium pathways, including post-career planning.",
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

export function bundleIdForPathway(pathway) {
  const slug = pathway?.slug || "";
  if (CORE_SLUGS.has(slug)) return "core";
  if (PRO_SLUGS.has(slug)) return "pro";
  if (FLAGSHIP_SLUGS.has(slug)) return "flagship";
  return null;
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

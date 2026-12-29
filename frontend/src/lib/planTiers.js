// The metal ladder the client names its plans by, in the one place every
// pricing and bundle surface reads it from — the shape
// `lib/courseDeliveryMode.js` set for the course-type chip.
//
// Unlike that chip, these *are* colour-coded, because here the colour is the
// point: bronze, copper, silver, gold and platinum are a ladder a reader is
// meant to rank at a glance, and the one-time plan sits outside it in green
// so "buy one course" never reads as the bottom rung of a membership. It is
// also what ties the three bundle rails on /curriculum, each bundle's own
// page and the three cards on /pricing together: a reader who recognises
// gold on one of them recognises it on the other two.
//
// Every class string below is written out in full rather than composed from
// a token, for two reasons. Tailwind scans source for literal class names, so
// a string built by interpolation would be compiled away; and none of these
// five metals exists in the cobalt palette — a ladder of five is a wider range
// than `--color-cn-*` carries, and inventing five more global tokens for one
// ladder would put the whole product's vocabulary at the service of six chips.
//
// Each tier is two class strings rather than one. `chip` is a tinted
// background, a text colour dark enough to read on it (every pair here clears
// 4.5:1) and a border a shade stronger than the fill. `mark` is the reverse —
// the same dark colour as a fill, with white on it — for the icon disc the
// raised chip carries on a bundle page. They are kept in one table so a tier
// cannot be given the fill of one metal and the disc of another.

export const PLAN_TIERS = {
  ONE_TIME: "ONE_TIME",
  BRONZE: "BRONZE",
  COPPER: "COPPER",
  SILVER: "SILVER",
  GOLD: "GOLD",
  PLATINUM: "PLATINUM",
};

const TIER_CLASSES = {
  // The site's own success green (`--color-cn-ok` / `--color-cn-ok-bg`),
  // spelled out here so the six chips are read from one table.
  [PLAN_TIERS.ONE_TIME]: {
    chip: "border-[#b7e2c7] bg-[#e9f7ef] text-[#15803d]",
    mark: "bg-[#15803d] text-white",
  },
  // Bronze is the browner, more golden of the two warm metals, and copper
  // the redder — they sit next to each other on the page, so they are pulled
  // deliberately apart rather than left as two shades of tan.
  [PLAN_TIERS.BRONZE]: {
    chip: "border-[#ddc49a] bg-[#f3e7d3] text-[#7a5219]",
    mark: "bg-[#7a5219] text-white",
  },
  [PLAN_TIERS.COPPER]: {
    chip: "border-[#eeb595] bg-[#fbe4d8] text-[#9c4a21]",
    mark: "bg-[#9c4a21] text-white",
  },
  // Silver is kept neutral-grey and platinum cooler and deeper, for the same
  // reason: two near-white metals one above the other would read as one.
  [PLAN_TIERS.SILVER]: {
    chip: "border-[#d3d9e2] bg-[#f0f2f5] text-[#525c6b]",
    mark: "bg-[#525c6b] text-white",
  },
  [PLAN_TIERS.GOLD]: {
    chip: "border-[#ecd48a] bg-[#fdf2cf] text-[#8a6508]",
    mark: "bg-[#8a6508] text-white",
  },
  [PLAN_TIERS.PLATINUM]: {
    chip: "border-[#bcd0d8] bg-[#e6edf0] text-[#2f4a55]",
    mark: "bg-[#2f4a55] text-white",
  },
};

// The page's neutral chip and the site's own accent disc. A plan or bundle
// added without a tier renders in these rather than disappearing.
const FALLBACK = {
  chip: "border-cn-rule bg-cn-paper-2 text-cn-ink-2",
  mark: "bg-cn-accent text-white",
};

/** The chip's fill, text and border for a tier. */
export function planTierClass(tier) {
  return (TIER_CLASSES[tier] || FALLBACK).chip;
}

/** The icon disc inside a raised chip: the tier's own colour, reversed. */
export function planTierMarkClass(tier) {
  return (TIER_CLASSES[tier] || FALLBACK).mark;
}

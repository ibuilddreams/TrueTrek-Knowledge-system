// Photographs for the seeded pathways, extracted from the design file
// into `public/images/design/`. Keyed by the pathway's slug, which is stable
// (`seeddata` upserts these in place and keeps their primary keys) and is
// what the API already sends, so nothing has to match on a display name.
//
// A slug with no entry here simply renders the card's gradient placeholder
// rather than a broken image — a pathway an admin adds by hand has no
// photograph of ours, and that is the correct outcome, not a bug.
//
// Every seeded pathway now has one. Those that did not come out of the design
// file were added after it was cut, and are smaller than their neighbours —
// which costs nothing, because the cards crop to 4:3 with `object-cover` and
// they are the 3:2 the rest of the set is. Emotional Intelligence is the
// client's own supplied image; the later fifty-course pathways are each the
// CC0 photograph that pathway's courses are also carded with, cropped to 3:2
// and converted to WebP. Provenance is in
// `backend/pathways/management/commands/_pathway_seeds/_assets/course_images/CREDITS.md`,
// which names the card each one becomes.
const PATHWAY_IMAGES = {
  "the-coaching-pathway": "/images/design/path-coaching.webp",
  "the-entrepreneur-pathway": "/images/design/path-entrepreneur.webp",
  "the-cool-nerds-pathway": "/images/design/path-coolnerds.webp",
  "the-parent-pathway": "/images/design/path-parent.webp",
  "the-athlete-life-skills-transition-pathway":
    "/images/design/path-lifeskills.webp",
  "the-branding-marketing-pathway": "/images/design/path-branding.webp",
  "the-mental-toughness-pathway": "/images/design/path-mental.webp",
  "the-recruiting-readiness-pathway": "/images/design/path-recruiting.webp",
  "the-athlete-ceo-pathway": "/images/design/path-ceo.webp",
  "the-emotional-intelligence-pathway":
    "/images/design/path-emotional-intelligence.webp",
  "the-financial-literacy-taxes-wealth-protection-pathway":
    "/images/design/path-financial-literacy.webp",
  "the-post-sport-career-identity-transition-pathway":
    "/images/design/path-post-sport-career.webp",
  "the-ai-fluency-future-proof-digital-skills-pathway":
    "/images/design/path-ai-fluency.webp",
  "the-athletic-recruiting-nil-agent-literacy-pathway":
    "/images/design/path-recruiting-nil.webp",
  "the-gaming-game-design-interactive-media-pathway":
    "/images/design/path-gaming.webp",
  "the-high-school-secondary-school-preparatory-pathway":
    "/images/design/path-high-school-prep.webp",
  "the-college-preparatory-pathway": "/images/design/path-college-prep.webp",
  "the-coaches-talent-development-long-term-athlete-growth-pathway":
    "/images/design/path-developing-talent.webp",
};

export function pathwayImage(slug) {
  return PATHWAY_IMAGES[slug] || null;
}

// "The Coaching Pathway" -> "Coaching". The chips in the marquee are read at a
// glance while they move, so they carry the distinguishing part of the name
// only; the full name is still the link's accessible label.
export function shortPathwayName(name) {
  return String(name || "")
    .replace(/^The\s+/i, "")
    .replace(/\s+Pathway$/i, "")
    .trim();
}

export default PATHWAY_IMAGES;

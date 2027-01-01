import {
  Target,
  GraduationCap,
  HeartHandshake,
  Building2,
  Users,
  BriefcaseBusiness,
  Sparkles,
} from "lucide-react";

// The audience cards shown on the homepage and at /audiences, and the pages
// each one opens (/audiences/<slug>).
//
// `slug` is the contract with the backend: it must match a `pathways.Audience`
// row (seeded in migration 0008) for the page to find any pathways. The rest
// is hand-authored marketing copy and artwork, which is why audiences are not
// creatable through the API — a row with no profile here would have no page.
//
// `code` is the short audience label the 6 Oct review asked for in place of
// generic "Tier 9" style numbering, for pathway categorisation and internal
// tracking. It is only rendered where it stands on its own and so carries
// information the name isn't already giving: the admin Pathways table and the
// "Also for" badges on a pathway card. Both render it as an <abbr> so the full
// name is on hover. Public headings and nav chips use the full name instead.
//
// `featured` entries are the tall bookend columns of the homepage bento grid
// (`col-span-2` / `row-span-2`); the rest fill the middle as one-cell cards.
// Artwork is self-hosted under `public/images/design/`.
export const AUDIENCE_PROFILES = [
  {
    id: "student-athletes",
    slug: "student-athletes",
    code: "ATH",
    featured: true,
    tag: "Recruiting & NIL",
    title: "Student Athletes",
    // How the name reads mid-sentence ("Pathways for student athletes.").
    headingName: "student athletes",
    // The wording on this card's "build your own" CTA. Authored per audience
    // rather than derived from `headingName`, which is plural and reads
    // mid-sentence: "Make your own student athletes pathway" is not English.
    ownPathwayLabel: "Make your own athlete pathway",
    description:
      "Build recruiting readiness, understand brand management and NIL marketing, and develop athlete business skills for opportunities in sport and beyond.",
    chips: ["NIL Education"],
    icon: Target,
    iconClassName: "bg-sky text-pine",
    image: "/images/design/aud-student-athletes.webp",
  },
  {
    id: "scholars-founders",
    slug: "cool-nerds",
    code: "CNS",
    featured: true,
    tag: "Academics & Life Skills",
    title: "Cool Nerdz",
    // How the name reads mid-sentence ("Pathways for Cool Nerdz.").
    headingName: "Cool Nerdz",
    ownPathwayLabel: "Make your own Cool Nerdz pathway",
    description:
      "Combine rigorous academics with critical thinking, financial literacy, decision-making, stress management, and practical life skills.",
    icon: GraduationCap,
    iconClassName: "bg-sage text-pine",
    image: "/images/design/aud-cool-nerdz.webp",
  },
  {
    id: "parents-families",
    slug: "parents",
    code: "PAR",
    tag: "Education & Sports",
    title: "Parents",
    // How the name reads mid-sentence ("Pathways for parents.").
    headingName: "parents",
    ownPathwayLabel: "Make your own parent pathway",
    description:
      "Support your student through education and sports, understand their progress, and help them make informed decisions along the way.",
    icon: HeartHandshake,
    iconClassName: "bg-rose/60 text-clay",
    image: "/images/design/aud-parents.webp",
  },
  {
    id: "institutions-academies",
    slug: "institutions-academies",
    code: "INS",
    tag: "Support Programs",
    title: "Institutions & Academies",
    // How the name reads mid-sentence ("Pathways for institutions and academies.").
    headingName: "institutions and academies",
    ownPathwayLabel: "Make your own academy pathway",
    description:
      "Curriculum for your cohort, with compliance-grade reporting built in.",
    chips: ["Cohort Licensing", "Compliance Reporting"],
    icon: Building2,
    iconClassName: "bg-lavender text-pine",
    image: "/images/design/aud-institutions.webp",
  },
  {
    id: "coaches-mentors",
    slug: "coaches",
    code: "CCH",
    tag: "Talent Management",
    title: "Coaches",
    // How the name reads mid-sentence ("Pathways for coaches.").
    headingName: "coaches",
    ownPathwayLabel: "Make your own coaching pathway",
    description:
      "Manage talent and high-profile players, understand NIL, and support athletes through recruiting and brand opportunities.",
    icon: Users,
    iconClassName: "bg-mint text-pine",
    image: "/images/design/aud-coaches.webp",
  },
  {
    id: "entrepreneurs",
    slug: "entrepreneurs",
    code: "ENT",
    tag: "Entrepreneurship",
    title: "Entrepreneurs",
    // How the name reads mid-sentence ("Pathways for entrepreneurs.").
    headingName: "entrepreneurs",
    ownPathwayLabel: "Make your own entrepreneur pathway",
    description:
      "Build business knowledge, financial literacy, and practical trade and vocational skills for life beyond school and sports.",
    icon: BriefcaseBusiness,
    iconClassName: "bg-gold/15 text-gold",
    // Professional lifestyle scene (desk / sitting), not a headshot — matches
    // the other audience cards while staying suited / business attire.
    image: "/images/design/aud-entrepreneurs.webp",
  },
  {
    id: "everyone",
    slug: "everyone",
    code: "EVR",
    // Same tall bookend treatment as Student Athletes / Institutions so the
    // card sits with the large tiles up top instead of a clipped one-cell
    // tile under Coaches.
    featured: true,
    tag: "Build your own",
    title: "Everyone",
    // How the name reads mid-sentence ("Pathways for everyone.").
    headingName: "everyone",
    ownPathwayLabel: "Make Your Own Pathway",
    description:
      "Customize your own pathway — pick courses from across the catalog and build a bundle that fits what you need.",
    icon: Sparkles,
    iconClassName: "bg-sky/40 text-pine",
    // Grandparent supporting a grandchild at study — signals the catalog is
    // for every generation, not only the athlete / student cards above.
    image: "/images/design/aud-everyone.webp",
  },
];

// The order the chip row on an audience page switches in, which is the
// profiles' own order with Everyone pulled to the front: it is the way in for
// a reader who did not see themselves in any of the named cards, so it is read
// first rather than found at the end of a wrapped row.
//
// Derived rather than retyped, and deliberately separate from
// `AUDIENCE_PROFILES`: that array's order is the homepage bento's (featured
// tiles as the bookends) and its first entry is `PRIMARY_AUDIENCE_SLUG`, the
// page the "Who it's for" nav opens — neither of which should move because the
// switcher does.
export const AUDIENCE_SWITCHER_PROFILES = [
  ...AUDIENCE_PROFILES.filter((profile) => profile.slug === "everyone"),
  ...AUDIENCE_PROFILES.filter((profile) => profile.slug !== "everyone"),
];

export function getAudienceProfile(slug) {
  return AUDIENCE_PROFILES.find((profile) => profile.slug === slug);
}

/**
 * Short code + full name for one of the audiences the API returns on a
 * pathway. Falls back to the API's own name for an audience that has been
 * seeded in the backend but has no profile here yet.
 */
export function getAudienceLabel(audience) {
  const profile = getAudienceProfile(audience?.slug);
  return {
    code: profile?.code || audience?.name || "",
    name: profile?.title || audience?.name || "",
  };
}

// The audience the "Who it's for" nav item opens on. The design has no
// audiences index — its nav goes straight to the first profile and the chip
// row on the page moves between them — so this is the first card rather than
// a separate landing page.
export const PRIMARY_AUDIENCE_SLUG = AUDIENCE_PROFILES[0].slug;

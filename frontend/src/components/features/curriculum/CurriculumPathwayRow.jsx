"use client";

import Link from "next/link";
import { ArrowRight } from "lucide-react";
import { ROUTES } from "@/constants/routes";
import CourseSuggestionCarousel from "@/components/ui/CourseSuggestionCarousel";
import PlanTagBadge from "@/components/ui/PlanTagBadge";
import CobaltPathwayCard from "@/components/features/pathways/CobaltPathwayCard";

// One pricing bundle's pathways as a rail: a heading, then three or four
// cards with an arrow to the next set.
//
// The curriculum page used to deal every pathway into one grid that ran
// straight down the page. There are thirty-odd of them, so the section was a
// wall with no shape in it and nothing saying which bundle any card belonged
// to — the question the pricing page answers. One rail per bundle gives the
// section the same three divisions the pricing page sells, and the rail keeps
// each one to a glance rather than a scroll.
//
// `ui/CourseSuggestionCarousel` is the rail, reused rather than rebuilt: it
// already owns this app's scroll-snap track, its hidden scrollbar and the
// arrow buttons, which it renders **only when the track actually overflows**,
// so a bundle whose pathways all fit shows no arrow to press rather than a
// dead one. `tone="cobalt"` is the public site's skin.
//
// The cards are sized here because the carousel sizes nothing itself: one
// card on a phone with the next peeking, two from `sm` and **three from `lg`
// and up**, never four. Three is the row the catalog is read in everywhere
// else — the audience pages' grid and the bundle pages this rail links to —
// and a fourth column only squeezes the "N courses · N tiers" line against
// the price beside it.
//
// **No bundle price is printed, and the heading link is not a price link.**
// What Core, Pro and Flagship cost is the pricing page's to state, and this
// section already sits above `PricingEntryBanner`. What a reader of a rail
// actually wants is the rest of the rail, so the link opens that bundle's own
// page — every pathway in it, in a grid, with nothing to scroll past.
export default function CurriculumPathwayRow({
  bundle,
  pathways = [],
  revealDelay = 0,
}) {
  if (pathways.length === 0) return null;

  const headingId = `curriculum-bundle-${bundle.id}-heading`;

  // Two sizing details here are load-bearing rather than tidying, and both
  // showed up as the whole phone page scrolling sideways. `min-w-0` because
  // the rail is a grid item of the section above, and a grid item's automatic
  // minimum size is its content's min-content width — measured through a track
  // of `shrink-0` cards, that is a card, not the column. And the rail lays its
  // own two children out as **blocks** (`space-y-6`) rather than as grid or
  // flex items, which would pick up that same automatic minimum and overflow
  // the rail even once the rail itself was capped. A block fills its parent
  // and stops there.
  return (
    <section
      data-cn-reveal
      style={{ "--cn-d": revealDelay }}
      className="cn-reveal min-w-0 space-y-6"
      aria-labelledby={headingId}
    >
      <div className="flex flex-wrap items-end justify-between gap-x-8 gap-y-3 border-t border-cn-rule pt-6">
        <div className="min-w-0">
          <h3
            id={headingId}
            className="flex flex-wrap items-center gap-3 text-cn-xl font-bold tracking-[-0.02em] text-cn-ink"
          >
            {bundle.name}
            {/* The bundle's rung of the metal ladder, ahead of the count:
                the same chip, in the same colour, that this bundle carries
                on /pricing and on its own page, so the three rails are told
                apart by colour before they are read. */}
            <PlanTagBadge label={bundle.tag} tier={bundle.tier} />
            {/* Bordered to match the tag beside it: two pills of the same
                size, one outlined and one not, reads as an inconsistency
                rather than as the distinction between a tag and a count. */}
            <span className="inline-flex items-center rounded-full border border-cn-rule bg-cn-paper-2 px-3 py-1 text-cn-xs font-semibold tracking-[0.08em] text-cn-ink-2 uppercase tabular-nums">
              {pathways.length} pathway{pathways.length === 1 ? "" : "s"}
            </span>
          </h3>
          <p className="mt-1.5 max-w-[52ch] text-cn-sm text-cn-ink-2">
            {bundle.summary}
          </p>
        </div>

        <Link
          href={`${ROUTES.CURRICULUM_BUNDLES}/${bundle.id}`}
          className="inline-flex items-center gap-1.5 text-cn-sm font-semibold text-cn-accent no-underline transition-transform duration-150 ease-cn-out hover:-translate-y-px"
        >
          See all {pathways.length} {bundle.name} pathways
          <ArrowRight aria-hidden="true" className="h-4 w-4" />
        </Link>
      </div>

      <CourseSuggestionCarousel
        ariaLabel={`${bundle.name} pathways`}
        itemNoun="pathways"
        tone="cobalt"
      >
        {pathways.map((pathway) => (
          // `grid` rather than `flex` on the item: a single grid child
          // stretches on both axes, so every card fills its slot and the rail
          // steps evenly however long a summary runs.
          <li
            key={pathway.id}
            className="grid min-w-0 shrink-0 basis-[86%] snap-start sm:basis-[calc(50%-10px)] lg:basis-[calc(33.333%-13.34px)]"
          >
            <CobaltPathwayCard pathway={pathway} reveal={false} />
          </li>
        ))}
      </CourseSuggestionCarousel>
    </section>
  );
}

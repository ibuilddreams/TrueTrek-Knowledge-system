"use client";

import Link from "next/link";
import { ArrowRight, BookOpen, Layers, Lock } from "lucide-react";
import { ROUTES } from "@/constants/routes";
import { formatCoursePrice } from "@/lib/store";
import { pathwayImage } from "@/data/pathwayImages";
import { usePathwayPricing } from "@/hooks/usePathwayPricing";
import {
  MembershipOfferNote,
  PathwayListPrice,
} from "./PathwayMembershipOffer";

// One pathway as the design draws it: photograph, who it was written for, the
// name, what it bundles, then what is inside it against the bundle price and a
// way into its courses. Shared by the curriculum page's bundle rails and the
// audience pages, so a pathway reads identically wherever it is shown.
//
// Four things about the layout are deliberate, because this card is dealt in
// rows of three and a row only reads as a row if the cards line up.
//
// **The name and the summary are clamped** (two lines and three). Catalog
// copy runs from "The Cool Nerds Pathway" to "The Coaches' Talent Development
// & Long-Term Athlete Growth Pathway", and summaries from one line to five, so
// unclamped text left every card in a row a different shape and pushed the
// price and the button to a different height on each. The whole summary is on
// the pathway's own page, one click away.
//
// **The footer is pinned to the bottom** (`mt-auto`) above a hairline rule, so
// the three figures a reader compares across a row — courses, tiers, price —
// sit on one line across the whole row however long the copy above them runs.
//
// **The meta row keeps its height whether or not there is a price in it**,
// because `usePathwayPricing` has three answers and two of them are shorter
// than the third.
//
// **The button carries a stretched link** (`after:absolute after:inset-0`), so
// the whole card is the target rather than a 50px strip at the bottom of it —
// the photograph and the name are what a reader aims at. The guest's price
// chip is lifted above that overlay with `relative z-[1]`, since it goes
// somewhere else.
//
// The price is **not** unconditional. Bundle pricing is shown to signed-in
// accounts only — `usePathwayPricing` is the single rule every pathway
// surface follows, and it has three states, all of which matter: the price,
// a locked chip for a guest, and a neutral gap while the session is still
// being restored (otherwise a signed-in visitor watches the locked chip flash
// before their price arrives).
//
// The guest's chip is a **link to the pricing page**, not a sign-in prompt:
// /pricing publishes every bundle's figure to everybody (see
// `PricingPathwayCard`), so sending a visitor there answers the question they
// asked instead of asking them for an account first.
//
// `reveal={false}` turns off the card's own scroll-reveal, and is what the
// curriculum page's bundle rails pass. Inside a horizontal scroller a card
// parked off to the right never intersects the viewport, so it would sit at
// `opacity: 0` until the reader happened to scroll it in; the rail reveals as
// one block instead and every card in it is painted from the start.
export default function CobaltPathwayCard({
  pathway,
  revealDelay = 0,
  reveal = true,
}) {
  const { canSeePrice, isResolved } = usePathwayPricing();
  const image = pathwayImage(pathway.slug);
  const courseCount = pathway.course_count ?? 0;
  // `pathway_tiers` is the bundle's own bands (Pathway > Tier > Course), not
  // the `tiers` ladder it hangs from, which is the other key on this same
  // payload. A pathway with no bands simply shows no band count.
  const tierCount = pathway.pathway_tiers?.length ?? 0;
  // `primary_audience` is the card a bundle was *written for* and is null when
  // it was written for several at once; the first of its audiences is then the
  // nearest true answer, and nothing at all is better than a guess.
  const audience = pathway.primary_audience?.name || pathway.audiences?.[0]?.name;

  return (
    <article
      {...(reveal ? { "data-cn-reveal": true, style: { "--cn-d": revealDelay } } : {})}
      className={`${
        reveal ? "cn-reveal " : ""
      }group relative flex h-full flex-col overflow-hidden rounded-cn-lg border border-cn-rule bg-white shadow-cn-1 transition-[transform,border-color,box-shadow] duration-200 ease-cn-out focus-within:border-cn-accent hover:-translate-y-1 hover:border-cn-rule-strong hover:shadow-cn-3`}
    >
      <figure className="relative m-0 aspect-16/10 overflow-hidden bg-linear-135 from-cn-paper-3 via-cn-paper-4 to-cn-accent-soft">
        {image && (
          <img
            src={image}
            alt=""
            loading="lazy"
            className="h-full w-full object-cover transition-transform duration-[900ms] ease-cn-out group-hover:scale-[1.05]"
          />
        )}
        {audience && (
          <figcaption className="absolute top-3 left-3 max-w-[calc(100%-1.5rem)] truncate rounded-full bg-white/92 px-2.5 py-1 text-[11px] font-semibold tracking-[0.1em] text-cn-ink uppercase shadow-cn-1 backdrop-blur-sm">
            {audience}
          </figcaption>
        )}
      </figure>

      <div className="flex flex-1 flex-col gap-2.5 p-5 sm:p-6">
        <h3 className="line-clamp-2 text-cn-lg leading-[1.25] font-bold tracking-[-0.015em] text-cn-ink">
          {pathway.name}
        </h3>
        {pathway.summary && (
          <p className="line-clamp-3 text-cn-sm leading-[1.5] text-cn-ink-2">
            {pathway.summary}
          </p>
        )}

        <div className="mt-auto grid gap-3 pt-4">
          <div className="flex min-h-[38px] items-center justify-between gap-3 border-t border-cn-rule pt-3">
            <span className="flex min-w-0 flex-wrap items-center gap-x-3 gap-y-1 text-cn-xs font-medium text-cn-muted">
              <span className="inline-flex items-center gap-1.5 whitespace-nowrap tabular-nums">
                <BookOpen aria-hidden="true" className="h-3.5 w-3.5 shrink-0" />
                {courseCount} course{courseCount === 1 ? "" : "s"}
              </span>
              {tierCount > 0 && (
                <span className="inline-flex items-center gap-1.5 whitespace-nowrap tabular-nums">
                  <Layers aria-hidden="true" className="h-3.5 w-3.5 shrink-0" />
                  {tierCount} tier{tierCount === 1 ? "" : "s"}
                </span>
              )}
            </span>

            {!isResolved ? (
              <span aria-hidden="true" />
            ) : canSeePrice ? (
              <span className="shrink-0 text-right">
                <PathwayListPrice
                  pathway={pathway}
                  size="sm"
                  className="block"
                />
                <span className="block text-cn-xl leading-[1.15] font-extrabold tracking-[-0.02em] text-cn-ink tabular-nums">
                  {formatCoursePrice(pathway.base_price)}
                </span>
                <span className="block text-[11px] font-medium text-cn-muted">
                  one payment
                </span>
              </span>
            ) : (
              <Link
                href={ROUTES.PRICING}
                className="relative z-[1] inline-flex shrink-0 items-center gap-1.5 rounded-full border border-cn-rule bg-cn-paper-2 px-3 py-1.5 text-cn-xs font-semibold text-cn-ink-2 no-underline transition-colors duration-150 hover:border-cn-ink hover:text-cn-ink"
              >
                <Lock aria-hidden="true" className="h-3.5 w-3.5" />
                See price
              </Link>
            )}
          </div>

          {/* Its own line rather than a fourth item in the meta row above:
              that row is three figures a reader compares across a row of
              cards, and a sentence in it would push the price out of line on
              whichever card carried the longest one. It is a link to
              /pricing, so it lifts itself above the button's stretched
              overlay — see `MembershipOfferNote`. */}
          {canSeePrice && <MembershipOfferNote compact className="-mt-1" />}

          <Link
            href={`${ROUTES.PATHWAYS}/${pathway.slug}`}
            className="inline-flex h-[50px] w-full items-center justify-center gap-2 rounded-cn-sm border border-cn-rule-strong bg-white px-5 text-cn-base font-semibold text-cn-ink no-underline shadow-cn-1 transition-[border-color,background-color] duration-150 ease-cn-out after:absolute after:inset-0 after:content-[''] group-hover:border-cn-ink group-hover:bg-cn-paper-2 focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-cn-accent"
          >
            Browse its courses
            <ArrowRight
              aria-hidden="true"
              className="h-4 w-4 transition-transform duration-150 ease-cn-out group-hover:translate-x-0.5"
            />
          </Link>
        </div>
      </div>
    </article>
  );
}

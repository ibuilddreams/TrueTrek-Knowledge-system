"use client";

import Link from "next/link";
import { ArrowUpRight, Layers } from "lucide-react";
import { ROUTES } from "@/constants/routes";
import { pathwayImage, shortPathwayName } from "@/data/pathwayImages";
import { formatCoursePrice } from "@/lib/store";
import {
  MembershipOfferNote,
  PathwayListPrice,
} from "@/components/features/pathways/PathwayMembershipOffer";

// One pathway in the home carousel: its card photograph, the audience it was
// written for, its short name, what is inside it and what it costs.
//
// It renders an `<li>` because the marquee around it (`PathwayCarousel`)
// renders a `<ul>` and sizes nothing itself.
//
// **A landscape card, deliberately not the tall one.** The same pathways are
// dealt again further down this page as `#learning-pathways-grid`'s portrait
// cards, so a portrait card here would read as the same section twice, and a
// photograph-led tile tall enough to carry one would push the audience map
// below the fold on a laptop. This strip sits directly under the hero and
// answers "how much is there, and is any of it for me" -- which wants a row
// you can take in at a glance, with a face on each card and the price it
// actually sells at.
//
// **The width is fixed rather than natural.** Chips sized by their own text
// put a 540px "Coaches' Talent Development & Long-Term Athlete Growth" beside
// a 210px "Athlete CEO", so the strip arrived in lurches and the longest names
// were cut to a single truncated line. One width makes it travel evenly and
// gives every name its full three lines; `max-w-[86vw]` keeps the card inside
// a 390px viewport. The cap is a `max-width` rather than a second width, so
// both copies of the marquee's list are always the same size as each other —
// which is what the seamless loop is built on.
//
// Everything on it is real catalog data and nothing is invented: a pathway
// with no lead audience simply shows no eyebrow, and one with no bands shows
// no band count, rather than either being filled with a plausible-looking
// default. That matters for The Emotional Intelligence Pathway, which is
// published ahead of its curriculum and honestly reads "0 courses".
// `decorative` is the marquee's second copy of the list: the loop needs the
// cards rendered twice to be seamless, but nine identical bundles must not be
// announced twice or collect nine extra tab stops, so that copy is hidden
// from the accessibility tree, made `inert`, and rendered as a plain span
// rather than a link.
export default function PathwayCarouselCard({ pathway, decorative = false }) {
  const name = shortPathwayName(pathway.name);
  const image = pathwayImage(pathway.slug);
  const courseCount = pathway.course_count ?? 0;
  const bandCount = pathway.pathway_tiers?.length ?? 0;
  // `primary_audience` is the card a bundle was *written for* and is null when
  // it was written for several at once; the first of its audiences is then the
  // nearest true answer, and nothing at all is better than a guess.
  const audience = pathway.primary_audience?.name || pathway.audiences?.[0]?.name;

  const body = (
    <>
      <span className="relative h-[76px] w-[76px] flex-none overflow-hidden rounded-cn-sm bg-linear-135 from-cn-paper-3 via-cn-paper-4 to-cn-accent-soft">
        {image && (
          <img
            src={image}
            alt=""
            width={152}
            height={152}
            loading="lazy"
            className="h-full w-full object-cover transition-transform duration-500 ease-cn-out group-hover:scale-[1.06]"
          />
        )}
      </span>

      <span className="flex min-w-0 flex-1 flex-col self-stretch">
        {audience && (
          <span className="truncate pr-6 text-[10px] font-semibold uppercase tracking-[0.14em] text-cn-accent">
            {audience}
          </span>
        )}

        {/* Three lines, not two: at this width two clipped the catalog's
            longest name ("Coaches' Talent Development & Long-Term Athlete
            Growth") to an ellipsis, and a bundle whose name is cut off on the
            card selling it is the one thing this strip must not do. Every
            card is the same height regardless, because the meta row below is
            pushed down by `mt-auto` and the rail stretches them to match. */}
        <b className="mt-0.5 line-clamp-3 text-cn-base font-semibold leading-[1.25] tracking-[-0.01em] text-cn-ink">
          {name}
        </b>

        {/* Wraps. The row carries four things now — courses, tiers, the
            quoted figure and the price — and this card is a fixed 304px on a
            phone, where they do not fit on one line: unwrapped, the flex
            items simply overflowed and the **price itself** was clipped at
            the card's edge, which is the one thing a card selling a bundle
            must not do. Wrapped, the price group drops to a line of its own
            and stays right-aligned (`ml-auto`). Measured at 390px and
            1440px. */}
        <span className="mt-auto flex flex-wrap items-baseline gap-x-2 gap-y-1 pt-2 text-cn-xs text-cn-muted">
          <span className="inline-flex items-center gap-1.5 whitespace-nowrap tabular-nums">
            <Layers aria-hidden="true" className="h-3.5 w-3.5 shrink-0" />
            {courseCount} course{courseCount === 1 ? "" : "s"}
          </span>
          {bandCount > 0 && (
            <>
              <span aria-hidden="true">·</span>
              <span className="whitespace-nowrap tabular-nums">
                {bandCount} tier{bandCount === 1 ? "" : "s"}
              </span>
            </>
          )}
          <span className="ml-auto flex shrink-0 items-baseline gap-1.5 whitespace-nowrap">
            <PathwayListPrice pathway={pathway} size="sm" />
            <span className="text-cn-sm font-semibold text-cn-ink">
              {formatCoursePrice(pathway.base_price)}
            </span>
          </span>
        </span>

        {/* `as="text"`, never the linked version every other surface uses:
            the whole card is already a link, and an anchor inside an anchor
            is invalid markup that React refuses to hydrate. A reader who
            wants the membership gets there through the card. */}
        <MembershipOfferNote as="text" compact className="mt-1" />
      </span>
    </>
  );

  // The lift is written as `transform`, not as Tailwind's `-translate-y-*`,
  // and the card carries no `transition-*` of its own. `Home.module.css`'s
  // `.home :is(button, a)` gives every link on this page one shared curve so
  // the page feels like a single surface, and a CSS-module class outranks a
  // utility — so a `transition-[...]` here is simply dead code. That shared
  // list animates `transform`, while Tailwind v4 compiles `-translate-y-*`
  // to the separate `translate` property, which the list does not name: the
  // utility version therefore jumps rather than eases. Verified in a browser,
  // both ways round.
  const className =
    "group relative flex h-full items-start gap-3.5 overflow-hidden rounded-cn-lg border border-cn-rule bg-white p-3.5 no-underline shadow-cn-1 hover:[transform:translateY(-2px)] hover:border-cn-rule-strong hover:shadow-cn-3 focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-cn-accent";

  // The right margin rides on the card rather than on the track as a flex
  // `gap`, because the marquee's seam depends on the track being exactly twice
  // one copy wide — see `.cn-marquee-track` in `globals.css`.
  return (
    <li
      className="mr-5 w-[304px] max-w-[86vw] shrink-0 sm:w-[348px]"
      aria-hidden={decorative || undefined}
      inert={decorative || undefined}
    >
      {pathway.slug && !decorative ? (
        <Link
          href={`${ROUTES.PATHWAYS}/${pathway.slug}`}
          className={className}
          title={`Open ${name} pathway`}
        >
          {body}
          <ArrowUpRight
            aria-hidden="true"
            className="absolute right-3 top-3 h-4 w-4 text-cn-accent opacity-0 transition-opacity duration-200 ease-cn-out group-hover:opacity-100"
          />
        </Link>
      ) : (
        <span className={className} title={name}>
          {body}
        </span>
      )}
    </li>
  );
}

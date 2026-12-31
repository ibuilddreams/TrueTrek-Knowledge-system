"use client";

import Link from "next/link";
import { BookOpen } from "lucide-react";
import { ROUTES } from "@/constants/routes";
import { formatCoursePrice } from "@/lib/store";
import { costPerCourse } from "@/data/pathwayBundles";
import { pathwayImage } from "@/data/pathwayImages";
import { CN_BTN_PRIMARY, CN_BTN_SECONDARY } from "@/components/ui/cobaltStyles";
import { usePathwayPurchaseCopy } from "@/components/features/pathways/detail/usePathwayPurchase";
import {
  MembershipOfferNote,
  PathwayListPrice,
} from "@/components/features/pathways/PathwayMembershipOffer";

// One pathway in the pricing page's strip: what it costs and the one action
// that buys it.
//
// **It owns no dialogs and no checkout.** The strip it sits in is a marquee
// whose track is `transform`-animated, and a transform makes its element the
// containing block for every `position: fixed` descendant — a checkout dialog
// rendered in here would be positioned against a moving track rather than the
// window, which is to say somewhere off screen and sliding. So the card asks
// `PricingPathwayRail` to open the dialog and the rail holds it outside the
// strip. `usePathwayPurchaseCopy` is `usePathwayPurchase` without that half:
// the label, the mode and the price rule, costing no mutation, which matters
// because the loop renders this card twice per pathway.
//
// The purchase is still not a second checkout — the rail drives the same
// `usePathwayPurchase` the pathway's own page uses, so a student who buys
// from this card is enrolled in every published course of the bundle exactly
// as if they had bought it from /pathways/<slug>.
//
// **A card, not a row.** It was a full-width row while the section listed
// every pathway down the page. The blocks are in the order the reader asks
// for them — which bundle, how much is in it, what it costs, what a member
// pays, and then the way to buy it.
//
// The price is **shown to everybody**, and this is the one pathway surface
// where that is true — every other one withholds it from guests behind
// `usePathwayPricing`. The exception is the page itself: a pricing page whose
// prices need an account is not a pricing page, and somebody deciding whether
// to apply at all is exactly the reader these figures are for. Nothing is
// disclosed by it that the catalog did not already publish — `base_price` has
// always travelled in the public `/pathways/public/` payload.
//
// The membership note is the one place in the app that prints `as="text"`:
// every other surface links it to /pricing, and this *is* /pricing.
//
// **`decorative` is the loop's second copy of the list, and it is not inert.**
// A seamless marquee has to hold the list twice, and on the homepage the
// duplicate is hidden from the accessibility tree *and* made `inert` — which
// is right for a card that is only a link. Here it would mean a reader who
// stopped the strip on a duplicate pressed Enroll and nothing happened at
// all. So the duplicate is hidden from assistive technology and taken out of
// the tab order (`tabIndex={-1}`, which is what makes `aria-hidden` on it
// legitimate rather than a focusable-but-hidden control), while a mouse click
// still buys the pathway.
export default function PricingPathwayCard({
  pathway,
  onAct,
  decorative = false,
}) {
  const purchase = usePathwayPurchaseCopy(pathway);

  const courseCount = pathway.course_count ?? 0;
  const perCourse = costPerCourse(pathway.base_price, courseCount);
  const image = pathwayImage(pathway.slug);
  // Not tabbable in the duplicate copy; see the note above.
  const tabIndex = decorative ? -1 : undefined;

  return (
    // The right margin rides on the card rather than on the track as a flex
    // `gap`, because the marquee's seam depends on the track being exactly
    // twice one copy wide — see `.cn-marquee-track` in `globals.css`.
    // One width for every card, so the strip travels evenly instead of
    // lurching between a short name and the catalog's longest.
    <li
      className="mr-5 flex w-[340px] max-w-[86vw] shrink-0"
      aria-hidden={decorative || undefined}
    >
      <article className="flex w-full flex-col gap-4 rounded-cn-lg border border-cn-rule bg-white p-5 shadow-cn-1 transition-[border-color,box-shadow] duration-200 ease-cn-out hover:border-cn-rule-strong hover:shadow-cn-3">
        <div className="flex items-start gap-3.5">
          <span className="h-14 w-14 flex-none overflow-hidden rounded-cn border border-cn-rule bg-linear-135 from-cn-paper-3 via-cn-paper-4 to-cn-accent-soft">
            {image && (
              <img
                src={image}
                alt=""
                width={112}
                height={112}
                loading="lazy"
                className="h-full w-full object-cover"
              />
            )}
          </span>

          <div className="min-w-0 flex-1">
            {/* Three lines: the catalog's longest name is "The Coaches'
                Talent Development & Long-Term Athlete Growth Pathway", and a
                bundle whose name is cut off on the card selling it is the one
                thing this section must not do. Clamped rather than left to
                run, because every card in the strip is one width and a fourth
                line would step the price out of line along the whole row. */}
            <Link
              href={`${ROUTES.PATHWAYS}/${pathway.slug}`}
              tabIndex={tabIndex}
              className="line-clamp-3 text-cn-base leading-[1.3] font-semibold tracking-[-0.015em] text-cn-ink no-underline transition-colors duration-150 hover:text-cn-accent"
            >
              {pathway.name}
            </Link>
            <p className="mt-1.5 flex items-center gap-1.5 text-cn-xs text-cn-muted tabular-nums">
              <BookOpen aria-hidden="true" className="h-3.5 w-3.5 shrink-0" />
              {courseCount} course{courseCount === 1 ? "" : "s"}
              {perCourse ? ` · about ${formatCoursePrice(perCourse)} a course` : ""}
            </p>
          </div>
        </div>

        {/* `mt-auto` pins the price, the offer and the button to the bottom,
            so those three line up along the strip however long a name runs.
            No session gate and no skeleton on the figure: it is catalog data
            that arrived with the card, so it does not wait on who is
            looking. */}
        <div className="mt-auto grid gap-3 border-t border-cn-rule pt-4">
          <div className="grid gap-0.5">
            <PathwayListPrice pathway={pathway} />
            <p className="flex items-baseline gap-1.5">
              <span className="text-cn-2xl font-extrabold tracking-[-0.03em] text-cn-ink tabular-nums">
                {formatCoursePrice(pathway.base_price)}
              </span>
              <span className="text-cn-sm font-medium text-cn-muted">once</span>
            </p>
            <MembershipOfferNote as="text" className="mt-0.5" />
          </div>

          {purchase.href ? (
            <Link
              href={purchase.href}
              tabIndex={tabIndex}
              className={`${CN_BTN_SECONDARY} w-full no-underline`}
            >
              {purchase.label}
            </Link>
          ) : (
            <button
              type="button"
              onClick={() => onAct(pathway)}
              disabled={purchase.isDisabled}
              tabIndex={tabIndex}
              className={`${CN_BTN_PRIMARY} w-full`}
            >
              {purchase.label}
            </button>
          )}
        </div>
      </article>
    </li>
  );
}

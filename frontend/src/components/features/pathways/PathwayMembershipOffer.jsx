"use client";

import Link from "next/link";
import { Sparkles } from "lucide-react";
import { ROUTES } from "@/constants/routes";
import {
  formatListPrice,
  membershipOfferShortText,
  membershipOfferText,
  pathwayListPrice,
} from "@/data/membershipOffer";

// The two halves of the membership offer that sits beside every pathway
// price: what the pathway is quoted at, struck through, and the line saying
// what a member pays instead.
//
// They are two components rather than one block because the surfaces that
// print them are shaped differently — a pricing row stacks the struck figure
// above the price, a card footer puts it in front, and the sticky buy card
// gives it a line of its own — while *what* they say has to be identical
// everywhere. The wording and the figures both come from
// `data/membershipOffer.js`, so there is one place to change either.
//
// **Neither renders anything it cannot stand behind.** `pathwayListPrice`
// returns null for a custom bundle (priced by adding its own courses up) and
// for any pathway that is not actually cheaper than the anchor, and
// `membershipOfferText` returns null when no plan carries a monthly price —
// in both cases the surface falls back to exactly what it printed before.
// A struck figure that is not above the price beside it is a claim about a
// saving nobody is making.

const STRIKE_SIZES = {
  sm: "text-cn-xs",
  md: "text-cn-sm",
  lg: "text-cn-lg",
};

/** The struck-through list price, or nothing.
 *
 * `<s>` rather than a `line-through` span: the element carries the meaning
 * ("no longer accurate") into the accessibility tree, and the visually hidden
 * words in front of it stop "$2,000 $499" being read as one figure. *
 * **The `<s>` is `relative`, and that is load-bearing rather than tidying.**
 * Tailwind's `sr-only` is `position: absolute`, so without a positioned
 * ancestor the hidden label's containing block is the viewport — it is then
 * laid out at its static position *and clipped by nothing*, because an
 * overflow only clips descendants whose containing block is inside it. Inside
 * a horizontal rail that puts a 1px span at x≈14,000, which the document
 * counts in its scroll width: the whole page scrolled sideways across
 * thirty-four pathway cards. Making the `<s>` the containing block puts the
 * label back inside the track that clips it. Measured both ways in a real
 * browser.
 */
export function PathwayListPrice({ pathway, size = "md", className = "" }) {
  const listPrice = pathwayListPrice(pathway);
  if (listPrice === null) return null;

  return (
    <s
      className={`relative font-semibold text-cn-muted tabular-nums decoration-[1.5px] ${
        STRIKE_SIZES[size] || STRIKE_SIZES.md
      } ${className}`}
    >
      <span className="sr-only">Usual price </span>
      {formatListPrice()}
    </s>
  );
}

/** "With membership, from $59 a month." — the line under a pathway's price.
 *
 * It is a link to the pricing page rather than prose, because a reader who
 * has just been told there is a cheaper way to buy this needs somewhere to
 * go and find it. On `/pricing` itself the plans are already on the page, so
 * that surface passes `as="text"` and gets the sentence without the link.
 */
export function MembershipOfferNote({
  compact = false,
  as = "link",
  className = "",
}) {
  const text = compact ? membershipOfferShortText() : membershipOfferText();
  if (!text) return null;

  const body = (
    <>
      <Sparkles aria-hidden="true" className="h-3.5 w-3.5 shrink-0" />
      <span className="min-w-0">{text}</span>
    </>
  );

  const base = `inline-flex items-center gap-1.5 font-semibold text-cn-accent ${
    compact ? "text-[11px]" : "text-cn-xs"
  } ${className}`;

  if (as === "text") {
    return <span className={base}>{body}</span>;
  }

  return (
    // `relative z-[1]` for the cards whose whole surface is a stretched link:
    // this one goes to the pricing page, not to the pathway.
    <Link
      href={ROUTES.PRICING}
      className={`${base} relative z-[1] no-underline hover:underline`}
    >
      {body}
    </Link>
  );
}

"use client";

import Link from "next/link";
import { Check } from "lucide-react";
import { ROUTES } from "@/constants/routes";
import { formatCoursePrice } from "@/lib/store";
import { CN_BTN_PRIMARY } from "@/components/ui/cobaltStyles";
import { includedBundlesLabel } from "@/data/pathwayBundles";
import { usePricingBundlePurchase } from "@/hooks/usePricingBundlePurchase";
import PathwayCheckoutModal from "@/components/features/pathways/PathwayCheckoutModal";
import SignInToSelectModal from "@/components/features/pathways/SignInToSelectModal";
import PlanTagBadge from "@/components/ui/PlanTagBadge";

// One rung of the bundle ladder. All three cards are the same five blocks in
// the same order — chip, name and summary, price, what it opens, buttons —
// so a reader comparing them is reading one shape three times.
//
// **The list is what the bundle *adds*, not what it holds.** The bundles are
// cumulative, so printing `included` gave Core three pathways and Flagship
// all eighteen, two thirds of which were a repeat of the card beside it: the
// cards were wildly different heights, the grid stretched the short ones to
// match the tall one, and Core's card carried several hundred pixels of white
// space. Each card now states its inheritance in one line and then lists only
// the pathways that line does not already cover. The purchase is unchanged —
// `included` is still the full set, which is what is owned and what the
// checkout modal itemises.
//
// `bundle.includes` is deliberately not printed here any more. It is prose
// restating the same inheritance ("Everything in Core, plus athletic
// recruiting, AI fluency…") which the line and the list below it now say
// structurally, and on Core it simply repeated the summary two lines above.
// It is still what the bundle's own page leads with, where there is room for
// a sentence and no list to contradict.
//
// The cap sits one above the largest hand-filed bundle (Pro adds four), so
// Core and Pro are never truncated. Flagship no longer lists at all: it is
// the catch-all that takes every pathway nobody placed, so what it adds
// grows with the catalog rather than with a decision anybody made, and five
// names plus "and twenty-two more" described it less honestly than the one
// sentence it now carries (`bundle.opensEverything`).
const MAX_LISTED_PATHWAYS = 5;

export default function PricingBundleCard({
  bundle,
  included = [],
  added = [],
}) {
  const purchase = usePricingBundlePurchase(bundle, included);
  const inherited = includedBundlesLabel(bundle.id);
  const shown = added.slice(0, MAX_LISTED_PATHWAYS);
  const overflow = added.length - shown.length;

  return (
    <div className="h-full">
      <article
        id={`pricing-bundle-${bundle.id}`}
        className="flex h-full flex-col gap-4 rounded-cn-lg border-2 border-cn-rule bg-white p-8 shadow-cn-1"
      >
        <PlanTagBadge label={bundle.tag} tier={bundle.tier} />
        <div className="grid gap-1.5">
          <h3 className="text-cn-xl font-bold tracking-[-0.02em] text-cn-ink">
            {bundle.name}
          </h3>
          <p className="text-cn-sm text-cn-ink-2">{bundle.summary}</p>
        </div>
        <p className="flex flex-wrap items-baseline gap-2">
          <span className="text-cn-3xl font-extrabold tracking-[-0.03em] text-cn-ink tabular-nums">
            {formatCoursePrice(bundle.price)}
          </span>
          <span className="text-cn-sm font-medium text-cn-muted">once</span>
        </p>

        {/* The inherited rung, as its own band rather than as a first bullet:
            "Everything in Core and Pro" stands for eight pathways, so a
            reader counting the list below must not count it as one of them. */}
        {inherited && (
          <p className="flex items-center gap-2.5 rounded-cn-sm border border-cn-rule bg-cn-paper-2 px-3.5 py-2.5 text-cn-sm font-semibold text-cn-ink">
            <Check
              aria-hidden="true"
              className="h-4 w-4 flex-none text-cn-accent"
            />
            {inherited}
          </p>
        )}

        {/* Flagship states what it opens; the other two list it. A bundle
            that holds the whole catalog has no list worth printing on a
            comparison card, and the names it would print change every time a
            pathway is published.

            It carries the same two blocks as its siblings all the same — a
            counted heading and a list under it — because the three cards sit
            in one grid that stretches them all to the tallest, and a card
            holding a single line next to two holding five left the most
            expensive bundle looking like the emptiest. What fills it is the
            reach the names used to show: how many pathways there are, and
            what the money buys. */}
        {bundle.opensEverything ? (
          <div className="grid gap-4">
            <div className="grid gap-2.5">
              {included.length > 0 && (
                <p className="text-cn-xs font-semibold tracking-[0.1em] text-cn-muted uppercase">
                  All {included.length} pathways
                </p>
              )}
              <ul className="m-0 grid list-none gap-2 p-0 text-cn-sm text-cn-ink-2">
                {bundle.opensEverythingPoints.map((point) => (
                  <li key={point} className="flex items-start gap-3">
                    <span
                      aria-hidden="true"
                      className="mt-[7px] h-1.5 w-1.5 flex-none rounded-full bg-cn-accent"
                    />
                    {point}
                  </li>
                ))}
              </ul>
            </div>
          </div>
        ) : (
          added.length > 0 && (
            <div className="grid gap-2.5">
              <p className="text-cn-xs font-semibold tracking-[0.1em] text-cn-muted uppercase">
                {inherited ? "Plus " : ""}
                {added.length} pathway{added.length === 1 ? "" : "s"}
              </p>
              <ul className="m-0 grid list-none gap-2 p-0 text-cn-sm text-cn-ink-2">
                {shown.map((pathway) => (
                  <li key={pathway.id} className="flex items-start gap-3">
                    <span
                      aria-hidden="true"
                      className="mt-[7px] h-1.5 w-1.5 flex-none rounded-full bg-cn-accent"
                    />
                    {pathway.name}
                  </li>
                ))}
                {overflow > 0 && (
                  // The rest are not hidden, only elsewhere: the bundle's own
                  // page exists to show every pathway it opens at once, so the
                  // overflow is the way there rather than a count that leaves a
                  // reader with nowhere to go.
                  <li className="flex items-start gap-3">
                    <span
                      aria-hidden="true"
                      className="mt-[7px] h-1.5 w-1.5 flex-none rounded-full bg-cn-rule-strong"
                    />
                    <Link
                      href={`${ROUTES.CURRICULUM_BUNDLES}/${bundle.id}`}
                      className="font-semibold text-cn-accent no-underline hover:underline"
                    >
                      and {overflow} more
                    </Link>
                  </li>
                )}
              </ul>
            </div>
          )
        )}

        <div className="mt-auto grid gap-2 pt-2">
          {purchase.href ? (
            <Link
              href={purchase.href}
              className={`${CN_BTN_PRIMARY} w-full no-underline`}
            >
              {purchase.label}
            </Link>
          ) : (
            <button
              type="button"
              onClick={purchase.act}
              disabled={purchase.isDisabled}
              className={`${CN_BTN_PRIMARY} w-full`}
            >
              {purchase.label}
            </button>
          )}
          <a
            href="#pricing-pathway-table"
            className="inline-flex h-11 items-center justify-center rounded-cn-sm border border-cn-rule-strong bg-white px-5 text-cn-sm font-semibold text-cn-ink no-underline"
          >
            See pathway prices
          </a>
        </div>
      </article>

      <SignInToSelectModal
        isOpen={purchase.isSignInOpen}
        onClose={purchase.closeSignIn}
        pathwayName={bundle.name}
        intent={purchase.signInIntent}
        nextPath={ROUTES.PRICING}
      />

      <PathwayCheckoutModal
        tone="cobalt"
        isOpen={purchase.isCheckoutOpen}
        pathways={included}
        total={bundle.price}
        showLinePrices={false}
        isSubmitting={purchase.isSubmitting}
        onClose={purchase.closeCheckout}
        onConfirm={purchase.confirmCheckout}
      />
    </div>
  );
}

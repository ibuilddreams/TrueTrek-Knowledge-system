"use client";

import Loader from "@/components/ui/Loader";
import CobaltSectionHead from "@/components/features/home/CobaltSectionHead";
import PricingPathwayRail from "./PricingPathwayRail";

// Every published pathway and what it costs, with the action that buys it.
//
// The headline card above gives the range; this is where a visitor finds the
// figure for the bundle they actually want, and buys it without a detour
// through its own page. Prices come from the catalog rather than being listed
// here, so the page can never quote a figure the checkout would disagree with.
//
// **A moving strip, not a stack.** There are thirty-odd published pathways, so
// a card each down the page made the pricing page mostly this one section — a
// reader scrolled past everything to reach the bundle they were after, and the
// plans and bundles above it were a long way back up. The strip is the
// homepage's, which is the point: the same band of pathways runs past in the
// same way, and a reader who met it there meets it again here with a price on
// each card. `PricingPathwayRail` owns it, including the reason the dialogs
// cannot live inside it.
//
// The heading is outside the strip and inside `cn-container`, because the
// strip is full-bleed and runs off both edges of the screen.
export default function PricingPathwayTable({ pathways = [], isLoading = false }) {
  return (
    <section id="pricing-pathway-table" className="cn-section">
      <div className="cn-container">
        <CobaltSectionHead
          headingId="pricing-pathway-table-heading"
          heading="Every pathway, priced."
          lead="Each pathway has its own price and its own cost per course, which works out cheaper than Udemy. One payment opens every course in that pathway, for life — or take it on a membership for less."
        />
      </div>

      {isLoading ? (
        <div className="cn-container">
          <div className="rounded-cn-lg border border-cn-rule bg-white py-16 shadow-cn-1">
            <Loader fullScreen={false} tone="cobalt" label="Loading prices" />
          </div>
        </div>
      ) : pathways.length === 0 ? (
        <div className="cn-container">
          <p className="rounded-cn-lg border border-cn-rule bg-white p-10 text-center text-cn-ink-2 shadow-cn-1">
            No pathways are published yet.
          </p>
        </div>
      ) : (
        <PricingPathwayRail pathways={pathways} />
      )}
    </section>
  );
}

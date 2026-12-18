"use client";

import Loader from "@/components/ui/Loader";
import CobaltSectionHead from "@/components/features/home/CobaltSectionHead";
import PricingPathwayRow from "./PricingPathwayRow";

// Every published pathway and what it costs, with the action that buys it.
//
// The headline card above gives the range; this is where a visitor finds the
// figure for the bundle they actually want, and buys it without a detour
// through its own page. Prices come from the catalog rather than being listed
// here, so the page can never quote a figure the checkout would disagree with.
export default function PricingPathwayTable({ pathways = [], isLoading = false }) {
  return (
    <section id="pricing-pathway-table" className="cn-section">
      <div className="cn-container">
        <CobaltSectionHead
          headingId="pricing-pathway-table-heading"
          heading="Every pathway, priced."
          lead="One payment opens every course in the bundle, for life. Buy two to five in one cart and the discount comes off at checkout."
        />

        {isLoading ? (
          <div className="rounded-cn-lg border border-cn-rule bg-white py-16 shadow-cn-1">
            <Loader fullScreen={false} tone="cobalt" label="Loading prices" />
          </div>
        ) : pathways.length === 0 ? (
          <p className="rounded-cn-lg border border-cn-rule bg-white p-10 text-center text-cn-ink-2 shadow-cn-1">
            No pathways are published yet.
          </p>
        ) : (
          // Deliberately not a `cn-reveal` block, unlike the panels around it:
          // each row renders its own checkout and sign-in dialogs, and an
          // unrevealed block carries `transform: translateY(28px)`, which makes
          // it the containing block for every `position: fixed` descendant. The
          // dialog then opens measured from the top of the table rather than the
          // top of the window — a thousand-odd pixels down the page, where
          // nobody sees it. (The same rule that keeps a Modal out of a Modal in
          // the teacher application review.)
          <div className="divide-y divide-cn-rule overflow-hidden rounded-cn-lg border border-cn-rule bg-white shadow-cn-1">
            {pathways.map((pathway) => (
              <PricingPathwayRow key={pathway.id} pathway={pathway} />
            ))}
          </div>
        )}
      </div>
    </section>
  );
}

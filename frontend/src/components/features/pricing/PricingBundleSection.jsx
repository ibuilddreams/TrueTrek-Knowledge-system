"use client";

import {
  PATHWAY_BUNDLES,
  pathwaysAddedByBundle,
  pathwaysInBundle,
} from "@/data/pathwayBundles";
import PricingBundleCard from "./PricingBundleCard";

// The three pathway bundles under the current plans.
//
// Each card is handed both lists and they are two different things.
// `included` is everything the bundle opens, which is what is bought, what
// ownership is judged against and what the checkout modal itemises.
// `added` is only what that rung adds over the one below it, which is what
// the card prints — see `PricingBundleCard` for why.
export default function PricingBundleSection({ pathways = [] }) {
  return (
    <section id="pricing-bundles" className="cn-section pt-0">
      <div className="cn-container">
        <div className="mb-8 max-w-[46rem]">
          <h2 className="text-cn-2xl font-bold tracking-[-0.02em] text-cn-ink">
            Pathway bundles
          </h2>
          {/* The cards say which bundle contains which in their own right
              now, so this no longer repeats it. What is left is the thing no
              card can say: one payment, and the per-pathway prices further
              down the page. */}
          <p className="mt-2 text-cn-sm text-cn-ink-2">
            One payment opens every course in every pathway the bundle holds.
            Each pathway keeps its own price in the list below.
          </p>
        </div>

        <div className="grid items-stretch gap-6 lg:grid-cols-3">
          {PATHWAY_BUNDLES.map((bundle) => (
            <PricingBundleCard
              key={bundle.id}
              bundle={bundle}
              included={pathwaysInBundle(pathways, bundle.id)}
              added={pathwaysAddedByBundle(pathways, bundle.id)}
            />
          ))}
        </div>
      </div>
    </section>
  );
}

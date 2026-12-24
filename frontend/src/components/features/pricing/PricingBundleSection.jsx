"use client";

import { PATHWAY_BUNDLES, pathwaysInBundle } from "@/data/pathwayBundles";
import PricingBundleCard from "./PricingBundleCard";

// The three pathway bundles under the current plans. Each card lists the
// pathways the meeting named for that bundle, and the cost per course is
// worked out from those pathways' own prices and course counts.
export default function PricingBundleSection({ pathways = [] }) {
  return (
    <section id="pricing-bundles" className="cn-section pt-0">
      <div className="cn-container">
        <div className="mb-8 max-w-[46rem]">
          <h2 className="text-cn-2xl font-bold tracking-[-0.02em] text-cn-ink">
            Pathway bundles
          </h2>
          <p className="mt-2 text-cn-sm text-cn-ink-2">
            Pro includes Core. Flagship includes every published pathway.
            Each pathway keeps its own price in the list below.
          </p>
        </div>

        <div className="grid items-stretch gap-6 lg:grid-cols-3">
          {PATHWAY_BUNDLES.map((bundle) => (
            <PricingBundleCard
              key={bundle.id}
              bundle={bundle}
              included={pathwaysInBundle(pathways, bundle.id)}
            />
          ))}
        </div>
      </div>
    </section>
  );
}

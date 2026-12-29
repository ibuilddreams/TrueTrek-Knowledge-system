"use client";

import CobaltSectionHead from "@/components/features/home/CobaltSectionHead";
import { PATHWAY_BUNDLES, pathwaysInBundle } from "@/data/pathwayBundles";
import CurriculumPathwayRow from "./CurriculumPathwayRow";

// The pathway section under the tier ladder, in one rail per pricing bundle:
// Core, then Pro, then Flagship.
//
// **The grouping is the pricing page's, not a second one.** `pathwaysInBundle`
// is the same function `PricingBundleCard` lists its pathways with, and
// `data/pathwayBundles.js` is the one place that mapping is written — so a
// pathway filed under Core here is a pathway a Core purchase actually opens,
// and the two pages cannot drift. It also means the bundles are cumulative
// exactly as the pricing page says they are: Pro repeats Core's pathways and
// Flagship repeats everything, because that is what each one buys. A pathway
// nobody has filed under Core or Pro still appears, in Flagship, so this
// section lists the whole published catalog as it did when it was one grid.
//
// The heading does not name how many pathways there are; every figure on a
// card comes from the API.
//
// A guest's withheld bundle price is a link to /pricing, handled by the card
// itself — there is no sign-in prompt to own here.
export default function CurriculumPathwayCards({ pathways = [] }) {
  if (pathways.length === 0) return null;

  const rails = PATHWAY_BUNDLES.map((bundle) => ({
    bundle,
    included: pathwaysInBundle(pathways, bundle.id),
  })).filter((rail) => rail.included.length > 0);

  if (rails.length === 0) return null;

  return (
    <section id="curriculum-pathway-cards" className="cn-section">
      <div className="cn-container">
        <CobaltSectionHead
          headingId="curriculum-pathway-cards-heading"
          heading="Pathways through it."
          lead="Grouped the way the pricing page sells them. Pro opens everything in Core, and Flagship opens every published pathway."
        />

        <div className="grid gap-14">
          {rails.map(({ bundle, included }, index) => (
            <CurriculumPathwayRow
              key={bundle.id}
              bundle={bundle}
              pathways={included}
              revealDelay={index}
            />
          ))}
        </div>
      </div>
    </section>
  );
}

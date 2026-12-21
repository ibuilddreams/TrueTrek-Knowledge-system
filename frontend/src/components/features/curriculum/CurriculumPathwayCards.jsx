"use client";

import CobaltSectionHead from "@/components/features/home/CobaltSectionHead";
import CobaltPathwayCard from "@/components/features/pathways/CobaltPathwayCard";

// The pathway card grid under the tier ladder. The heading does not name
// how many pathways there are; every figure on a card comes from the API.
//
// A guest's withheld bundle price is a link to /pricing, handled by the card
// itself — there is no sign-in prompt to own here.
export default function CurriculumPathwayCards({ pathways = [] }) {
  if (pathways.length === 0) return null;

  return (
    <section id="curriculum-pathway-cards" className="cn-section">
      <div className="cn-container">
        <CobaltSectionHead
          headingId="curriculum-pathway-cards-heading"
          heading="Pathways through it."
          lead="A pathway bundles the courses for one kind of learner. Prices show at checkout."
        />

        <div className="grid gap-6 sm:grid-cols-2 lg:grid-cols-3">
          {pathways.map((pathway, index) => (
            <CobaltPathwayCard
              key={pathway.id}
              pathway={pathway}
              revealDelay={index % 3}
            />
          ))}
        </div>
      </div>
    </section>
  );
}

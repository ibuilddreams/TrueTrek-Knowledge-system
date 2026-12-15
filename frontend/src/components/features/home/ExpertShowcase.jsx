"use client";

import { useQuery } from "@tanstack/react-query";
import { getPublicInstructors } from "@/services/instructorsService";
import CobaltSectionHead from "./CobaltSectionHead";
import ExpertCard from "./ExpertCard";
import ExpertCardSkeleton from "./ExpertCardSkeleton";

// Two full rows of four on a wide screen. The endpoint pages, so this is the
// page size asked for rather than a slice taken after the fact.
const EXPERT_PREVIEW_LIMIT = 8;

/**
 * "Meet the Cool Nerdz experts." — the homepage's free preview of the people
 * who actually teach the catalog, open to a signed-out visitor.
 *
 * Unlike its neighbours this component owns its own `<section>` and heading
 * rather than being dropped inside one written in `Home.jsx`: it is the one
 * section on the page whose content may not exist (an environment where no
 * teacher has published a course yet), and a heading left standing over an
 * empty grid is worse than no section at all. Keeping the markup here is what
 * lets it remove itself whole. Returning `null` is safe for the page's rhythm
 * — `.cn-section + .cn-section` collapses the seam between whichever two
 * sections end up adjacent.
 *
 * It is shown to everyone, signed in or out. Nothing here is gated the way
 * bundle pricing is (`usePathwayPricing`): these profiles are public on the
 * course pages already, and hiding a teacher from a signed-in visitor would
 * only make the same page tell two people two different stories.
 */
export default function ExpertShowcase() {
  const {
    data: experts,
    isLoading,
    isError,
  } = useQuery({
    queryKey: ["home-public-instructors", EXPERT_PREVIEW_LIMIT],
    queryFn: async () => {
      const response = await getPublicInstructors({
        pageSize: EXPERT_PREVIEW_LIMIT,
      });
      return response?.data?.results || [];
    },
  });

  // A homepage says nothing rather than apologising: a failed request or a
  // catalog with no published teacher in it takes the whole section with it.
  if (isError || (!isLoading && !experts?.length)) return null;

  return (
    <section id="expert-showcase-section" className="cn-section relative z-10">
      <div className="cn-container">
        <CobaltSectionHead
          headingId="expert-showcase-heading"
          heading="Meet the Cool Nerdz experts."
          lead="Every course is led by a named instructor with a profile you can read before you enrol — their background, the courses they teach and the reviews their students left."
        />

        <div className="grid grid-cols-1 gap-6 sm:grid-cols-2 lg:grid-cols-4">
          {isLoading
            ? Array.from({ length: EXPERT_PREVIEW_LIMIT }, (_, index) => (
                <ExpertCardSkeleton key={index} />
              ))
            : experts.map((expert, index) => (
                <ExpertCard key={expert.id} instructor={expert} index={index} />
              ))}
        </div>
      </div>
    </section>
  );
}

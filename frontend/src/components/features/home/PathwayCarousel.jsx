"use client";

import Link from "next/link";
import { ArrowRight } from "lucide-react";
import { ROUTES } from "@/constants/routes";
import CourseSuggestionCarousel from "@/components/ui/CourseSuggestionCarousel";
import PathwayCarouselCard from "./PathwayCarouselCard";

// The strip of pathway cards that runs under the hero: "seventeen pathways,
// one portal", shown rather than claimed.
//
// It was a marquee — the list held twice in a track sliding -50% for ever —
// and is now a carousel the reader drives, because the two things that strip
// is for were fighting each other. A loop that never stops has no end, so
// there was no way to tell whether you had seen every bundle or the same
// handful twice, and a card you want to open is a moving target: hovering
// paused the animation, which is no help on a phone, where the only way to
// reach a card was to wait for it to come round. The carousel shows the same
// pathways in the catalog's own order, with a beginning and an end, arrow
// buttons on a desktop and a swipe on touch.
//
// `ui/CourseSuggestionCarousel` is that carousel, reused rather than rebuilt
// (it is already the home of this app's scroll-snap rail, arrow buttons and
// hidden scrollbar); `tone="cobalt"` is the public site's skin, the same one
// `InstructorFeedbackSection` passes.
//
// **The heading deliberately states no count.** It used to open "Seventeen
// pathways, one portal", spelled from `pathways.length` at render time, so it
// was never stale — but a number in that position is read as a claim about the
// size of the catalog, and a claim is a thing somebody has to keep agreeing
// with. It had already been written in prose elsewhere, it invites being
// copied into a deck or an email where it *is* fixed, and it makes every
// publish a copy change in the reader's mind even when it is not one in the
// code. The rail below is the honest answer to "how many" — you can count it,
// and it grows by itself. The list is every published pathway the query
// returned, in the catalog's order, with nothing sliced off.
//
// `PathwayCarouselCard` is the card, and it is a landscape one for reasons
// that belong to this page rather than to taste — see its own note.
export default function PathwayCarousel({ pathways = [] }) {
  if (pathways.length === 0) return null;

  return (
    <section
      id="pathway-carousel"
      className="grid grid-cols-1 gap-6 pt-10"
      aria-label="Pathways"
    >
      <div className="cn-container">
        <div className="flex flex-wrap items-baseline justify-between gap-4 border-t border-cn-rule pt-6">
          <p className="text-cn-sm text-cn-muted">
            <b className="font-semibold text-cn-ink">
              Every pathway, one portal.
            </b>{" "}
            Every learner starts somewhere different.
          </p>
          <Link
            href={ROUTES.CURRICULUM}
            className="inline-flex items-center gap-1.5 text-cn-sm font-semibold text-cn-accent no-underline transition-transform duration-150 ease-cn-out hover:-translate-y-px"
          >
            See the curriculum
            <ArrowRight className="w-4 h-4" />
          </Link>
        </div>
      </div>

      {/* Inside the container rather than full-bleed: the carousel's arrows
          sit just outside the rail, so an edge-to-edge track would put them
          off the side of the screen. */}
      <div className="cn-container">
        <CourseSuggestionCarousel ariaLabel="Pathways" tone="cobalt">
          {pathways.map((pathway) => (
            <PathwayCarouselCard key={pathway.id} pathway={pathway} />
          ))}
        </CourseSuggestionCarousel>
      </div>
    </section>
  );
}

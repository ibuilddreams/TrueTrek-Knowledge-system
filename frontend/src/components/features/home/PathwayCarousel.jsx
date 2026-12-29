"use client";

import { useEffect, useRef, useState } from "react";
import Link from "next/link";
import { ArrowRight } from "lucide-react";
import { ROUTES } from "@/constants/routes";
import PathwayCarouselCard from "./PathwayCarouselCard";

// How long one card takes to cross the strip, near enough. The animation's
// duration is this multiplied by the number of cards, so adding pathways
// makes the lap longer rather than making the strip travel faster — speed is
// the thing a reader notices, and it should not change with the catalog.
const SECONDS_PER_CARD = 5;

// A lap is never shorter than this, so a catalog of three or four pathways
// does not spin.
const MIN_DURATION_SECONDS = 30;

// How long the strip stays still after a touch. Long enough to read the card
// under your thumb and tap it; short enough that a stray graze does not stop
// the strip for the rest of the visit.
const TOUCH_PAUSE_MS = 2500;

// The strip of pathway cards that runs under the hero: "every pathway, one
// portal", shown rather than claimed.
//
// **It moves by itself.** The track holds the list **twice** and slides
// exactly -50%, which is what makes the loop seamless — at the end of the
// animation the second copy sits precisely where the first began, so the jump
// back to 0 is invisible. Change one of those two things and you must change
// the other. (The cards carry their own right margin rather than the track
// carrying a flex `gap`, for the same arithmetic: see `PathwayCarouselCard`.)
//
// It was briefly an arrow-driven carousel, and the thing that cost is the
// reason this is back: a strip that only moves when pressed shows a visitor
// three bundles and says nothing about the rest, and most visitors never
// press. Motion is how the breadth of the catalog gets seen at all.
//
// What an auto-running strip owes the reader in return is a way to stop it,
// because a card you want to open is otherwise a moving target. There are
// three brakes and the third is the one a CSS-only marquee misses: hover,
// focus-within, and **touch** — `data-paused` is set on the track while a
// finger is on the strip and for a moment after, so a tap on a phone lands on
// a card that has stopped rather than on whatever slid under it. A reader who
// has asked for no motion gets no animation and an ordinary swipeable rail
// instead (`globals.css`).
//
// Only the first copy is in the accessibility tree; the loop's duplicate is
// `aria-hidden` and `inert`, so the pathways are neither announced twice nor
// tabbed through twice.
//
// **The heading deliberately states no count.** It used to open "Seventeen
// pathways, one portal", spelled from `pathways.length` at render time, so it
// was never stale — but a number in that position is read as a claim about the
// size of the catalog, and a claim is a thing somebody has to keep agreeing
// with. It had already been written in prose elsewhere, it invites being
// copied into a deck or an email where it *is* fixed, and it makes every
// publish a copy change in the reader's mind even when it is not one in the
// code. The strip below is the honest answer to "how many" — you can count it,
// and it grows by itself. The list is every published pathway the query
// returned, in the catalog's order, with nothing sliced off.
//
// `PathwayCarouselCard` is the card, and it is a landscape one for reasons
// that belong to this page rather than to taste — see its own note.
export default function PathwayCarousel({ pathways = [] }) {
  const [isTouchPaused, setIsTouchPaused] = useState(false);
  const resumeTimer = useRef(null);

  useEffect(() => () => clearTimeout(resumeTimer.current), []);

  function pauseForTouch() {
    clearTimeout(resumeTimer.current);
    setIsTouchPaused(true);
  }

  function resumeAfterTouch() {
    clearTimeout(resumeTimer.current);
    resumeTimer.current = setTimeout(
      () => setIsTouchPaused(false),
      TOUCH_PAUSE_MS,
    );
  }

  if (pathways.length === 0) return null;

  const duration = Math.max(
    MIN_DURATION_SECONDS,
    pathways.length * SECONDS_PER_CARD,
  );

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

      {/* Full-bleed rather than inside `cn-container`: the strip runs off both
          edges of the screen, which is what makes it read as a passing band
          rather than a box, and the mask fades the cards in and out at the
          ends so they arrive and leave instead of being cut. There are no
          arrows to leave room for any more. */}
      <div
        className="cn-marquee-mask"
        onTouchStart={pauseForTouch}
        onTouchEnd={resumeAfterTouch}
        onTouchCancel={resumeAfterTouch}
      >
        <ul
          /* No horizontal padding and no flex `gap` on the track: both would
             widen it without widening either copy, and -50% would then land
             somewhere short of the seam. `py-1` is vertical and costs the
             arithmetic nothing — it is there so a card's hover lift is not
             clipped by the mask's `overflow: hidden`. */
          className="cn-marquee-track flex w-max py-1"
          style={{ "--cn-marquee-duration": `${duration}s` }}
          data-paused={isTouchPaused ? "true" : undefined}
        >
          {pathways.map((pathway) => (
            <PathwayCarouselCard key={`a-${pathway.id}`} pathway={pathway} />
          ))}
          {/* The loop's duplicate — each card hidden from the accessibility
              tree and inert, so the list is read and tabbed through once. */}
          {pathways.map((pathway) => (
            <PathwayCarouselCard
              key={`b-${pathway.id}`}
              pathway={pathway}
              decorative
            />
          ))}
        </ul>
      </div>
    </section>
  );
}

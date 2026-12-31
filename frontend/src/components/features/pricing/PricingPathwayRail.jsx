"use client";

import { useEffect, useRef, useState } from "react";
import { ROUTES } from "@/constants/routes";
import { usePathwayPurchase } from "@/components/features/pathways/detail/usePathwayPurchase";
import PathwayCheckoutModal from "@/components/features/pathways/PathwayCheckoutModal";
import SignInToSelectModal from "@/components/features/pathways/SignInToSelectModal";
import PricingPathwayCard from "./PricingPathwayCard";

// How long one card takes to cross the strip, near enough. The animation's
// duration is this multiplied by the number of cards, so adding pathways makes
// the lap longer rather than making the strip travel faster — speed is the
// thing a reader notices, and it should not change with the catalog. Slower
// than the homepage's five seconds, because these cards carry a price to read
// and a button to aim at rather than a name to glance at.
const SECONDS_PER_CARD = 7;

// A lap is never shorter than this, so a catalog of three or four pathways
// does not spin.
const MIN_DURATION_SECONDS = 30;

// How long the strip stays still after a touch. Long enough to read the card
// under your thumb and press its button; short enough that a stray graze does
// not stop the strip for the rest of the visit.
const TOUCH_PAUSE_MS = 2500;

// Opening a dialog never resolves to this; it only keeps the hook below
// unconditional while nothing is selected.
const NO_PATHWAY = {};

// The pricing page's pathway strip: every published bundle, its price, and the
// button that buys it, running past by itself.
//
// It is the homepage's marquee (`.cn-marquee-mask` / `.cn-marquee-track` in
// `globals.css`, the same CSS `PathwayCarousel` drives) rather than the
// arrow-driven rail the curriculum pages use. Three of its rules carry over
// unchanged and are what make the loop work: the track holds the list
// **twice** and slides exactly -50%, so the second copy sits precisely where
// the first began and the jump back is invisible; the cards carry their own
// right margin rather than the track carrying a flex `gap`, for that same
// arithmetic; and hover, focus and touch all stop it, because a card you want
// to press is otherwise a moving target.
//
// **Two things are different here, and both come from these cards being
// purchase cards rather than links.**
//
// The dialogs are held *outside* the strip. `.cn-marquee-track` animates a
// `transform`, which makes it the containing block for every `position:
// fixed` descendant — a checkout dialog rendered inside a card would be
// measured against a sliding track instead of the window. So one
// `usePathwayPurchase` lives here, for whichever pathway was pressed, and the
// cards ask for it through `onAct`. That also means one `useStripeCheckout`
// on the page rather than one per card, which at two copies of thirty-odd
// pathways is the difference between one mutation and sixty-eight.
//
// And the strip stops while a dialog is open. The CSS pauses on
// `:focus-within`, which cannot see focus that has moved into a dialog
// rendered outside the mask, so `data-paused` is set from the selection as
// well as from touch. Left running, the card somebody was buying would travel
// out of sight behind the overlay.
//
// A reader who has asked for no motion gets no animation and an ordinary
// swipeable rail instead (`globals.css`).
export default function PricingPathwayRail({ pathways = [] }) {
  const [isTouchPaused, setIsTouchPaused] = useState(false);
  const [selected, setSelected] = useState(null);
  const resumeTimer = useRef(null);

  const purchase = usePathwayPurchase(selected || NO_PATHWAY);

  useEffect(() => () => clearTimeout(resumeTimer.current), []);

  // Pressing a card sets the pathway; the dialog opens on the render after
  // that, once `purchase` has been rebuilt for it. Calling `act()` in the
  // click handler would read the previous pathway's mode.
  useEffect(() => {
    if (selected) purchase.act();
    // `purchase` is rebuilt every render; this must run on a new selection
    // only, or it would reopen the dialog the reader just closed.
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [selected]);

  function pauseForTouch() {
    clearTimeout(resumeTimer.current);
    setIsTouchPaused(true);
  }

  function resumeAfterTouch() {
    clearTimeout(resumeTimer.current);
    resumeTimer.current = setTimeout(() => setIsTouchPaused(false), TOUCH_PAUSE_MS);
  }

  function closeSignIn() {
    purchase.closeSignIn();
    setSelected(null);
  }

  function closeCheckout() {
    if (purchase.isSubmitting) return;
    purchase.closeCheckout();
    setSelected(null);
  }

  if (pathways.length === 0) return null;

  const duration = Math.max(
    MIN_DURATION_SECONDS,
    pathways.length * SECONDS_PER_CARD,
  );

  return (
    <>
      {/* Full-bleed rather than inside `cn-container`: the strip runs off both
          edges of the screen, which is what makes it read as a passing band
          rather than a box, and the mask fades the cards in and out at the
          ends so they arrive and leave instead of being cut. */}
      <div
        className="cn-marquee-mask"
        onTouchStart={pauseForTouch}
        onTouchEnd={resumeAfterTouch}
        onTouchCancel={resumeAfterTouch}
      >
        <ul
          /* No horizontal padding and no flex `gap` on the track: both would
             widen it without widening either copy, and -50% would then land
             somewhere short of the seam. `py-2` is vertical and costs the
             arithmetic nothing — it is there so a card's shadow is not
             clipped by the mask's `overflow: hidden`. */
          className="cn-marquee-track flex w-max items-stretch py-2"
          style={{ "--cn-marquee-duration": `${duration}s` }}
          data-paused={isTouchPaused || selected ? "true" : undefined}
        >
          {pathways.map((pathway) => (
            <PricingPathwayCard
              key={`a-${pathway.id}`}
              pathway={pathway}
              onAct={setSelected}
            />
          ))}
          {/* The loop's duplicate. Hidden from the accessibility tree and out
              of the tab order, but still buyable with a mouse — see
              `PricingPathwayCard`. */}
          {pathways.map((pathway) => (
            <PricingPathwayCard
              key={`b-${pathway.id}`}
              pathway={pathway}
              onAct={setSelected}
              decorative
            />
          ))}
        </ul>
      </div>

      {/* Outside the mask, and so outside the transformed track. `next` is
          this page, so a guest who signs in from here lands back on the price
          list they were reading. */}
      <SignInToSelectModal
        isOpen={purchase.isSignInOpen}
        onClose={closeSignIn}
        pathwayName={selected?.name}
        intent={purchase.signInIntent}
        nextPath={ROUTES.PRICING}
      />

      <PathwayCheckoutModal
        tone="cobalt"
        isOpen={purchase.isCheckoutOpen}
        pathways={selected ? [selected] : []}
        discountPercent={purchase.discountPercent}
        isSubmitting={purchase.isSubmitting}
        onClose={closeCheckout}
        onConfirm={purchase.confirmCheckout}
      />
    </>
  );
}

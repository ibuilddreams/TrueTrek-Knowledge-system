"use client";

import { useEffect, useLayoutEffect, useMemo, useRef, useState } from "react";
import { createPortal } from "react-dom";
import { useQuery } from "@tanstack/react-query";
import { ChevronDown, Layers, Route } from "lucide-react";
import { getMyPathways, getPublicPathways } from "@/services/pathwaysService";
import { PAYMENT_KINDS } from "@/services/paymentsService";
import { useStripeCheckout } from "@/hooks/useStripeCheckout";
import { formatCoursePrice } from "@/lib/store";
import { formatListPrice, pathwayListPrice } from "@/data/membershipOffer";
import { useAuth } from "@/hooks/useAuth";
import PathwayCheckoutModal from "@/components/features/pathways/PathwayCheckoutModal";
import PathwayPreviewModal from "./PathwayPreviewModal";
import { PortalIcon, PortalKicker } from "./shell/PortalUI";

/** Matches the list's own cap, and what the flip decision is measured against. */
const DROPDOWN_MAX_HEIGHT = 320;
/** The widest the list gets on a roomy screen; it never exceeds the viewport. */
const DROPDOWN_PREFERRED_WIDTH = 384;
/** Breathing room kept against the trigger and the window edges. */
const GAP = 8;
const EDGE = 16;
/** However little room there is, the list never collapses to a sliver. */
const MIN_HEIGHT = 120;

// Lets a student pick another pathway from a dropdown and buy it. Paying
// leaves this page for Stripe and comes back to /checkout/complete, which is
// what sends them on to the courses it unlocked.
export default function MorePathwaysPicker() {
  const { isStudent } = useAuth();
  const containerRef = useRef(null);
  const triggerRef = useRef(null);
  const popupRef = useRef(null);
  const [popupStyle, setPopupStyle] = useState(null);

  const [isMenuOpen, setIsMenuOpen] = useState(false);
  // Kept after closing so the preview modal's exit animation doesn't go empty.
  const [previewPathway, setPreviewPathway] = useState(null);
  const [isPreviewOpen, setIsPreviewOpen] = useState(false);
  const [selectedPathway, setSelectedPathway] = useState(null);
  const [isCheckoutOpen, setIsCheckoutOpen] = useState(false);

  const { data: allPathways = [], isLoading: isLoadingAll } = useQuery({
    queryKey: ["public-pathways", "portal-picker"],
    queryFn: async () => {
      const response = await getPublicPathways({ page: 1, pageSize: 100 });
      return response?.data?.results || [];
    },
    enabled: isStudent,
  });

  const { data: myPathways = [], isLoading: isLoadingMine } = useQuery({
    queryKey: ["my-pathways"],
    queryFn: async () => {
      const response = await getMyPathways();
      return response?.data || [];
    },
    enabled: isStudent,
  });

  const availablePathways = useMemo(() => {
    const ownedIds = new Set(myPathways.map((entry) => entry.pathway?.id));
    return allPathways.filter((pathway) => !ownedIds.has(pathway.id));
  }, [allPathways, myPathways]);

  /**
   * Place the list in the viewport rather than inside the card.
   *
   * This picker is the last thing on the "My courses" page, and an
   * absolutely positioned list adds no page height — so a list that opened
   * downwards ran off the bottom of the window with nothing to scroll to,
   * and its final options could not be reached at all. Measuring the trigger
   * and flipping upwards when the room is above is the same thing
   * `ui/SearchableSelect` and `ui/MultiSelect` already do, so all three
   * behave alike; the height is clamped to the space that actually exists,
   * which is what stops the list being cut off whichever way it opens.
   */
  useLayoutEffect(() => {
    if (!isMenuOpen || !triggerRef.current) return undefined;

    const updatePosition = () => {
      const trigger = triggerRef.current;
      if (!trigger) return;
      const rect = trigger.getBoundingClientRect();
      const spaceBelow = window.innerHeight - rect.bottom - GAP - EDGE;
      const spaceAbove = rect.top - GAP - EDGE;
      const openUpward = spaceBelow < DROPDOWN_MAX_HEIGHT && spaceAbove > spaceBelow;

      // Right-aligned to the trigger and wider than it on a roomy screen,
      // as the original design was, but never wider than the window.
      const width = Math.min(
        Math.max(rect.width, DROPDOWN_PREFERRED_WIDTH),
        window.innerWidth - EDGE * 2,
      );
      const left = Math.min(
        Math.max(EDGE, rect.right - width),
        window.innerWidth - width - EDGE,
      );

      const available = Math.max(0, openUpward ? spaceAbove : spaceBelow);
      const maxHeight = Math.max(MIN_HEIGHT, Math.min(DROPDOWN_MAX_HEIGHT, available));

      // Glued to the trigger, then clamped so the panel can never sit outside
      // the window. The clamp is a no-op in the ordinary case; it earns its
      // place when the trigger is only partly on screen — mid-scroll, or on a
      // short window — where the unclamped offset would put the list beyond
      // the viewport and give us back the bug this method fixes.
      const offset = openUpward
        ? window.innerHeight - rect.top + GAP
        : rect.bottom + GAP;
      const clamped = Math.min(
        Math.max(EDGE, offset),
        window.innerHeight - EDGE - maxHeight,
      );

      setPopupStyle({
        position: "fixed",
        left,
        width,
        maxHeight,
        ...(openUpward ? { bottom: clamped } : { top: clamped }),
      });
    };

    updatePosition();
    // `true` so it also follows the portal's own scrolling ancestors.
    window.addEventListener("scroll", updatePosition, true);
    window.addEventListener("resize", updatePosition);
    return () => {
      window.removeEventListener("scroll", updatePosition, true);
      window.removeEventListener("resize", updatePosition);
    };
  }, [isMenuOpen]);

  useEffect(() => {
    if (!isMenuOpen) return undefined;
    function handlePointerDown(event) {
      // The list is portalled to <body>, so it is no longer inside
      // `containerRef`; without this second check, pressing an option would
      // close the menu on mousedown and unmount the button before its click
      // ever fired.
      if (popupRef.current && popupRef.current.contains(event.target)) return;
      if (containerRef.current && !containerRef.current.contains(event.target)) {
        setIsMenuOpen(false);
      }
    }
    function handleKeyDown(event) {
      if (event.key === "Escape") setIsMenuOpen(false);
    }
    document.addEventListener("mousedown", handlePointerDown);
    document.addEventListener("keydown", handleKeyDown);
    return () => {
      document.removeEventListener("mousedown", handlePointerDown);
      document.removeEventListener("keydown", handleKeyDown);
    };
  }, [isMenuOpen]);

  // Payment comes first now: this opens a Stripe Checkout Session and hands
  // the browser to Stripe. Nothing is unlocked here, so what used to run in
  // `onSuccess` — the toasts, the cache invalidations, the post-purchase
  // courses modal — belongs to /checkout/complete, which is a fresh page
  // load and rebuilds those caches anyway.
  const checkout = useStripeCheckout({
    fallbackMessage: "Checkout failed. Please try again.",
    // Close the review dialog as Stripe's opens, so the two are never
    // stacked on each other.
    onStarted: () => {
      setIsCheckoutOpen(false);
      setSelectedPathway(null);
    },
  });

  if (!isStudent) return null;
  const isLoading = isLoadingAll || isLoadingMine;
  // Nothing to offer (already owns everything) — stay out of the way. The
  // post-purchase courses modal that used to keep this mounted is gone: a
  // purchase now finishes on /checkout/complete, which sends the student to
  // My courses rather than back here.
  if (!isLoading && availablePathways.length === 0) return null;

  function handleSelect(pathway) {
    setPreviewPathway(pathway);
    setIsMenuOpen(false);
    setIsPreviewOpen(true);
  }

  function handlePurchaseFromPreview(pathway) {
    setSelectedPathway(pathway);
    setIsPreviewOpen(false);
    setIsCheckoutOpen(true);
  }

  return (
    <>
      <div
        ref={containerRef}
        className="relative rounded-cn-p border border-cn-p-line bg-cn-p-card p-5"
      >
        <div className="flex flex-col justify-between gap-4 sm:flex-row sm:items-center">
          <div className="flex min-w-0 items-center gap-3">
            <PortalIcon icon={Route} size="lg" />
            <div className="min-w-0">
              <PortalKicker>Grow your library</PortalKicker>
              <h3 className="text-base font-bold text-cn-p-ink">Explore more pathways</h3>
              <p className="text-[13px] text-cn-p-ink-2">
                Pick another pathway to unlock all of its courses and keep learning.
              </p>
            </div>
          </div>

          <div className="relative w-full shrink-0 sm:w-72">
            <button
              ref={triggerRef}
              type="button"
              onClick={() => setIsMenuOpen((open) => !open)}
              disabled={isLoading}
              aria-haspopup="listbox"
              aria-expanded={isMenuOpen}
              className="flex h-11 w-full items-center justify-between gap-3 rounded-cn-p-sm border border-cn-p-line-2 bg-cn-p-card px-4 text-sm text-cn-p-ink transition-colors duration-150 hover:border-cn-p-ink disabled:cursor-not-allowed disabled:opacity-60"
            >
              <span className="truncate">
                {isLoading ? "Loading pathways..." : "Choose a pathway"}
              </span>
              <span className="flex shrink-0 items-center gap-2">
                {!isLoading && (
                  <span className="text-xs text-cn-p-muted tabular-nums">
                    {availablePathways.length}
                  </span>
                )}
                <ChevronDown
                  className={`h-4 w-4 text-cn-p-ink-2 transition-transform ${isMenuOpen ? "rotate-180" : ""}`}
                />
              </span>
            </button>

            {isMenuOpen &&
              popupStyle &&
              createPortal(
                <ul
                  ref={popupRef}
                  role="listbox"
                  aria-label="Available pathways"
                  style={{ ...popupStyle, zIndex: 200 }}
                  className="overflow-y-auto rounded-cn-p border border-cn-p-line bg-cn-p-card p-1.5 shadow-cn-p"
                >
                {availablePathways.map((pathway) => (
                  <li key={pathway.id} role="option" aria-selected={false}>
                    <button
                      type="button"
                      onClick={() => handleSelect(pathway)}
                      className="flex w-full items-start justify-between gap-3 rounded-cn-p-sm p-3 text-left transition-colors duration-150 hover:bg-cn-p-page"
                    >
                      <span className="min-w-0">
                        <span className="block text-sm leading-snug font-semibold text-cn-p-ink">
                          {pathway.name}
                        </span>
                        <span className="mt-1 flex items-center gap-1.5 text-xs text-cn-p-ink-2">
                          <Layers className="h-3 w-3" />
                          {pathway.course_count ?? 0} course
                          {pathway.course_count === 1 ? "" : "s"}
                        </span>
                      </span>
                      {/* The quoted figure above what it costs. Written out
                          here on the portal's own tokens rather than through
                          the shared `PathwayMembershipOffer`, which carries
                          cobalt classes — the same reason `PathwayPriceTag`
                          renders its own. The figure itself still comes from
                          `data/membershipOffer.js`. No membership line in a
                          dropdown row: there is no room for one, and it would
                          have to be a link inside this button. */}
                      <span className="shrink-0 text-right">
                        {pathwayListPrice(pathway) !== null && (
                          <s className="relative block text-[11px] font-semibold text-cn-p-muted tabular-nums decoration-[1.5px]">
                            <span className="sr-only">Usual price </span>
                            {formatListPrice()}
                          </s>
                        )}
                        <span className="block text-sm font-semibold text-cn-p-accent">
                          {formatCoursePrice(pathway.base_price)}
                        </span>
                      </span>
                    </button>
                  </li>
                ))}
                </ul>,
                document.body,
              )}
          </div>
        </div>
      </div>

      <PathwayPreviewModal
        pathway={previewPathway}
        isOpen={isPreviewOpen}
        onClose={() => setIsPreviewOpen(false)}
        onPurchase={handlePurchaseFromPreview}
      />

      <PathwayCheckoutModal
        tone="cobalt"
        isOpen={isCheckoutOpen}
        pathways={selectedPathway ? [selectedPathway] : []}
        isSubmitting={checkout.isSubmitting}
        onClose={() => {
          if (checkout.isSubmitting) return;
          setIsCheckoutOpen(false);
          setSelectedPathway(null);
          // Backing out of payment returns to the preview rather than dropping the student.
          setIsPreviewOpen(true);
        }}
        onConfirm={() =>
          selectedPathway &&
          checkout.start({
            kind: PAYMENT_KINDS.PATHWAY,
            pathway_ids: [selectedPathway.id],
          })
        }
      />
    </>
  );
}

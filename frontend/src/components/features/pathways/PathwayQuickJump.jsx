"use client";

import { useEffect, useId, useRef, useState } from "react";
import Link from "next/link";
import { useQuery } from "@tanstack/react-query";
import { Check, ChevronDown, Route } from "lucide-react";
import { ROUTES } from "@/constants/routes";
import { getPublicPathways } from "@/services/pathwaysService";
import { getApiErrorMessage } from "@/lib/apiErrors";
import Popover from "@/components/ui/Popover";

// Every published pathway in one request. The grid behind this control is
// paginated nine at a time, so the obvious thing — reading the page's own
// query — would list only the nine a visitor is already looking at, which is
// the one list this dropdown is no use for. Its own key keeps it off the
// paginated cache rather than fighting it for the same entry, and both pages
// that carry this control share the one answer.
const ALL_PATHWAYS_PAGE_SIZE = 100;

// The panel is allowed to be wider than its trigger. Pathway names run to
// "The Coaches' Talent Development & Long-Term Athlete Growth Pathway", and
// at the trigger's own width every long one truncated at exactly the point
// that tells two of them apart.
const PREFERRED_MENU_WIDTH = 460;

// The two bands this control sits in. `paper` is the pathways index, whose
// header is the light paper-2 banner, so the trigger is the ordinary cobalt
// action. `ink` is the detail page's dark `.cdh` band, where that action
// would be blue on near-black: there the established treatment is the one
// the index's own checkout bar uses — white, with the accent carried by the
// text. Kept as a table rather than a ternary per element, the convention
// `SearchableSelect`'s palettes set, so the two cannot drift. The panel
// itself is white in both: it is a popover over the page, not part of the
// band it is anchored to.
const TONES = {
  paper: {
    trigger:
      "bg-cn-accent text-white hover:bg-cn-accent-2 focus-visible:outline-cn-accent",
    icon: "text-white",
  },
  ink: {
    trigger:
      "bg-white text-cn-accent-3 hover:bg-cn-paper focus-visible:outline-white",
    icon: "text-cn-accent",
  },
};

/**
 * "Choose your pathway" — the jump menu both public pathway pages carry.
 *
 * On the index it is a shortcut into a bundle's own page: the cards below are
 * two pages deep and a visitor who arrived knowing which pathway they came
 * for should not have to paginate to find it. On a detail page it is the same
 * control read as a switcher, which is why `currentSlug` marks the one being
 * read — without it the menu looks like a way to choose a pathway on a page
 * that has already chosen one.
 *
 * Options are real links, so they keep the keyboard, middle-click and
 * prefetch an `onClick` + `router.push` would quietly take away.
 */
export default function PathwayQuickJump({
  tone = "paper",
  // Layout belongs to the page, not to the control: the index drops it under
  // a two-column banner, the detail page into the left column of an ink band.
  // The default is the index's, which is where this started.
  className = "mt-8 w-full max-w-sm lg:col-span-full",
  // The pathway the page is already showing, if any.
  currentSlug,
  // An optional stable handle on the trigger, the convention this page's
  // other controls follow. The generated fallback is what makes the menu's
  // `aria-labelledby` safe whether or not a caller passes one, and unique if
  // two of these ever render on one page.
  id,
}) {
  const T = TONES[tone] ?? TONES.paper;
  const generatedId = useId();
  const triggerId = id || generatedId;
  const triggerRef = useRef(null);
  const listRef = useRef(null);
  const [isOpen, setIsOpen] = useState(false);
  // Clamped so a phone never gets a menu wider than its viewport. Measured
  // as it opens, because Popover takes a number and both the trigger and the
  // viewport are fluid.
  const [menuWidth, setMenuWidth] = useState(PREFERRED_MENU_WIDTH);

  const { data, isLoading, isError, error } = useQuery({
    queryKey: ["public-pathways", "all"],
    queryFn: async () => {
      const response = await getPublicPathways({ pageSize: ALL_PATHWAYS_PAGE_SIZE });
      return response?.data?.results || [];
    },
  });

  const pathways = data || [];

  // The panel is portalled to the end of <body>, so tabbing out of the
  // trigger walks the rest of the page before it ever reaches an option.
  // Moving focus onto the first one as the menu opens is what makes it
  // reachable from the keyboard at all; Escape hands focus back.
  useEffect(() => {
    if (!isOpen) return;
    listRef.current?.querySelector("a")?.focus();
  }, [isOpen, pathways.length]);

  function handleKeyDown(event) {
    if (event.key !== "Escape" || !isOpen) return;
    setIsOpen(false);
    triggerRef.current?.focus();
  }

  function openMenu() {
    const trigger = triggerRef.current;
    if (trigger) {
      setMenuWidth(
        Math.min(
          Math.max(trigger.offsetWidth, PREFERRED_MENU_WIDTH),
          window.innerWidth - 24,
        ),
      );
    }
    setIsOpen(true);
  }

  return (
    <div
      className={`cn-enter ${className}`}
      style={{ "--cn-delay": "150ms" }}
      onKeyDown={handleKeyDown}
    >
      <button
        id={triggerId}
        ref={triggerRef}
        type="button"
        onClick={() => (isOpen ? setIsOpen(false) : openMenu())}
        aria-haspopup="listbox"
        aria-expanded={isOpen}
        className={`flex h-[50px] w-full items-center gap-3 rounded-cn-sm px-5 text-left text-sm font-semibold transition-[background-color,transform] duration-150 ease-cn-out hover:-translate-y-px focus-visible:outline-2 focus-visible:outline-offset-[3px] ${T.trigger}`}
      >
        <Route className={`h-4 w-4 shrink-0 ${T.icon}`} />
        <span className="min-w-0 flex-1 truncate">Choose your pathway</span>
        <ChevronDown
          className={`h-4 w-4 shrink-0 transition-transform duration-150 ${
            isOpen ? "rotate-180" : ""
          }`}
        />
      </button>

      <Popover
        isOpen={isOpen}
        onClose={() => setIsOpen(false)}
        anchorRef={triggerRef}
        align="start"
        width={menuWidth}
        contentClassName="max-h-[320px] overflow-y-auto py-2"
        panelClassName="rounded-cn border border-cn-rule bg-white shadow-cn-3"
      >
        <ul ref={listRef} role="listbox" aria-labelledby={triggerId}>
          {isLoading && (
            <li className="px-4 py-3 text-sm text-cn-ink-2">Loading pathways...</li>
          )}

          {isError && (
            <li className="px-4 py-3 text-sm text-cn-ink-2">
              {getApiErrorMessage(error, "Unable to load pathways right now.")}
            </li>
          )}

          {!isLoading && !isError && pathways.length === 0 && (
            <li className="px-4 py-3 text-sm text-cn-ink-2">
              No pathways published yet.
            </li>
          )}

          {pathways.map((pathway) => {
            const isCurrent = Boolean(currentSlug) && pathway.slug === currentSlug;
            return (
              <li key={pathway.id} role="option" aria-selected={isCurrent}>
                <Link
                  href={`${ROUTES.PATHWAYS}/${pathway.slug}`}
                  aria-current={isCurrent ? "page" : undefined}
                  onClick={() => setIsOpen(false)}
                  className={`flex items-start gap-3 px-4 py-2.5 transition-colors duration-150 hover:bg-cn-paper-2 focus-visible:bg-cn-paper-2 focus-visible:outline-none ${
                    isCurrent ? "bg-cn-paper-2" : ""
                  }`}
                >
                  <span className="min-w-0 flex-1">
                    <span
                      className={`block text-sm font-semibold leading-snug ${
                        isCurrent ? "text-cn-accent" : "text-cn-ink"
                      }`}
                    >
                      {pathway.name}
                    </span>
                    <span className="block text-xs text-cn-muted">
                      {isCurrent
                        ? "You're reading this one"
                        : `${pathway.course_count} course${pathway.course_count === 1 ? "" : "s"}`}
                    </span>
                  </span>
                  {isCurrent && (
                    <Check
                      aria-hidden="true"
                      className="mt-0.5 h-4 w-4 shrink-0 text-cn-accent"
                    />
                  )}
                </Link>
              </li>
            );
          })}
        </ul>
      </Popover>
    </div>
  );
}

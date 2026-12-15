"use client";

import { useCallback, useEffect, useLayoutEffect, useRef, useState } from "react";
import { createPortal } from "react-dom";

const GAP = 8;
const EDGE = 8;
// Long enough that sweeping the pointer across a row of chips does not flash
// one tooltip per chip, short enough that a deliberate hover feels immediate.
const OPEN_DELAY_MS = 120;

/**
 * The explanation behind a tag.
 *
 * The admin portal is dense with chips — audience codes (`ATH`, `CNS`), the
 * evidence chips the three application queues are triaged on, ladder rungs,
 * course types, role markers — and a chip is short on purpose: it has to fit
 * in a table cell beside six others. What that costs is that the label alone
 * frequently does not say what it means, and the reader has nowhere to find
 * out without leaving the screen.
 *
 * The `title` attribute was what some of these used, and it is not good
 * enough: it waits about a second, renders in the operating system's own
 * styling rather than the product's, and never appears at all on a touch
 * screen.
 *
 * Three things about it are load-bearing.
 *
 * **It is portalled to `document.body`**, for the reason `Popover` and
 * `DateTimePicker` are: a chip usually sits inside a table or a modal, and a
 * `position: fixed` child of a `Modal` resolves against the modal rather than
 * the viewport (its `backdrop-filter` makes it the containing block), while
 * an absolutely-positioned one is clipped by the first ancestor that scrolls.
 * Its `z-[700]` clears every overlay in the app, the sign-in modal at
 * `z-[600]` included, because a tooltip opened from inside one has to be
 * readable over it.
 *
 * **The label is always in the accessibility tree**, as an `sr-only` child
 * rather than an `aria-describedby` description — a description is only
 * announced for something focusable, and these chips are inert text. So a
 * screen reader reads "ATH, Student Athletes …" in one pass whether or not
 * anybody hovered, and the visual bubble is purely the sighted reader's half
 * of the same sentence. That is also why there is no `aria-describedby` here
 * at all: pointing one at the element's own child would have the label read
 * twice.
 *
 * **`focusable` is off by default**, which is the one place this departs from
 * the usual tooltip. A keyboard stop per chip would be forty extra stops
 * between the top of an application queue and its first Review button, and it
 * would buy a screen reader nothing it is not already given above. Pass
 * `focusable` for a tag that stands alone. Focus still opens the bubble
 * either way, so wrapping something already focusable — a button, a link —
 * gets it for free.
 */
export default function Tooltip({
  label,
  children,
  placement = "top",
  focusable = false,
  className = "inline-flex",
}) {
  const [isOpen, setIsOpen] = useState(false);
  const [mounted, setMounted] = useState(false);
  const [position, setPosition] = useState({ top: 0, left: 0 });
  const anchorRef = useRef(null);
  const bubbleRef = useRef(null);
  const timerRef = useRef(null);

  useEffect(() => setMounted(true), []);

  const close = useCallback(() => {
    if (timerRef.current) {
      clearTimeout(timerRef.current);
      timerRef.current = null;
    }
    setIsOpen(false);
  }, []);

  const open = useCallback((immediate = false) => {
    if (timerRef.current) clearTimeout(timerRef.current);
    if (immediate) {
      timerRef.current = null;
      setIsOpen(true);
      return;
    }
    timerRef.current = setTimeout(() => {
      timerRef.current = null;
      setIsOpen(true);
    }, OPEN_DELAY_MS);
  }, []);

  // A pending timer that outlives the component would set state on an
  // unmounted one, and a row of chips unmounts on every page of a table.
  useEffect(
    () => () => {
      if (timerRef.current) clearTimeout(timerRef.current);
    },
    [],
  );

  // Measured once the bubble exists, so the flip is decided on its real
  // height rather than on a guess — these labels run to a sentence and wrap
  // to two or three lines. A layout effect, so the move happens before the
  // browser paints and the bubble is never seen in the corner first.
  useLayoutEffect(() => {
    if (!isOpen) return;
    const anchor = anchorRef.current;
    const bubble = bubbleRef.current;
    if (!anchor || !bubble) return;

    const anchorRect = anchor.getBoundingClientRect();
    const bubbleRect = bubble.getBoundingClientRect();
    const viewportWidth = window.innerWidth;
    const viewportHeight = window.innerHeight;

    const fitsAbove = anchorRect.top - GAP - bubbleRect.height >= EDGE;
    const fitsBelow =
      anchorRect.bottom + GAP + bubbleRect.height <= viewportHeight - EDGE;
    const below =
      placement === "bottom" ? fitsBelow || !fitsAbove : !fitsAbove && fitsBelow;

    const top = below
      ? anchorRect.bottom + GAP
      : anchorRect.top - GAP - bubbleRect.height;

    const centred = anchorRect.left + anchorRect.width / 2 - bubbleRect.width / 2;
    const left = Math.min(
      Math.max(EDGE, centred),
      Math.max(EDGE, viewportWidth - bubbleRect.width - EDGE),
    );

    setPosition({ top, left });
  }, [isOpen, placement, label]);

  useEffect(() => {
    if (!isOpen) return;

    const handleKeyDown = (event) => {
      if (event.key === "Escape") close();
    };
    // A tooltip anchored to something that has moved is a tooltip pointing at
    // nothing, so a scroll or a resize dismisses it rather than chasing it.
    const handleScroll = () => close();
    // Covers the touch case: the tap that opened it fired `pointerenter`, and
    // the next tap anywhere else is what takes it away again.
    const handlePointerDown = (event) => {
      if (anchorRef.current?.contains(event.target)) return;
      close();
    };

    document.addEventListener("keydown", handleKeyDown);
    document.addEventListener("pointerdown", handlePointerDown);
    window.addEventListener("scroll", handleScroll, true);
    window.addEventListener("resize", handleScroll);

    return () => {
      document.removeEventListener("keydown", handleKeyDown);
      document.removeEventListener("pointerdown", handlePointerDown);
      window.removeEventListener("scroll", handleScroll, true);
      window.removeEventListener("resize", handleScroll);
    };
  }, [isOpen, close]);

  if (!label) return children;

  return (
    <span
      ref={anchorRef}
      className={`${className} max-w-full`}
      onPointerEnter={() => open()}
      onPointerLeave={close}
      // Focus is immediate: somebody who tabbed here is already waiting.
      onFocus={() => open(true)}
      onBlur={close}
      tabIndex={focusable ? 0 : undefined}
    >
      {children}
      <span className="sr-only"> — {label}</span>
      {mounted &&
        isOpen &&
        createPortal(
          <span
            // Hidden from assistive technology on purpose: the `sr-only`
            // label above is the same sentence, and it is there whether or
            // not anybody hovered.
            ref={bubbleRef}
            aria-hidden="true"
            style={{ position: "fixed", top: position.top, left: position.left }}
            className="pointer-events-none z-[700] max-w-[17rem] rounded-lg bg-cn-p-ink px-2.5 py-1.5 text-left text-xs leading-relaxed font-light text-white shadow-cn-p"
          >
            {label}
          </span>,
          document.body,
        )}
    </span>
  );
}

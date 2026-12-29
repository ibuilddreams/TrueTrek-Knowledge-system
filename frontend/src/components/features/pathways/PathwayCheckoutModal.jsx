"use client";

import { useEffect } from "react";
import { ArrowRight, Lock, Route, ShieldCheck } from "lucide-react";
import { AnimatePresence, motion } from "motion/react";
import { CHECKOUT_SECURITY_HEADING, CHECKOUT_SECURITY_NOTE } from "@/constants/checkout";
import { formatCoursePrice } from "@/lib/store";
import { CN_BTN_PRIMARY } from "@/components/ui/cobaltStyles";
import CloseButton from "@/components/ui/CloseButton";

// The review step: what you are about to buy, and one button that opens
// Stripe.
//
// It used to carry cardholder name, card number, expiry and CVV — a simulated
// form whose contents went nowhere. Those are gone rather than rewired: the
// card is typed into Stripe's own iframe, which opens as a dialog over this
// one, so a card field here would be one this app has no business rendering —
// and the fastest way to make a checkout look like a phishing page is to
// collect a card number on a domain with no reason to want one.
//
// What is left is what a confirmation screen is for: the bundle, what it
// opens, what it costs, and the handover.

// This modal opens over four screens that are not all on the same design:
// `/pathways` is cobalt while the pathway detail page, the custom builder and
// the student portal's picker are still porcelain. So the look is a prop with
// the old values as its default — the same `tone` convention the other shared
// components here use.
const TONES = {
  porcelain: {
    overlay: "bg-ink/60",
    panel: "bg-paper rounded-panel border-line shadow-2xl",
    close:
      "absolute top-5 right-5 text-muted hover:text-ink bg-paper/90 p-2 rounded-full shadow-md z-10 border border-line transition",
    badge: "rounded-xl bg-pine text-paper",
    eyebrow: "text-[10px] font-medium uppercase tracking-[0.14em] text-muted",
    title: "text-[22px] leading-[1.12] font-light text-ink",
    summary: "border-line bg-porcelain/70",
    lineLabel: "text-muted",
    linePrice: "text-ink",
    rule: "border-line",
    totalLabel: "text-ink",
    totalPrice: "text-moss",
    note: "text-muted",
    listFade: "from-porcelain",
    secureBox: "border-line bg-porcelain/70",
    secureIcon: "text-moss",
    secureHeading: "text-ink",
    secureBody: "text-muted",
    submit:
      "w-full flex items-center justify-center gap-2 bg-gold hover:brightness-95 text-ink text-xs font-semibold uppercase tracking-widest py-3.5 rounded-full shadow-md transition-all duration-200 disabled:opacity-70 disabled:cursor-not-allowed",
  },
  cobalt: {
    overlay: "bg-cn-ink/65",
    panel: "bg-white rounded-cn-lg border-cn-rule shadow-cn-3",
    close:
      "absolute top-5 right-5 z-10 rounded-cn-sm border border-cn-rule bg-white/90 p-2 text-cn-muted shadow-cn-1 transition-colors duration-150 hover:text-cn-ink",
    badge: "rounded-cn bg-cn-accent text-white",
    eyebrow: "text-[11px] font-semibold uppercase tracking-[0.08em] text-cn-muted",
    title: "text-cn-xl leading-[1.08] font-extrabold tracking-[-0.025em] text-cn-ink",
    summary: "border-cn-rule bg-cn-paper-2",
    lineLabel: "text-cn-ink-2",
    linePrice: "text-cn-ink",
    rule: "border-cn-rule",
    totalLabel: "text-cn-ink",
    totalPrice: "text-cn-ink",
    note: "text-cn-muted",
    listFade: "from-cn-paper-2",
    secureBox: "border-cn-rule bg-cn-paper-2",
    secureIcon: "text-cn-accent",
    secureHeading: "text-cn-ink",
    secureBody: "text-cn-muted",
    submit: `${CN_BTN_PRIMARY} w-full`,
  },
};

// Roughly what fits in `max-h-60` before a reader is scrolling anyway.
const MAX_LINES_BEFORE_SCROLL = 8;

export default function PathwayCheckoutModal({
  isOpen,
  pathways = [],
  discountPercent = 0,
  discountNote = "",
  total,
  showLinePrices = true,
  isSubmitting = false,
  onClose,
  onConfirm,
  tone = "porcelain",
}) {
  const styles = TONES[tone] ?? TONES.porcelain;

  // One scroll surface only: lock the page behind the dialog so the body
  // scrollbar doesn't stack beside the overlay's.
  useEffect(() => {
    if (!isOpen) return undefined;
    const previous = document.body.style.overflow;
    document.body.style.overflow = "hidden";
    return () => {
      document.body.style.overflow = previous;
    };
  }, [isOpen]);

  // What the cards advertise. The server prices the purchase again before a
  // penny is charged (`backend/payments/quotes.py`), so a bundle discount, a
  // completion voucher or account credit can make the figure Stripe asks for
  // lower than this — never higher.
  const subtotal = pathways.reduce(
    (sum, pathway) => sum + (Number(pathway.base_price) || 0),
    0,
  );
  const appliedDiscount = Number(discountPercent) || 0;
  // The cart bar already shows the discounted figure. Use that same total
  // here so checkout cannot quote the sticker sum after a discount applied.
  const payable =
    total != null && total !== ""
      ? Number(total)
      : appliedDiscount > 0
        ? subtotal * (1 - appliedDiscount / 100)
        : subtotal;
  const courseCount = pathways.reduce(
    (sum, pathway) => sum + (Number(pathway.course_count) || 0),
    0,
  );
  const isBundle = pathways.length >= 2;
  // Past this many lines the list is capped and scrolls inside the box. It is
  // a count rather than a measurement because the alternative is reading the
  // rendered height back, and a cap that only ever applies to a list nobody
  // could read at a glance leaves the one-, two- and five-line carts the
  // other three callers open rendering exactly as they did.
  const isLongList = pathways.length > MAX_LINES_BEFORE_SCROLL;

  function handleSubmit(event) {
    event.preventDefault();
    onConfirm();
  }

  return (
    <AnimatePresence>
      {isOpen && (
        <div
          className={`fixed inset-0 z-[110] overflow-y-auto overscroll-contain backdrop-blur-xs [scrollbar-width:none] [-ms-overflow-style:none] [&::-webkit-scrollbar]:hidden ${styles.overlay}`}
          id="pathway-checkout-modal-layout"
        >
          {/* min-h-full + items-start keeps a tall card from clipping under
              the top of the viewport. Scroll stays on this overlay; the bar
              itself is hidden. */}
          <div className="flex min-h-full items-start justify-center p-4 py-10 sm:items-center">
            <motion.div
              initial={{ opacity: 0, y: 14, scale: 0.985 }}
              animate={{ opacity: 1, y: 0, scale: 1 }}
              exit={{ opacity: 0, y: 8, scale: 0.985 }}
              transition={{ duration: 0.2, ease: "easeOut" }}
              className={`relative my-auto w-full max-w-[460px] overflow-hidden border ${styles.panel}`}
            >
              <CloseButton
                onClick={onClose}
                className={styles.close}
                iconClassName="w-4 h-4"
              />

              <div className="grid gap-6 p-7">
                <div className="flex items-start gap-3.5">
                  <span
                    aria-hidden="true"
                    className={`grid h-11 w-11 flex-none place-items-center ${styles.badge}`}
                  >
                    <Route className="h-5 w-5" />
                  </span>
                  <div className="min-w-0 pt-0.5">
                    <p className={styles.eyebrow}>
                      {isBundle ? `${pathways.length} pathways` : "Pathway"}
                    </p>
                    <h3 className={`mt-1 ${styles.title}`}>
                      {isBundle
                        ? "Review your bundle"
                        : pathways[0]?.name || "Review your purchase"}
                    </h3>
                    {/* A single pathway can state its course count, because
                        that figure is the pathway's own. A bundle cannot:
                        `course_count` is per pathway and a course belongs to
                        as many pathways as list it, so adding them up counts
                        course *places* — Flagship's thirty-four pathways sum
                        to 620 over a catalog of 335 courses, and a payment
                        screen reading "Unlocks 620 courses" overstates what
                        is being bought by roughly two to one. The payload
                        carries no course ids, so there is nothing here to
                        de-duplicate against; what is true either way is that
                        every course inside those pathways opens. The same
                        rule is why `CurriculumBundleDetail` counts bands
                        rather than courses. */}
                    {isBundle ? (
                      <p className={`mt-1.5 text-[13px] ${styles.note}`}>
                        Unlocks every course in {pathways.length === 2 ? "both" : "all"}{" "}
                        {pathways.length} pathways, yours to keep.
                      </p>
                    ) : (
                      courseCount > 0 && (
                        <p className={`mt-1.5 text-[13px] ${styles.note}`}>
                          Unlocks {courseCount} course
                          {courseCount === 1 ? "" : "s"}, yours to keep.
                        </p>
                      )
                    )}
                  </div>
                </div>

                <div className={`grid gap-2.5 rounded-cn border p-4 ${styles.summary}`}>
                  {/* A long list scrolls inside the box rather than
                      lengthening the dialog. Flagship holds every published
                      pathway, so this is thirty-four names today and grows
                      with the catalog: left to run, it pushed the total and
                      the pay button a full screen below the fold, and
                      somebody confirming a $549 purchase had to scroll past
                      the whole catalog to find out what they were paying.

                      The fade is gated on the same count as the cap, not
                      painted always: over a two-line cart it would be a grey
                      wash across the last thing bought with nothing under it
                      to scroll to, which reads as a rendering fault rather
                      than as an edge. */}
                  <div className="relative">
                    <div
                      className={`-mr-2 grid gap-2.5 pr-2 ${
                        isLongList
                          ? "max-h-60 overflow-y-auto overscroll-contain pb-1"
                          : ""
                      }`}
                    >
                      {pathways.map((pathway) => (
                        <div
                          key={pathway.id}
                          className="flex items-start justify-between gap-4 text-[13px]"
                        >
                          <span className={`min-w-0 ${styles.lineLabel}`}>
                            {pathway.name}
                          </span>
                          {showLinePrices ? (
                            <span
                              className={`flex-none tabular-nums ${styles.linePrice}`}
                            >
                              {formatCoursePrice(pathway.base_price)}
                            </span>
                          ) : null}
                        </div>
                      ))}
                    </div>
                    {isLongList && (
                      <span
                        aria-hidden="true"
                        className={`pointer-events-none absolute inset-x-0 bottom-0 h-7 bg-linear-to-t to-transparent ${styles.listFade}`}
                      />
                    )}
                  </div>
                  {appliedDiscount > 0 && (
                    <div className="flex items-start justify-between gap-4 text-[13px]">
                      <span className={`min-w-0 ${styles.lineLabel}`}>Discount</span>
                      <span className={`flex-none tabular-nums ${styles.linePrice}`}>
                        -{appliedDiscount}%
                      </span>
                    </div>
                  )}
                  <div
                    className={`flex items-center justify-between gap-4 border-t pt-2.5 ${styles.rule}`}
                  >
                    <b className={`text-sm ${styles.totalLabel}`}>Total</b>
                    <b className={`text-cn-lg tabular-nums ${styles.totalPrice}`}>
                      {formatCoursePrice(payable)}
                    </b>
                  </div>
                  {discountNote ? (
                    <p className={`text-xs leading-snug ${styles.note}`}>{discountNote}</p>
                  ) : null}
                  {showLinePrices && isBundle && pathways.length <= 5 && (
                    <p className={`text-[12px] leading-relaxed ${styles.note}`}>
                      This cart keeps the pathway sticker prices and includes a Founding Advisor Review or a live Q&amp;A seat.
                    </p>
                  )}
                </div>

                <form onSubmit={handleSubmit} className="grid gap-3.5">
                  <div className={`flex items-start gap-2.5 rounded-cn border p-3.5 ${styles.secureBox}`}>
                    <Lock
                      aria-hidden="true"
                      className={`mt-0.5 h-4 w-4 flex-none ${styles.secureIcon}`}
                    />
                    <p className={`text-[12px] leading-relaxed ${styles.secureBody}`}>
                      <b className={`font-semibold ${styles.secureHeading}`}>
                        {CHECKOUT_SECURITY_HEADING}.
                      </b>{" "}
                      {CHECKOUT_SECURITY_NOTE}
                    </p>
                  </div>

                  <button
                    type="submit"
                    disabled={isSubmitting || pathways.length === 0}
                    className={styles.submit}
                  >
                    {isSubmitting ? (
                      <>
                        <ShieldCheck className="h-4 w-4" />
                        Opening secure payment…
                      </>
                    ) : (
                      <>
                        Pay {formatCoursePrice(payable)}
                        <ArrowRight className="h-4 w-4" />
                      </>
                    )}
                  </button>
                </form>
              </div>
            </motion.div>
          </div>
        </div>
      )}
    </AnimatePresence>
  );
}

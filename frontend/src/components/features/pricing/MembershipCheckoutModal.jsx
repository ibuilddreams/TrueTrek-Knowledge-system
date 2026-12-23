"use client";

import { useEffect, useState } from "react";
import { ExternalLink, Lock, ShieldCheck, ShoppingBag } from "lucide-react";
import { AnimatePresence, motion } from "motion/react";
import {
  CHECKOUT_REDIRECT_NOTE,
  CHECKOUT_SECURITY_HEADING,
  CHECKOUT_SECURITY_NOTE,
} from "@/constants/checkout";
import { formatCoursePrice } from "@/lib/store";
import CloseButton from "@/components/ui/CloseButton";
import { CN_BTN_PRIMARY } from "@/components/ui/cobaltStyles";

// Same checkout shell as PathwayCheckoutModal's cobalt tone, and the same
// change: the simulated card fields are gone, because the card is now typed on
// Stripe's own hosted page. The sponsor code stays — it is ours to validate,
// and it changes what Stripe is asked to charge.
const STYLES = {
  overlay: "bg-cn-ink/60",
  panel: "bg-white rounded-cn-lg border-cn-rule shadow-cn-3",
  close:
    "absolute top-4 right-4 z-10 rounded-full border border-cn-rule bg-white/90 p-2 text-cn-muted shadow-cn-1 transition-colors duration-150 hover:text-cn-ink",
  badge: "rounded-cn bg-cn-accent text-white",
  title: "text-cn-lg font-bold tracking-[-0.015em] text-cn-ink",
  eyebrow: "text-[13px] text-cn-muted",
  summary: "rounded-cn border border-cn-rule bg-cn-paper-2",
  lineLabel: "text-cn-muted truncate",
  linePrice: "font-semibold text-cn-ink shrink-0",
  totalRule: "border-cn-rule",
  totalLabel: "text-cn-ink",
  totalPrice: "font-semibold text-cn-accent",
  fieldLabel: "mb-1.5 block text-[13px] font-semibold text-cn-ink",
  field:
    "w-full px-3.5 py-2.5 bg-cn-paper-2 border border-cn-rule focus:border-cn-accent rounded-cn-sm text-xs text-cn-ink placeholder:text-cn-muted focus:outline-none focus:bg-white transition-colors duration-150",
  note: "text-cn-muted",
  secureBox: "rounded-cn border border-cn-rule bg-cn-paper-2",
  secureIcon: "text-cn-accent",
  secureHeading: "text-[13px] font-semibold text-cn-ink",
  secureBody: "text-[13px] leading-relaxed text-cn-muted",
  submit: `${CN_BTN_PRIMARY} w-full`,
};

export default function MembershipCheckoutModal({
  isOpen,
  plan,
  interval,
  price,
  isSubmitting = false,
  onClose,
  onConfirm,
}) {
  const [sponsorCode, setSponsorCode] = useState("");

  useEffect(() => {
    if (!isOpen) return undefined;
    const previous = document.body.style.overflow;
    document.body.style.overflow = "hidden";
    return () => {
      document.body.style.overflow = previous;
    };
  }, [isOpen]);

  function handleClose() {
    setSponsorCode("");
    onClose();
  }

  function handleSubmit(event) {
    event.preventDefault();
    onConfirm(sponsorCode.trim());
  }

  const periodLabel = interval === "YEARLY" ? "year" : "month";

  return (
    <AnimatePresence>
      {isOpen && plan && (
        <div
          className={`fixed inset-0 z-[110] overflow-y-auto overscroll-contain backdrop-blur-xs [scrollbar-width:none] [-ms-overflow-style:none] [&::-webkit-scrollbar]:hidden ${STYLES.overlay}`}
          id="membership-checkout-modal-layout"
        >
          <div className="flex min-h-full items-start justify-center p-6 py-10 sm:items-center">
            <motion.div
              initial={{ scale: 0.95, opacity: 0 }}
              animate={{ scale: 1, opacity: 1 }}
              exit={{ scale: 0.95, opacity: 0 }}
              className={`relative my-auto w-full max-w-md overflow-x-hidden border ${STYLES.panel}`}
            >
              <CloseButton
                onClick={handleClose}
                className={STYLES.close}
                iconClassName="w-4 h-4"
              />

              <div className="space-y-5 p-6">
                <div className="flex items-center gap-2.5">
                  <div
                    className={`flex h-9 w-9 shrink-0 items-center justify-center ${STYLES.badge}`}
                  >
                    <ShoppingBag className="h-4 w-4" />
                  </div>
                  <div>
                    <h3 className={STYLES.title}>Start {plan.name}</h3>
                    <p className={STYLES.eyebrow}>Secure payment by Stripe</p>
                  </div>
                </div>

                <div className={`space-y-2 p-3.5 ${STYLES.summary}`}>
                  <div className="flex items-center justify-between gap-3 text-xs">
                    <span className={STYLES.lineLabel}>{plan.name}</span>
                    <span className={STYLES.linePrice}>
                      {formatCoursePrice(price)} / {periodLabel}
                    </span>
                  </div>
                  <div
                    className={`flex items-center justify-between border-t pt-2 text-xs font-bold ${STYLES.totalRule}`}
                  >
                    <span className={STYLES.totalLabel}>Total</span>
                    <span className={STYLES.totalPrice}>{formatCoursePrice(price)}</span>
                  </div>
                </div>

                <form onSubmit={handleSubmit} className="space-y-3.5">
                  <div>
                    <label className={STYLES.fieldLabel} htmlFor="membership-sponsor-code">
                      Sponsor or co-pay code
                    </label>
                    <input
                      id="membership-sponsor-code"
                      className={STYLES.field}
                      placeholder="Optional"
                      value={sponsorCode}
                      onChange={(event) => setSponsorCode(event.target.value)}
                      autoComplete="off"
                      disabled={isSubmitting}
                    />
                    <p className={`mt-1 text-[11px] ${STYLES.note}`}>
                      A valid code lowers what you&apos;re charged before you reach
                      Stripe.
                    </p>
                  </div>

                  <div className={`flex items-start gap-2.5 p-3.5 ${STYLES.secureBox}`}>
                    <Lock
                      aria-hidden="true"
                      className={`mt-0.5 h-4 w-4 shrink-0 ${STYLES.secureIcon}`}
                    />
                    <div>
                      <p className={STYLES.secureHeading}>{CHECKOUT_SECURITY_HEADING}</p>
                      <p className={`mt-1 ${STYLES.secureBody}`}>{CHECKOUT_SECURITY_NOTE}</p>
                    </div>
                  </div>

                  <button type="submit" disabled={isSubmitting} className={STYLES.submit}>
                    {isSubmitting ? (
                      <>
                        <ShieldCheck className="h-4 w-4" />
                        Opening secure payment…
                      </>
                    ) : (
                      <>
                        <ExternalLink className="h-4 w-4" />
                        Continue to payment
                      </>
                    )}
                  </button>

                  <p className={`text-center text-[10px] ${STYLES.note}`}>
                    {CHECKOUT_REDIRECT_NOTE}
                  </p>
                </form>
              </div>
            </motion.div>
          </div>
        </div>
      )}
    </AnimatePresence>
  );
}

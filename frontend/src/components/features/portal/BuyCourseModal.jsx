"use client";

import { useEffect, useState } from "react";
import { ExternalLink, Lock, ShieldCheck, X } from "lucide-react";
import { AnimatePresence, motion } from "motion/react";
import {
  CHECKOUT_REDIRECT_NOTE,
  CHECKOUT_SECURITY_HEADING,
  CHECKOUT_SECURITY_NOTE,
} from "@/constants/checkout";
import { formatCoursePrice } from "@/lib/store";
import { getApiErrorMessage } from "@/lib/apiErrors";
import { toastError } from "@/lib/toast";
import { checkReferralCode } from "@/services/marketingService";

// The portal's "Buy course" dialog: the course and its price, a total, and one
// button that hands the browser to Stripe.
//
// The design draws a "payment method" select here and it is deliberately gone.
// It had one entry, "Visa ending 4242 (test)", which was honest while the
// checkout was a simulation and would be a fiction now — this app stores no
// card and has no saved methods to offer. Picking a card is a step Stripe's
// own page owns.

export default function BuyCourseModal({
  isOpen,
  course,
  isSubmitting = false,
  onClose,
  onConfirm,
  referralPassAvailable = false,
  referralPassAmount = "20",
}) {
  const [referralCode, setReferralCode] = useState("");
  const [referralState, setReferralState] = useState("idle");
  const [discountAmount, setDiscountAmount] = useState(0);

  useEffect(() => {
    if (isOpen) {
      setReferralCode("");
      setReferralState(referralPassAvailable ? "valid" : "idle");
      setDiscountAmount(
        referralPassAvailable
          ? Math.min(Number(referralPassAmount) || 0, Number(course?.amount) || 0)
          : 0,
      );
    }
  }, [isOpen, referralPassAvailable, referralPassAmount, course?.amount]);

  // Escape closes it, unless a purchase is already in flight — cancelling
  // mid-request would leave the student unsure whether they had bought it.
  useEffect(() => {
    if (!isOpen) return undefined;
    const onKeyDown = (event) => {
      if (event.key === "Escape" && !isSubmitting) onClose();
    };
    window.addEventListener("keydown", onKeyDown);
    return () => window.removeEventListener("keydown", onKeyDown);
  }, [isOpen, isSubmitting, onClose]);

  useEffect(() => {
    if (!isOpen || !course?.id) return undefined;
    const code = referralCode.trim();
    if (!code) {
      if (referralPassAvailable) {
        setReferralState("valid");
        setDiscountAmount(
          Math.min(Number(referralPassAmount) || 0, Number(course.amount) || 0),
        );
      } else {
        setReferralState("idle");
        setDiscountAmount(0);
      }
      return undefined;
    }

    setReferralState("checking");
    const timer = window.setTimeout(async () => {
      try {
        const response = await checkReferralCode({
          code,
          course_id: course.id,
        });
        const discount = Number(response?.data?.discount_amount || 0);
        setDiscountAmount(discount);
        setReferralState("valid");
      } catch (error) {
        setDiscountAmount(0);
        setReferralState("invalid");
        toastError(getApiErrorMessage(error, "That referral code is not valid."));
      }
    }, 400);

    return () => window.clearTimeout(timer);
  }, [isOpen, course?.id, course?.amount, referralCode, referralPassAvailable, referralPassAmount]);

  const courseAmount = Number(course?.amount) || 0;
  const payable = Math.max(courseAmount - discountAmount, 0);
  const price = formatCoursePrice(payable);
  const originalPrice = formatCoursePrice(courseAmount);
  const codeReady = referralState !== "checking";

  return (
    <AnimatePresence>
      {isOpen && course && (
        <motion.div
          initial={{ opacity: 0 }}
          animate={{ opacity: 1 }}
          exit={{ opacity: 0 }}
          transition={{ duration: 0.18 }}
          role="dialog"
          aria-modal="true"
          aria-label="Buy course"
          onClick={isSubmitting ? undefined : onClose}
          className="fixed inset-0 z-[120] flex items-center justify-center overflow-y-auto bg-cn-ink/60 p-4 backdrop-blur-xs"
        >
          <motion.div
            initial={{ opacity: 0, y: 12, scale: 0.98 }}
            animate={{ opacity: 1, y: 0, scale: 1 }}
            exit={{ opacity: 0, y: 8, scale: 0.98 }}
            transition={{ duration: 0.18, ease: "easeOut" }}
            onClick={(event) => event.stopPropagation()}
            className="relative my-auto w-full max-w-[560px] overflow-hidden rounded-cn-lg bg-white shadow-cn-3"
          >
            <div className="grid gap-5 p-8">
              <div className="flex items-start justify-between gap-4">
                <h2 className="text-cn-2xl leading-[1.04] font-extrabold tracking-[-0.03em] text-cn-ink">
                  Buy course
                </h2>
                <button
                  type="button"
                  onClick={onClose}
                  disabled={isSubmitting}
                  aria-label="Close"
                  className="grid h-9 w-9 flex-none place-items-center rounded-cn-sm bg-cn-paper-2 text-cn-ink-2 transition-colors duration-150 hover:bg-cn-paper-3 hover:text-cn-ink disabled:opacity-50"
                >
                  <X className="h-4 w-4" />
                </button>
              </div>

              <div className="flex items-center justify-between gap-4 rounded-cn bg-cn-paper-2 p-4">
                <span className="min-w-0">
                  <b className="block truncate text-cn-ink">{course.title}</b>
                  {course.code && (
                    <small className="block text-cn-sm text-cn-muted">
                      {course.code}
                    </small>
                  )}
                </span>
                <b className="flex-none tabular-nums text-cn-ink">
                  {discountAmount > 0 ? price : originalPrice}
                </b>
              </div>

              {discountAmount > 0 && (
                <div className="flex items-center justify-between gap-4 text-cn-sm">
                  <span className="text-cn-ink-2">Referral discount</span>
                  <span className="font-semibold tabular-nums text-cn-ink">
                    -{formatCoursePrice(discountAmount)}
                  </span>
                </div>
              )}

              <div className="flex items-center justify-between gap-4 border-t border-cn-rule pt-5">
                <b className="text-cn-ink">Total</b>
                <b className="text-cn-xl font-extrabold tracking-[-0.02em] tabular-nums text-cn-ink">
                  {price}
                </b>
              </div>

              <div className="grid gap-1">
                <label
                  htmlFor="buy-course-referral"
                  className="text-cn-sm font-semibold text-cn-ink"
                >
                  Referral code
                </label>
                <input
                  id="buy-course-referral"
                  value={referralCode}
                  onChange={(event) => setReferralCode(event.target.value)}
                  placeholder={`Optional — $${Number(referralPassAmount).toFixed(0)} off`}
                  disabled={isSubmitting}
                  className="h-[50px] w-full rounded-cn-sm border border-cn-muted bg-white px-4 text-cn-ink"
                />
                {referralState === "checking" && (
                  <p className="text-cn-sm text-cn-muted">Checking referral code...</p>
                )}
                {referralState === "valid" && (referralCode.trim() || referralPassAvailable) && (
                  <p className="text-cn-sm font-semibold text-cn-ok">
                    Referral code is valid. ${Number(discountAmount).toFixed(0)} off.
                  </p>
                )}
              </div>

              <div className="flex items-start gap-2 rounded-cn border border-cn-rule bg-cn-paper-2 p-3">
                <Lock aria-hidden="true" className="mt-0.5 h-4 w-4 flex-none text-cn-accent" />
                <span>
                  <b className="block text-cn-sm text-cn-ink">
                    {CHECKOUT_SECURITY_HEADING}
                  </b>
                  <span className="mt-1 block text-cn-sm leading-relaxed text-cn-ink-2">
                    {CHECKOUT_SECURITY_NOTE}
                  </span>
                </span>
              </div>

              <p className="text-cn-sm text-cn-muted">{CHECKOUT_REDIRECT_NOTE}</p>
            </div>

            <div className="flex justify-end gap-3 border-t border-cn-rule bg-cn-paper-2 px-8 py-5">
              <button
                type="button"
                onClick={onClose}
                disabled={isSubmitting}
                className="inline-flex h-11 items-center justify-center rounded-cn-sm border border-cn-rule-strong bg-white px-5 text-cn-sm font-semibold text-cn-ink transition-colors duration-150 hover:border-cn-ink disabled:opacity-60"
              >
                Cancel
              </button>
              <button
                type="button"
                onClick={() =>
                  onConfirm(
                    course,
                    referralState === "valid" ? referralCode.trim() : "",
                  )
                }
                disabled={isSubmitting || !codeReady}
                className="inline-flex h-11 items-center justify-center rounded-cn-sm bg-cn-accent px-5 text-cn-sm font-semibold text-white transition-[background-color,transform] duration-150 ease-cn-out enabled:hover:-translate-y-px enabled:hover:bg-cn-accent-2 disabled:opacity-70"
              >
                {isSubmitting ? (
                  <>
                    <ShieldCheck className="mr-2 h-4 w-4" />
                    Opening secure payment…
                  </>
                ) : (
                  <>
                    <ExternalLink className="mr-2 h-4 w-4" />
                    {`Pay ${price}`}
                  </>
                )}
              </button>
            </div>
          </motion.div>
        </motion.div>
      )}
    </AnimatePresence>
  );
}

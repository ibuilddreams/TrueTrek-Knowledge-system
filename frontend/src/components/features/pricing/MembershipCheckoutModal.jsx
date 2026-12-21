"use client";

import { useEffect, useState } from "react";
import { CreditCard, Lock, ShieldCheck } from "lucide-react";
import { AnimatePresence, motion } from "motion/react";
import {
  CHECKOUT_SECURITY_HEADING,
  CHECKOUT_SECURITY_NOTE,
} from "@/constants/checkout";
import { formatCoursePrice } from "@/lib/store";
import CloseButton from "@/components/ui/CloseButton";
import { CN_BTN_PRIMARY } from "@/components/ui/cobaltStyles";

function formatCardNumber(value) {
  const digits = value.replace(/\D/g, "").slice(0, 19);
  return digits.replace(/(.{4})/g, "$1 ").trim();
}

function formatExpiry(value) {
  const digits = value.replace(/\D/g, "").slice(0, 4);
  if (digits.length <= 2) return digits;
  return `${digits.slice(0, 2)}/${digits.slice(2)}`;
}

// Same checkout shell as PathwayCheckoutModal's cobalt tone: overlay scrolls,
// the scrollbar itself stays hidden, and the card stays `max-w-md`.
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

function Field({ label, ...inputProps }) {
  return (
    <div>
      <label className={STYLES.fieldLabel}>{label}</label>
      <input {...inputProps} className={STYLES.field} />
    </div>
  );
}

export default function MembershipCheckoutModal({
  isOpen,
  plan,
  interval,
  price,
  isSubmitting = false,
  onClose,
  onConfirm,
}) {
  const [form, setForm] = useState({
    cardholderName: "",
    cardNumber: "",
    expiry: "",
    cvv: "",
  });
  const [sponsorCode, setSponsorCode] = useState("");

  useEffect(() => {
    if (!isOpen) return undefined;
    const previous = document.body.style.overflow;
    document.body.style.overflow = "hidden";
    return () => {
      document.body.style.overflow = previous;
    };
  }, [isOpen]);

  function updateField(field, transform) {
    return (event) => {
      const value = transform ? transform(event.target.value) : event.target.value;
      setForm((prev) => ({ ...prev, [field]: value }));
    };
  }

  function handleClose() {
    setForm({ cardholderName: "", cardNumber: "", expiry: "", cvv: "" });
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
                    <CreditCard className="h-4 w-4" />
                  </div>
                  <div>
                    <h3 className={STYLES.title}>Start {plan.name}</h3>
                    <p className={STYLES.eyebrow}>Simulated payment — no real charge</p>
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
                  <Field
                    label="Sponsor or co-pay code"
                    placeholder="Optional"
                    value={sponsorCode}
                    onChange={(event) => setSponsorCode(event.target.value)}
                    autoComplete="off"
                  />
                  <Field
                    label="Cardholder name"
                    placeholder="Jane Doe"
                    value={form.cardholderName}
                    onChange={updateField("cardholderName")}
                    autoComplete="off"
                  />
                  <Field
                    label="Card number"
                    placeholder="4242 4242 4242 4242"
                    inputMode="numeric"
                    value={form.cardNumber}
                    onChange={updateField("cardNumber", formatCardNumber)}
                    autoComplete="off"
                  />
                  <div className="grid grid-cols-2 gap-3.5">
                    <Field
                      label="Expiry date"
                      placeholder="MM/YY"
                      inputMode="numeric"
                      value={form.expiry}
                      onChange={updateField("expiry", formatExpiry)}
                      autoComplete="off"
                    />
                    <Field
                      label="CVV"
                      placeholder="123"
                      inputMode="numeric"
                      type="password"
                      value={form.cvv}
                      onChange={updateField("cvv", (v) => v.replace(/\D/g, "").slice(0, 4))}
                      autoComplete="off"
                    />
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

                  <p className={`flex items-center gap-1.5 text-[10px] ${STYLES.note}`}>
                    This is a demo checkout — no real charge is made.
                  </p>

                  <button
                    type="submit"
                    disabled={isSubmitting}
                    className={STYLES.submit}
                  >
                    <ShieldCheck className="h-4 w-4" />
                    {isSubmitting ? "Processing..." : "Confirm Payment"}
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

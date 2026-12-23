"use client";

import { useQueries, useQuery, useQueryClient } from "@tanstack/react-query";
import { ArrowLeft, ExternalLink, Lock, ShieldCheck, ShoppingBag } from "lucide-react";
import {
  getBundleRules,
  getPublicPathwayById,
} from "@/services/pathwaysService";
import { PAYMENT_KINDS } from "@/services/paymentsService";
import { useStripeCheckout } from "@/hooks/useStripeCheckout";
import {
  CHECKOUT_REDIRECT_NOTE,
  CHECKOUT_SECURITY_HEADING,
  CHECKOUT_SECURITY_NOTE,
} from "@/constants/checkout";
import { formatCoursePrice } from "@/lib/store";
import { bundleDiscountLimitNote, maxBundleDiscountCount } from "@/lib/bundleDiscount";
import Loader from "@/components/ui/Loader";
import { CN_BTN_PRIMARY, CN_BTN_SECONDARY } from "@/components/ui/cobaltStyles";

// The last step of the onboarding wizard, and the last screen before Stripe.
//
// The simulated card form that stood here is gone: the card is typed on
// Stripe's own hosted page now, so collecting one here would be a field this
// app has no business rendering. What is left is the order summary and a
// button that hands the browser over.
//
// Paying therefore *leaves* the wizard, and /checkout/complete is the
// "you're in" screen on the way back — it says the same things `LmsAccessStep`
// says and sends the student to the same portal. That step is still reached
// when there is nothing to pay (a completion voucher, enough account credit),
// which is what `onAlreadySettled` below is for.

export default function PathwayCheckoutStep({ selectedPathwayIds, onBack, onComplete }) {
  const queryClient = useQueryClient();

  const pathwayQueries = useQueries({
    queries: selectedPathwayIds.map((id) => ({
      queryKey: ["onboarding-pathway-preview", id],
      queryFn: async () => {
        const response = await getPublicPathwayById(id);
        return response?.data;
      },
    })),
  });

  const pathways = pathwayQueries.map((query) => query.data).filter(Boolean);
  const isLoadingPathways = pathwayQueries.some((query) => query.isLoading);

  // Bundle rules only matter once 2+ pathways are selected. The authoritative
  // figure is the one the server quotes when the checkout is opened
  // (`backend/payments/quotes.py`), so this is an estimate only — and it can
  // only ever be higher than what Stripe asks for, never lower.
  const { data: bundleRules = [] } = useQuery({
    queryKey: ["onboarding-bundle-rules"],
    queryFn: async () => {
      const response = await getBundleRules();
      return response?.data || [];
    },
    enabled: selectedPathwayIds.length >= 2,
  });

  const subtotal = pathways.reduce((sum, pathway) => sum + (Number(pathway.base_price) || 0), 0);
  const matchingRule = bundleRules.find(
    (rule) => rule.pathway_count === selectedPathwayIds.length
  );
  const discountPercent = matchingRule?.discount_percent || 0;
  const estimatedTotal = discountPercent > 0 ? subtotal * (1 - discountPercent / 100) : subtotal;
  const discountLimitNote = bundleDiscountLimitNote(
    selectedPathwayIds.length,
    maxBundleDiscountCount(bundleRules),
  );

  const checkout = useStripeCheckout({
    fallbackMessage: "Checkout failed. Please try again.",
    // Nothing to pay: the server already granted the pathways, so the wizard
    // finishes here rather than bouncing through the return page.
    onAlreadySettled: async () => {
      // Re-fetch (not just invalidate-in-background) before advancing —
      // LmsAccessStep's "Enter My Portal" button navigates to the portal
      // right after this step, and the portal's useNeedsOnboarding guard
      // reads this same cache key synchronously on mount. Without awaiting a
      // real refetch here first, that guard can still see the stale
      // pre-checkout "zero pathways" result and bounce the student straight
      // back into the onboarding wizard.
      await queryClient.invalidateQueries({ queryKey: ["my-pathways-onboarding-check"] });
      queryClient.invalidateQueries({ queryKey: ["my-pathways"] });
      onComplete(null);
    },
  });

  function handleSubmit(event) {
    event.preventDefault();
    checkout.start({
      kind: PAYMENT_KINDS.PATHWAY,
      pathway_ids: selectedPathwayIds,
    });
  }

  if (isLoadingPathways) {
    return (
      <div className="flex min-h-[320px] items-center justify-center" aria-busy="true">
        <Loader fullScreen={false} tone="cobalt" label="Preparing checkout..." />
      </div>
    );
  }

  return (
    <>
      <div className="flex items-start gap-3">
        <span
          aria-hidden="true"
          className="grid h-10 w-10 flex-none place-items-center rounded-cn bg-cn-accent text-white"
        >
          <ShoppingBag className="h-[18px] w-[18px]" />
        </span>
        <div>
          <h2 className="text-cn-2xl leading-[1.04] font-extrabold tracking-[-0.035em] text-cn-ink">
            Checkout.
          </h2>
          <p className="mt-2 text-cn-ink-2">
            Secure payment by Stripe. You&apos;ll finish on Stripe&apos;s own page.
          </p>
        </div>
      </div>

      <div className="grid gap-2 rounded-cn border border-cn-rule bg-cn-paper-2 p-4 text-cn-sm">
        {pathways.map((pathway) => (
          <div key={pathway.id} className="flex items-baseline justify-between gap-3">
            <span className="truncate text-cn-ink-2">{pathway.name}</span>
            <span className="shrink-0 font-semibold tabular-nums text-cn-ink">
              {formatCoursePrice(pathway.base_price)}
            </span>
          </div>
        ))}

        {discountPercent > 0 && (
          <div className="flex items-baseline justify-between gap-3 text-cn-ok">
            <span>Bundle discount ({selectedPathwayIds.length} pathways)</span>
            <span className="font-semibold tabular-nums">-{discountPercent}%</span>
          </div>
        )}

        <div className="flex items-baseline justify-between gap-3 border-t border-cn-rule pt-2 font-semibold">
          <span className="text-cn-ink">Estimated total</span>
          <span className="tabular-nums text-cn-accent">
            {formatCoursePrice(estimatedTotal)}
          </span>
        </div>

        {discountLimitNote ? (
          <p className="text-cn-xs text-cn-ink-2">{discountLimitNote}</p>
        ) : null}

        <p className="text-cn-xs text-cn-muted">
          An estimate — the exact figure is shown on the payment page.
        </p>
      </div>

      <form onSubmit={handleSubmit} className="grid gap-6">
        <div className="flex items-start gap-3 rounded-cn border border-cn-rule bg-cn-paper-2 p-4">
          <Lock aria-hidden="true" className="mt-0.5 h-4 w-4 shrink-0 text-cn-accent" />
          <div>
            <p className="text-cn-sm font-semibold text-cn-ink">
              {CHECKOUT_SECURITY_HEADING}
            </p>
            <p className="mt-1 text-cn-sm leading-relaxed text-cn-ink-2">
              {CHECKOUT_SECURITY_NOTE}
            </p>
          </div>
        </div>

        <div className="flex items-center gap-3">
          <button
            type="button"
            onClick={onBack}
            disabled={checkout.isSubmitting}
            className={CN_BTN_SECONDARY}
          >
            <ArrowLeft className="h-[18px] w-[18px]" />
            Back
          </button>
          <button
            type="submit"
            disabled={checkout.isSubmitting}
            className={`${CN_BTN_PRIMARY} flex-1`}
          >
            {checkout.isSubmitting ? (
              <>
                <ShieldCheck className="h-[18px] w-[18px]" />
                Opening secure payment...
              </>
            ) : (
              <>
                <ExternalLink className="h-[18px] w-[18px]" />
                Continue to payment
              </>
            )}
          </button>
        </div>

        <p className="text-center text-cn-sm text-cn-muted">{CHECKOUT_REDIRECT_NOTE}</p>
      </form>
    </>
  );
}

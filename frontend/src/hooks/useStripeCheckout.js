"use client";

import { useMutation } from "@tanstack/react-query";
import { startCheckout } from "@/services/paymentsService";
import { getApiErrorMessage } from "@/lib/apiErrors";
import { toastError } from "@/lib/toast";

/**
 * One hook behind every Buy button in the product.
 *
 * Every checkout surface — the pathway pages, the custom builder, the
 * onboarding step, the portal's course and pathway pickers, the pricing
 * page's plans and the Store's bag — does the same two things: ask the server
 * to open a Stripe Checkout Session, then hand the browser to Stripe. So they
 * share this rather than each owning a mutation that drifts.
 *
 * **The buyer is sent to Stripe's own hosted page.** The card is typed on
 * checkout.stripe.com, so no card field exists anywhere in this app and there
 * is nothing to validate or store. An embedded version — Stripe's form in an
 * iframe inside a dialog of ours — was built and rejected: the hosted page is
 * the better screen, and its summary-beside-form layout cannot be had inside
 * a modal.
 *
 * Three details are load-bearing.
 *
 * **`isSubmitting` is never reset on success.** Opening a session is a round
 * trip and the redirect that follows is not instant; a button that springs
 * back to "Pay" in between is a button somebody presses again, which is a
 * second payment.
 *
 * **Nothing is invalidated here, because nothing was granted.** The purchase
 * completes on `/checkout/complete`, a fresh page load that rebuilds the
 * caches anyway.
 *
 * **A checkout with nothing to pay never reaches Stripe.** A 100% voucher, a
 * referral pass or enough account credit settles server-side, and the
 * `redirect_url` is our own return page instead — asking somebody who owes
 * nothing for a card would be absurd.
 */
export function useStripeCheckout({
  onError,
  fallbackMessage,
  onAlreadySettled,
  onStarted,
} = {}) {
  const mutation = useMutation({
    mutationFn: (payload) => startCheckout(payload),
    onSuccess: (response) => {
      const checkout = response?.data;

      if (checkout?.already_settled && onAlreadySettled) {
        onAlreadySettled(checkout);
        return;
      }

      if (!checkout?.redirect_url) {
        toastError("We could not open the payment page. Please try again.");
        mutation.reset();
        return;
      }

      // Lets the surface that started this close its own review dialog
      // before the page goes, so the redirect is not animating over a modal.
      onStarted?.(checkout);
      window.location.assign(checkout.redirect_url);
      // Deliberately no `mutation.reset()`: the button stays spent until the
      // browser leaves.
    },
    onError: (error) => {
      const message = getApiErrorMessage(
        error,
        fallbackMessage || "Checkout could not be started. Please try again.",
      );
      if (onError) onError(message);
      else toastError(message);
    },
  });

  return {
    start: mutation.mutate,
    startAsync: mutation.mutateAsync,
    isSubmitting: mutation.isPending,
    error: mutation.error,
    reset: mutation.reset,
  };
}

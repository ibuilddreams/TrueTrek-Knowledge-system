"use client";

import { useState } from "react";
import { useQuery } from "@tanstack/react-query";
import { useAuth } from "@/hooks/useAuth";
import { getPortalRouteForRole, ROUTES } from "@/constants/routes";
import { getMyPathways } from "@/services/pathwaysService";
import { PAYMENT_KINDS } from "@/services/paymentsService";
import { useStripeCheckout } from "@/hooks/useStripeCheckout";
import { getMyMarketing } from "@/services/marketingService";

// One source of truth for "what can this viewer do with this pathway", shared
// by the hero CTA and the sticky bar so the two can never disagree. Reuses the
// store's checkout call, and keeps purchasing student-only exactly as
// PathwaysStore does.
export function usePathwayPurchase(pathway) {
  const { status, isAuthenticated, isStudent, role } = useAuth();
  const [isCheckoutOpen, setIsCheckoutOpen] = useState(false);
  const [isSignInOpen, setIsSignInOpen] = useState(false);
  // What the guest was reaching for, which is all the prompt needs to word
  // itself. Only "select" reaches it now — a withheld price links to /pricing
  // rather than opening this prompt. Held separately from the open flag, and
  // kept after closing, so the copy doesn't change mid fade-out.
  const [signInIntent, setSignInIntent] = useState("select");

  const isAuthResolved = status !== "idle" && status !== "loading";

  const myPathwaysQuery = useQuery({
    queryKey: ["my-pathways"],
    queryFn: async () => (await getMyPathways())?.data || [],
    enabled: isAuthenticated && isStudent,
  });

  const isOwned = (myPathwaysQuery.data || []).some(
    (enrollment) => enrollment.pathway?.id === pathway.id,
  );
  const marketingQuery = useQuery({
    queryKey: ["my-marketing"],
    queryFn: async () => (await getMyMarketing())?.data || null,
    enabled: isAuthenticated && isStudent && Boolean(pathway?.id),
  });
  const matchingVoucher = (marketingQuery.data?.vouchers || []).find(
    (voucher) => voucher.target_pathway_id === pathway?.id,
  );

  // Payment comes first now: this opens a Stripe Checkout Session and hands
  // the browser over. Nothing is unlocked here, so the toasts and cache
  // invalidations that used to live in `onSuccess` have moved to
  // /checkout/complete, which is a fresh page load and rebuilds them anyway.
  const checkout = useStripeCheckout({
    fallbackMessage: "Checkout failed. Please try again.",
    // Close the review dialog as Stripe's opens, so the two are never
    // stacked on each other.
    onStarted: () => setIsCheckoutOpen(false),
  });

  let mode = "buy";
  if (!isAuthResolved || (isAuthenticated && isStudent && myPathwaysQuery.isLoading)) {
    mode = "loading";
  } else if (isAuthenticated && !isStudent) {
    mode = "staff";
  } else if (isOwned) {
    mode = "owned";
  } else if (!isAuthenticated) {
    mode = "guest";
  }

  const COPY = {
    loading: { label: "Loading…", note: null },
    staff: { label: "Open your portal", note: "Pathways are purchasable from student accounts." },
    owned: { label: "Start learning", note: "You already own this pathway." },
    guest: { label: "Sign in to enroll", note: "Student accounts can enroll in this pathway." },
    buy: { label: "Enroll in this pathway", note: "One payment unlocks every course below." },
  };

  // Where a CTA should link, when the action is a navigation rather than a
  // checkout. `null` means the CTA runs `act()` instead.
  const href =
    mode === "staff"
      ? getPortalRouteForRole(role)
      : mode === "owned"
        ? `${ROUTES.STUDENT_PORTAL}/courses`
        : null;

  function act() {
    // Guests get the sign-in prompt rather than an abrupt redirect; it carries
    // `?next=` so they return to this pathway once signed in.
    if (mode === "guest") {
      setSignInIntent("select");
      setIsSignInOpen(true);
      return;
    }
    if (mode === "buy") setIsCheckoutOpen(true);
  }

  return {
    mode,
    isOwned,
    href,
    act,
    label: COPY[mode].label,
    note: COPY[mode].note,
    isDisabled: mode === "loading",
    // The bundle price is withheld from guests; where it would be, the card
    // links to /pricing instead (which publishes every bundle's figure). Read
    // off the session rather than `mode`, which also waits on the ownership
    // lookup — that decides the CTA, but a price only needs to know who is
    // looking.
    canSeePrice: isAuthResolved && isAuthenticated,
    isPriceResolved: isAuthResolved,
    signInIntent,
    isSignInOpen,
    closeSignIn: () => setIsSignInOpen(false),
    isCheckoutOpen,
    closeCheckout: () => setIsCheckoutOpen(false),
    confirmCheckout: () =>
      checkout.start({
        kind: PAYMENT_KINDS.PATHWAY,
        pathway_ids: [pathway.id],
        ...(matchingVoucher?.code ? { voucher_code: matchingVoucher.code } : {}),
      }),
    isSubmitting: checkout.isSubmitting,
    discountPercent: matchingVoucher ? Number(matchingVoucher.discount_percent) || 0 : 0,
  };
}

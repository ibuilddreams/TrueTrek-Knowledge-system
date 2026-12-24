"use client";

import { useState } from "react";
import { useQuery } from "@tanstack/react-query";
import { useAuth } from "@/hooks/useAuth";
import { getPortalRouteForRole, ROUTES } from "@/constants/routes";
import { getMyPathways } from "@/services/pathwaysService";
import { PAYMENT_KINDS } from "@/services/paymentsService";
import { useStripeCheckout } from "@/hooks/useStripeCheckout";

// Same states as `usePathwayPurchase`, for a Core, Pro or Flagship bundle.
// The browser sends the bundle id; the server names the pathways and the
// price. Ownership is every pathway this card currently lists.
export function usePricingBundlePurchase(bundle, pathways = []) {
  const { status, isAuthenticated, isStudent, role } = useAuth();
  const [isCheckoutOpen, setIsCheckoutOpen] = useState(false);
  const [isSignInOpen, setIsSignInOpen] = useState(false);
  const [signInIntent, setSignInIntent] = useState("select");

  const isAuthResolved = status !== "idle" && status !== "loading";
  const includedIds = (pathways || []).map((pathway) => pathway.id);

  const myPathwaysQuery = useQuery({
    queryKey: ["my-pathways"],
    queryFn: async () => (await getMyPathways())?.data || [],
    enabled: isAuthenticated && isStudent,
  });

  const ownedIds = new Set(
    (myPathwaysQuery.data || []).map((enrollment) => enrollment.pathway?.id),
  );
  const isOwned =
    includedIds.length > 0 && includedIds.every((id) => ownedIds.has(id));

  const checkout = useStripeCheckout({
    fallbackMessage: "Checkout failed. Please try again.",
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
  } else if (includedIds.length === 0) {
    mode = "loading";
  }

  const COPY = {
    loading: { label: "Loading…" },
    staff: { label: "Open your portal" },
    owned: { label: "Start learning" },
    guest: { label: "Sign in to enroll" },
    buy: { label: "Enroll in this bundle" },
  };

  const href =
    mode === "staff"
      ? getPortalRouteForRole(role)
      : mode === "owned"
        ? `${ROUTES.STUDENT_PORTAL}/courses`
        : null;

  function act() {
    if (mode === "guest") {
      setSignInIntent("select");
      setIsSignInOpen(true);
      return;
    }
    if (mode === "buy") setIsCheckoutOpen(true);
  }

  return {
    mode,
    href,
    act,
    label: COPY[mode].label,
    isDisabled: mode === "loading",
    signInIntent,
    isSignInOpen,
    closeSignIn: () => setIsSignInOpen(false),
    isCheckoutOpen,
    closeCheckout: () => setIsCheckoutOpen(false),
    confirmCheckout: () =>
      checkout.start({
        kind: PAYMENT_KINDS.PATHWAY,
        bundle: bundle.id,
      }),
    isSubmitting: checkout.isSubmitting,
  };
}

"use client";

import { useEffect, useState } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { useAuth } from "@/hooks/useAuth";
import { useStudentApprovalState } from "@/hooks/useStudentApprovalState";
import { getPortalRouteForRole, ROUTES } from "@/constants/routes";
import {
  APPLICATION_STATUS,
  EDITABLE_STATUSES,
} from "@/constants/studentOnboarding";
import {
  cancelMembership,
  getMyMembership,
  pauseMembership,
  resumeMembership,
} from "@/services/membershipsService";
import { PAYMENT_KINDS } from "@/services/paymentsService";
import { useStripeCheckout } from "@/hooks/useStripeCheckout";
import { getApiErrorMessage } from "@/lib/apiErrors";
import { toastError, toastSuccess } from "@/lib/toast";
import { BILLING_INTERVALS, planPrice } from "@/data/pricingPlans";

export function useMyMembership() {
  const { status, isAuthenticated, isStudent } = useAuth();
  const isAuthResolved = status !== "idle" && status !== "loading";

  return useQuery({
    queryKey: ["my-membership"],
    queryFn: async () => (await getMyMembership())?.data || null,
    enabled: isAuthResolved && isAuthenticated && isStudent,
  });
}

export function useMembershipPurchase(plan, interval = BILLING_INTERVALS.MONTHLY) {
  const queryClient = useQueryClient();
  const { status, isAuthenticated, isStudent, role } = useAuth();
  const membershipQuery = useMyMembership();
  const isAuthResolved = status !== "idle" && status !== "loading";
  // Same door as pathway checkout: an unapproved applicant must not be walked
  // up to a payment screen the server will refuse.
  const approval = useStudentApprovalState({
    enabled: isAuthResolved && isAuthenticated && isStudent,
  });
  const [isCheckoutOpen, setIsCheckoutOpen] = useState(false);
  const [isSignInOpen, setIsSignInOpen] = useState(false);
  // Auth and approval live in the browser session, so the first paint has to
  // match the server's unresolved state or the plan CTA hydrates as a
  // different control (button vs link, Sign in vs Complete application).
  const [hasMounted, setHasMounted] = useState(false);
  useEffect(() => {
    setHasMounted(true);
  }, []);

  const membership = membershipQuery.data;
  const isCurrentPlan =
    Boolean(membership?.is_current) && membership?.plan === plan.plan;
  const price = planPrice(plan, interval);
  const applicationBlocksCheckout =
    isAuthenticated &&
    isStudent &&
    approval.requiresOnboarding &&
    !approval.isApproved;

  // Payment comes first now: this opens a Stripe Checkout Session and hands
  // the browser to Stripe. The membership period is granted only once the
  // money has arrived, so the toast and the cache invalidations that used to
  // follow belong to /checkout/complete — a fresh page load, which rebuilds
  // them anyway. Pause, resume and cancel are untouched: none of the three
  // takes money.
  const checkout = useStripeCheckout({
    fallbackMessage: "Checkout failed. Please try again.",
    // Close the plan's review dialog as Stripe's opens, so the two are never
    // stacked on each other.
    onStarted: () => setIsCheckoutOpen(false),
  });

  const pauseMutation = useMutation({
    mutationFn: pauseMembership,
    onSuccess: () => {
      toastSuccess("Membership paused. Access stays until you resume or the period ends.");
      queryClient.invalidateQueries({ queryKey: ["my-membership"] });
    },
    onError: (error) =>
      toastError(getApiErrorMessage(error, "Could not pause membership.")),
  });

  const resumeMutation = useMutation({
    mutationFn: resumeMembership,
    onSuccess: () => {
      toastSuccess("Membership resumed.");
      queryClient.invalidateQueries({ queryKey: ["my-membership"] });
      queryClient.invalidateQueries({ queryKey: ["my-pathways"] });
    },
    onError: (error) =>
      toastError(getApiErrorMessage(error, "Could not resume membership.")),
  });

  const cancelMutation = useMutation({
    mutationFn: cancelMembership,
    onSuccess: () => {
      toastSuccess("Membership cancelled. Access stays until the current period ends.");
      queryClient.invalidateQueries({ queryKey: ["my-membership"] });
    },
    onError: (error) =>
      toastError(getApiErrorMessage(error, "Could not cancel membership.")),
  });

  let mode = "buy";
  if (
    !hasMounted ||
    !isAuthResolved ||
    (isAuthenticated &&
      isStudent &&
      (membershipQuery.isLoading || approval.isLoading))
  ) {
    mode = "loading";
  } else if (isAuthenticated && !isStudent) {
    mode = "staff";
  } else if (isCurrentPlan) {
    mode = "owned";
  } else if (!isAuthenticated) {
    mode = "guest";
  } else if (applicationBlocksCheckout) {
    if (EDITABLE_STATUSES.includes(approval.status)) {
      mode = "complete-application";
    } else if (approval.status === APPLICATION_STATUS.REJECTED) {
      mode = "application-rejected";
    } else {
      mode = "awaiting-approval";
    }
  } else if (membership?.is_current) {
    mode = "switch";
  }

  const COPY = {
    loading: "Loading…",
    staff: "Open your portal",
    owned: "Start learning",
    guest: "Sign in to subscribe",
    switch: `Switch to ${plan.name}`,
    buy:
      membership && !membership.is_current
        ? `Reactivate ${plan.name}`
        : plan.actionLabel,
    "complete-application": "Complete your application",
    "awaiting-approval": "Application in review",
    "application-rejected": "Open your portal",
  };

  const href =
    mode === "staff"
      ? getPortalRouteForRole(role)
      : mode === "owned"
        ? `${ROUTES.STUDENT_PORTAL}/courses`
        : mode === "complete-application" ||
            mode === "awaiting-approval" ||
            mode === "application-rejected"
          ? ROUTES.STUDENT_PORTAL
          : null;

  function act() {
    if (mode === "guest") {
      setIsSignInOpen(true);
      return;
    }
    if (mode === "buy" || mode === "switch") setIsCheckoutOpen(true);
  }

  return {
    mode,
    href,
    act,
    label: COPY[mode],
    price,
    isDisabled: mode === "loading",
    isSignInOpen,
    closeSignIn: () => setIsSignInOpen(false),
    isCheckoutOpen,
    closeCheckout: () => setIsCheckoutOpen(false),
    confirmCheckout: (sponsorCode) =>
      checkout.start({
        kind: PAYMENT_KINDS.MEMBERSHIP,
        plan: plan.plan,
        interval,
        ...(sponsorCode ? { sponsor_code: sponsorCode } : {}),
      }),
    isSubmitting: checkout.isSubmitting,
    membership,
    canCancel:
      mode === "owned" &&
      (membership?.status === "ACTIVE" || membership?.status === "PAUSED") &&
      !membership?.cancelled_at,
    cancel: () => cancelMutation.mutate(),
    isCancelling: cancelMutation.isPending,
    canPause: mode === "owned" && membership?.status === "ACTIVE",
    pause: () => pauseMutation.mutate(),
    isPausing: pauseMutation.isPending,
    canResume:
      mode === "owned" && membership?.status === "PAUSED" && membership?.is_current,
    resume: () => resumeMutation.mutate(),
    isResuming: resumeMutation.isPending,
  };
}

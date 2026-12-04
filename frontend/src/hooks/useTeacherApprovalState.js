"use client";

import { useQuery } from "@tanstack/react-query";
import { getTeacherOnboardingStatus } from "@/services/teacherOnboardingService";
import { TEACHER_ONBOARDING_STATUS_QUERY_KEY } from "@/components/features/teachers/onboarding/queryKeys";

/**
 * Where a signed-in teacher's own application has got to.
 *
 * Three things read this and they must not disagree: the gate that decides
 * between the wizard and the portal, the banner across the top of the portal,
 * and the rail that locks the screens an unapproved account cannot use. So it
 * is one query, shared by key — mounting this hook beside the others costs no
 * extra request, and the poll below is written once rather than three times.
 *
 * **Everything defaults to open while the answer is unknown** — still
 * loading, a request that failed, an account holding no application at all
 * (every teacher an admin created or invited). That is the gate's own rule:
 * the server is what refuses anything real
 * (`teacher_onboarding.permissions.IsApprovedTeacher`), so a check that could
 * not be made must never be the thing that shuts a teacher out of a portal
 * they may well be entitled to.
 */
export function useTeacherApprovalState() {
  const { data, isLoading, isError } = useQuery({
    queryKey: TEACHER_ONBOARDING_STATUS_QUERY_KEY,
    queryFn: async () => (await getTeacherOnboardingStatus())?.data,
    // An approval is granted in somebody else's browser, so nothing here
    // would otherwise notice it. A minute's polling is what makes a waiting
    // teacher's portal open up on its own — the banner clears, the rail
    // unlocks — and it keys off approval rather than portal access, since a
    // submitted teacher is already inside the portal and is waiting on
    // exactly that. Once approved, it stops.
    refetchInterval: (query) => {
      const state = query.state.data;
      return state?.requires_onboarding && !state?.is_approved ? 60000 : false;
    },
  });

  const requiresOnboarding = Boolean(data?.requires_onboarding);

  return {
    state: data ?? null,
    status: data?.status ?? null,
    isLoading,
    isError,
    requiresOnboarding,
    /** False only when we hold a payload that actually says so. */
    isApproved: requiresOnboarding ? Boolean(data.is_approved) : true,
    /** Submitted, and still with the review team. */
    isAwaitingApproval: requiresOnboarding && !data.is_approved,
  };
}

export default useTeacherApprovalState;

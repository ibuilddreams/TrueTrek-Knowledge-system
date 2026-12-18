"use client";

import { useQuery } from "@tanstack/react-query";
import { getStudentOnboardingStatus } from "@/services/studentOnboardingService";
import { STUDENT_ONBOARDING_STATUS_QUERY_KEY } from "@/components/features/portal/student-onboarding/queryKeys";

/**
 * Where a signed-in student applicant's own application has got to.
 *
 * The sibling of `useTeacherApprovalState` and `useAdvisorApprovalState`, and
 * deliberately a third query rather than one merged endpoint: an account holds
 * at most one of the three applications, the three apps know nothing about
 * each other on the server, and a combined answer would have to be owned by
 * somebody. All three are small, all three are cached by key, and the gate
 * renders whichever one applies.
 *
 * Four things read this and they must not disagree: the gate that decides
 * between the wizard and the portal, the banner across the top of the portal,
 * the rail that locks the screens an unapproved account cannot use, and the
 * portal's own decision about whether to send somebody into the pathway
 * questionnaire yet. So it is one query, shared by key — mounting this hook
 * beside the others costs no extra request, and the poll below is written once
 * rather than four times.
 *
 * **Everything defaults to open while the answer is unknown** — still loading,
 * a request that failed, an account holding no application at all (every
 * student an admin created, invited or seeded, and everybody who came in
 * through Google sign-in). That is the gate's own rule: the server is what
 * refuses anything real, so a check that could not be made must never be the
 * thing that shuts somebody out of a portal they may well be entitled to.
 */
export function useStudentApprovalState({ enabled = true } = {}) {
  const { data, isLoading, isError } = useQuery({
    queryKey: STUDENT_ONBOARDING_STATUS_QUERY_KEY,
    queryFn: async () => (await getStudentOnboardingStatus())?.data,
    enabled,
    // An approval is granted in somebody else's browser, so nothing here
    // would otherwise notice it. A minute's polling is what makes a waiting
    // applicant's portal open up on its own — the banner clears, the rail
    // unlocks — and it keys off approval rather than portal access, since a
    // submitted applicant is already inside the portal and is waiting on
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

export default useStudentApprovalState;

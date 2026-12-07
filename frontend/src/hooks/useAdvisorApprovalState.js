"use client";

import { useQuery } from "@tanstack/react-query";
import { getAdvisorOnboardingStatus } from "@/services/advisorOnboardingService";
import { APPLICATION_STATUS } from "@/constants/advisorOnboarding";
import { ADVISOR_ONBOARDING_STATUS_QUERY_KEY } from "@/components/features/teachers/advisor-onboarding/queryKeys";

/**
 * Where a signed-in account stands with the advisory council: whether it holds
 * an application, where that has got to, and whether it may start one.
 *
 * The sibling of `useTeacherApprovalState`, and deliberately a second query
 * rather than one merged endpoint: the two apps know nothing about each other
 * on the server, and a combined answer would have to be owned by somebody.
 * Both are small, both are cached by key, and the gate renders whichever one
 * applies.
 *
 * **Two kinds of application reach this hook, and only one of them gates
 * anything.** Somebody who signed up *as* an advisor holds an application they
 * must pass before the Faculty Portal opens at all; a teacher who is already
 * here and has applied for an advisory seat holds one that adds to what they
 * have and takes nothing away while it is read. The server draws that line
 * (`AdvisorOnboarding.Origin`) and answers `requires_onboarding: false` for the
 * second, so the gate, the banner and the rail's locks — all of which read
 * `requiresOnboarding` — leave an existing teacher's portal completely alone.
 * What that teacher needs instead are `hasApplication`, `status` and
 * `canOpenApplication` below, which describe the row without gating on it.
 *
 * Four things read this and they must not disagree: the gate that decides
 * between the wizard and the portal, the banner across the top of the portal,
 * the rail (both its locks and its advisor-application entry), and the
 * application screen itself. So it is one query, shared by key — mounting this
 * hook beside the others costs no extra request, and the poll below is written
 * once rather than four times.
 *
 * **Everything defaults to open while the answer is unknown** — still loading,
 * a request that failed, an account holding no application at all (every
 * advisor an admin appointed or `seeddata` created from the client's council
 * roster). That is the gate's own rule: the server is what refuses anything
 * real, so a check that could not be made must never be the thing that shuts
 * somebody out of a portal they may well be entitled to. The one answer that
 * defaults the other way is `canApply`, because offering a button the server
 * will refuse is its own kind of wrong.
 */
export function useAdvisorApprovalState() {
  const { data, isLoading, isError, refetch } = useQuery({
    queryKey: ADVISOR_ONBOARDING_STATUS_QUERY_KEY,
    queryFn: async () => (await getAdvisorOnboardingStatus())?.data,
    // An approval is granted in somebody else's browser, so nothing here
    // would otherwise notice it. A minute's polling is what makes a waiting
    // applicant's portal open up on its own — the banner clears, the rail
    // unlocks, an existing teacher's advisor tab appears — and it keys off
    // the application rather than portal access, since an applicant of either
    // kind is already looking at the portal and is waiting on exactly that.
    // Once approved, it stops.
    refetchInterval: (query) => {
      const state = query.state.data;
      const waiting =
        Boolean(state?.has_application) &&
        state?.status !== APPLICATION_STATUS.APPROVED;
      return waiting ? 60000 : false;
    },
  });

  const requiresOnboarding = Boolean(data?.requires_onboarding);
  const hasApplication = Boolean(data?.has_application);
  const status = data?.status ?? null;

  return {
    state: data ?? null,
    status,
    isLoading,
    isError,
    refetch,

    // --- The gate's half: a signup application, and nothing else ---
    requiresOnboarding,
    /** False only when we hold a payload that actually says so. */
    isApproved: requiresOnboarding ? Boolean(data.is_approved) : true,
    /** Submitted, and still with the review team. Locks the rail. */
    isAwaitingApproval: requiresOnboarding && !data.is_approved,

    // --- The portal's half: an application that gates nothing ---
    /** Whether this account holds an application at all, of either kind. */
    hasApplication,
    /** Whether this account may *start* one — a vetted teacher who is not
     *  already an advisor and holds no application. Defaults to false. */
    canApply: Boolean(data?.can_apply),
    /** The server's own copy of `is_advisor`, which is what approval grants. */
    isAdvisor: Boolean(data?.is_advisor),
    /**
     * Whether the Faculty Portal should carry an advisor-application screen,
     * and therefore a rail entry pointing at it.
     *
     * True in the two states a teacher meets in order: they may apply and
     * have not yet, and they have applied and it is still live. It goes on
     * approval,
     * because the thing it was for has happened and "Ask an advisor" takes
     * its place in the rail. A **signup** applicant never sees it — their
     * application is the gate in front of the whole portal, not a screen
     * inside it.
     */
    canOpenApplication:
      Boolean(data?.can_apply) ||
      (hasApplication &&
        !requiresOnboarding &&
        status !== APPLICATION_STATUS.APPROVED),
  };
}

export default useAdvisorApprovalState;

"use client";

import { useAdvisorApprovalState } from "@/hooks/useAdvisorApprovalState";
import Loader from "@/components/ui/Loader";
import AdvisorOnboardingScreen from "./AdvisorOnboardingScreen";

/**
 * Stands in front of the Faculty Portal for an advisor applicant.
 *
 * The sibling of `TeacherOnboardingGate`, and it sits beside it rather than
 * inside it: an account holds at most one of the two applications, each gate
 * falls straight through for an account that does not hold its own, and
 * neither needs to know the other exists. An advisor an admin appointed — or
 * one `seeddata` created from the client's council roster — holds no
 * application and falls through, which is the whole reason the server answers
 * "requires_onboarding" rather than the client guessing from a role.
 *
 * The gate is the honest part of the story, not the enforcement: the server
 * refuses course creation and advisory writes from an unapproved account
 * regardless of what this renders
 * (`teacher_onboarding.services.can_teach`,
 * `advisor_onboarding.permissions.IsApprovedAdvisor`).
 *
 * `sideRoom` is the slug the portal route asked for when it is one of the two
 * the application screen hosts itself (`SIDE_ROOM_SLUGS`). Those two used to
 * bypass the gate outright, which let a half-finished applicant into the
 * portal's own frame; the gate catches them now and the screen renders them
 * with a way back to the application.
 *
 * There is deliberately **no way to switch this gate off.** `enabled` used to
 * do exactly that for the two side-room slugs, and letting those past is the
 * bug that put a half-finished applicant inside the portal; the screen hosts
 * them itself now, so nothing needs the bypass.
 */
export default function AdvisorOnboardingGate({ sideRoom = null, children }) {
  // The query, and the minute's poll that reopens a portal the moment an
  // admin approves somebody, live in the hook — the banner and the sidebar's
  // locks read the same one, so the three can never disagree about the state.
  const { state, isLoading, isError } = useAdvisorApprovalState();

  if (isLoading) {
    return <Loader tone="portal" label="Checking your access..." />;
  }

  // A failed check never locks somebody out of a portal they may well be
  // entitled to — the server is still the thing that refuses anything real.
  if (isError || !state?.requires_onboarding || state?.can_access_portal) {
    return children;
  }

  return <AdvisorOnboardingScreen sideRoom={sideRoom} />;
}

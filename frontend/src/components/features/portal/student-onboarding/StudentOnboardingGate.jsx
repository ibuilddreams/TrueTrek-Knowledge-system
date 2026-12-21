"use client";

import { useAuth } from "@/hooks/useAuth";
import { useStudentApprovalState } from "@/hooks/useStudentApprovalState";
import Loader from "@/components/ui/Loader";
import StudentOnboardingScreen from "./StudentOnboardingScreen";

/**
 * Stands in front of the student portal — and in front of the pathway
 * questionnaire — for somebody whose application has not been decided.
 *
 * The sibling of `TeacherOnboardingGate` and `AdvisorOnboardingGate`. A
 * student an admin created, invited or seeded, and everybody who came in
 * through Google sign-in, holds no application and falls through, which is the
 * whole reason the server answers `requires_onboarding` rather than the client
 * guessing from a role.
 *
 * The gate is the honest part of the story, not the enforcement: the server
 * refuses a course purchase and a pathway checkout from an unapproved account
 * regardless of what this renders
 * (`student_onboarding.permissions.IsApprovedStudent`).
 *
 * **`blockUntilApproved` is why this gate has a prop its siblings do not**, and
 * it is the difference between the two places it is mounted:
 *
 * - On the **portal** (default, `false`) it behaves exactly as the teacher's
 *   does. Submitting opens the portal rather than parking the applicant on a
 *   read-only page with nothing to do and nowhere to go, and
 *   `StudentApplicationBanner` rides above it saying where the review has got
 *   to while the rail shows the rest locked.
 * - On the **pathway questionnaire** (`/onboarding`, `true`) it holds anybody
 *   unapproved, because that flow ends in a checkout the server would refuse.
 *   Walking an applicant through picking a pathway, previewing it and reaching
 *   a payment screen only to be turned away is worse than saying plainly that
 *   the application comes first — so what they get instead is their own
 *   application: the wizard while it is theirs to edit, and the read-only
 *   status panel while it is with the team.
 *
 * `sideRoom` is the slug the portal route asked for when it is one of the two
 * the application screen hosts itself (`SIDE_ROOM_SLUGS`). Those two used to
 * bypass the gate outright, which let a half-finished applicant into the
 * portal's own frame — a rail, a top bar and an unlocked dashboard tab; the
 * gate catches them now and the screen renders them with a way back to the
 * application.
 *
 * There is deliberately **no way to switch this gate off.** `enabled` used to
 * do exactly that for the two side-room slugs, and letting those past is the
 * bug that put a half-finished applicant inside the portal; the screen hosts
 * them itself now, so nothing needs the bypass.
 */
export default function StudentOnboardingGate({
  blockUntilApproved = false,
  sideRoom = null,
  children,
}) {
  const { isAuthenticated, status } = useAuth();
  const isAuthResolving = status === "idle" || status === "loading";

  // The query, and the minute's poll that reopens a portal the moment an
  // admin approves somebody, live in the hook — the banner, the sidebar's
  // locks and the portal's questionnaire redirect read the same one, so they
  // can never disagree about the state.
  //
  // **It is never asked while signed out.** The status endpoint is
  // authenticated, so a guest's request 401s, is retried three times with
  // TanStack's backoff and holds the spinner below for the length of all four
  // round trips before failing open — which is the hang this gate used to put
  // in front of anybody who reached a gated route without a session. "Nobody
  // is signed in" is an answer rather than a failed check, and it is answered
  // by whoever mounted the gate: the portal route sends a guest to the login
  // page, and the questionnaire sends them to sign up.
  const { state, isLoading, isError } = useStudentApprovalState({
    enabled: isAuthenticated,
  });

  if (isAuthResolving) {
    return <Loader tone="portal" label="Checking your access..." />;
  }

  if (!isAuthenticated) return children;

  if (isLoading) {
    return <Loader tone="portal" label="Checking your access..." />;
  }

  // A failed check never locks somebody out of a portal they may well be
  // entitled to — the server is still the thing that refuses anything real.
  if (isError || !state?.requires_onboarding) {
    return children;
  }

  const isWaiting = blockUntilApproved
    ? !state.is_approved
    : !state.can_access_portal;

  return isWaiting ? <StudentOnboardingScreen sideRoom={sideRoom} /> : children;
}

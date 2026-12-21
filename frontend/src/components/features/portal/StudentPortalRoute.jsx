"use client";

import { useEffect } from "react";
import { useRouter } from "next/navigation";
import { useAuth } from "@/hooks/useAuth";
import { AUTH_ROLES } from "@/constants/auth";
import { getPortalRouteForRole, ROUTES } from "@/constants/routes";
import Loader from "@/components/ui/Loader";
import StudentPortal from "./StudentPortal";
import StudentOnboardingGate from "./student-onboarding/StudentOnboardingGate";
import { sideRoomForSlug } from "@/components/features/teachers/onboarding/sideRooms";
import { DEFAULT_PORTAL_SLUG, isValidPortalSlug } from "./shell/portalNav";
import { PORTAL_LOADING_LABEL } from "./portalConstants";

// The client half of the student portal's route: who is allowed in, and
// which screen the URL asked for. The page itself stays a server component
// so it can `await params` the way every other route here does.
//
// **A signed-out visitor is sent to the login page**, which is what
// `AdminPortalRoute` and `TeacherPortalRoute` have always done and what this
// one was missing. Without it a guest fell straight through to
// `StudentOnboardingGate`, whose status request is authenticated: it 401'd,
// was retried three times with TanStack's backoff, and held the "Checking
// your access..." spinner for the length of all four round trips before
// failing open into a portal with no session behind it. That is the hang
// somebody gets by tapping "Enter the portal" on the homepage while signed
// out; the gate's fail-open rule is right for a check that could not be made,
// but "nobody is signed in" is an answer, not a failed check, and it belongs
// here rather than there.
//
// Somebody who signed themselves up completes an application here first;
// somebody an admin created, invited or seeded — and anybody who came in
// through Google sign-in — falls straight through to the portal. The gate asks
// the server which this is rather than guessing, exactly as
// `TeacherPortalRoute`'s two gates do.
//
// Messages and Profile & settings are the two screens an applicant still
// drafting may open. Neither is a learning surface — one is how they reach the
// admin who will read the application, the other is their own account details
// — and both are reachable from the account menu on the application screen.
//
// They used to be let *past* the gate, which is the bug this replaces: opening
// either one handed somebody with a half-finished application the portal's own
// frame, a rail listing every screen and a dashboard tab that was not locked,
// which reads as having got past an application they have not sent. The gate
// takes them now and the application screen renders them as side rooms with a
// way back (`OnboardingSideRoom`). Every other slug meets the gate as before.

export default function StudentPortalRoute({ slug }) {
  const router = useRouter();
  const { isAuthenticated, role, status } = useAuth();

  const isResolving = status === "idle" || status === "loading";
  const isWrongRole = isAuthenticated && role !== AUTH_ROLES.STUDENT;
  const resolvedSlug = slug ?? DEFAULT_PORTAL_SLUG;
  const isUnknownSlug = !isValidPortalSlug(AUTH_ROLES.STUDENT, resolvedSlug);

  useEffect(() => {
    if (isResolving) return;

    if (!isAuthenticated) {
      router.replace(ROUTES.LOGIN);
      return;
    }

    if (isWrongRole) router.replace(getPortalRouteForRole(role));
  }, [isResolving, isAuthenticated, isWrongRole, role, router]);

  // A slug nobody serves (a typo, a renamed screen) goes to the portal's
  // front page rather than rendering an empty frame.
  useEffect(() => {
    if (isUnknownSlug) router.replace(ROUTES.STUDENT_PORTAL);
  }, [isUnknownSlug, router]);

  if (isResolving) return <Loader tone="portal" label={PORTAL_LOADING_LABEL} />;
  if (!isAuthenticated) {
    return <Loader tone="portal" label="Redirecting to sign in..." />;
  }
  if (isWrongRole) return <Loader tone="portal" label="Redirecting..." />;

  return (
    <StudentOnboardingGate sideRoom={sideRoomForSlug(resolvedSlug)}>
      <StudentPortal slug={isUnknownSlug ? DEFAULT_PORTAL_SLUG : resolvedSlug} />
    </StudentOnboardingGate>
  );
}

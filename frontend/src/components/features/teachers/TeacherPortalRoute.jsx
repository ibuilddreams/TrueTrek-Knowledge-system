"use client";

import { useEffect } from "react";
import { useRouter } from "next/navigation";
import TeacherPortal from "@/components/features/teachers/TeacherPortal";
import TeacherOnboardingGate from "@/components/features/teachers/onboarding/TeacherOnboardingGate";
import AdvisorOnboardingGate from "@/components/features/teachers/advisor-onboarding/AdvisorOnboardingGate";
import { sideRoomForSlug } from "@/components/features/teachers/onboarding/sideRooms";
import { useAuth } from "@/hooks/useAuth";
import { AUTH_ROLES } from "@/constants/auth";
import { ROUTES, getPortalRouteForRole } from "@/constants/routes";
import Loader from "@/components/ui/Loader";
import {
  DEFAULT_PORTAL_SLUG,
  isValidPortalSlug,
} from "@/components/features/portal/shell/portalNav";

export default function TeacherPortalRoute({ slug }) {
  const router = useRouter();
  const { role, status, isAuthenticated, user } = useAuth();

  const isResolving = status === "idle" || status === "loading";
  const resolvedSlug = slug ?? DEFAULT_PORTAL_SLUG;
  // `user` is only passed once it has resolved, so an advisor-only slug is
  // never judged against a user we do not have yet — that would bounce an
  // advisor off their own screen on a cold load, before the flag arrives.
  const isUnknownSlug =
    !isResolving && !isValidPortalSlug(AUTH_ROLES.FACULTY, resolvedSlug, user);

  useEffect(() => {
    if (isResolving) return;

    if (!isAuthenticated) {
      router.replace(ROUTES.LOGIN);
      return;
    }

    if (role !== AUTH_ROLES.FACULTY) {
      router.replace(getPortalRouteForRole(role));
    }
  }, [isResolving, isAuthenticated, role, router]);

  // A slug nobody serves goes to the portal's front page rather than
  // rendering an empty frame.
  useEffect(() => {
    if (isUnknownSlug) router.replace(ROUTES.TEACHER_PORTAL);
  }, [isUnknownSlug, router]);

  if (isResolving) {
    return <Loader tone="portal" label="Loading teacher portal..." />;
  }

  if (!isAuthenticated) {
    return <Loader tone="portal" label="Redirecting to sign in..." />;
  }

  if (role !== AUTH_ROLES.FACULTY) {
    return <Loader tone="portal" label="Redirecting..." />;
  }

  // Somebody who signed themselves up completes an application here first;
  // somebody an admin created falls straight through to the portal. The gates
  // ask the server which this is rather than guessing — see
  // components/features/teachers/onboarding/TeacherOnboardingGate.jsx.
  //
  // **Two gates, side by side, because there are two applications.** The
  // public signup form offers Teacher and Advisor, and an advisor is a
  // TEACHER-role account carrying `is_advisor`, so both land in this portal.
  // An account holds at most one of the two applications and each gate falls
  // straight through for an account that does not hold its own, so nesting
  // them costs one small cached request and lets neither app know the other
  // exists.
  //
  // Messages and Profile & settings are the two screens an applicant still
  // drafting may open. Neither is a teaching or advising surface — one is how
  // they reach the admin who will read the application, the other is their own
  // account details — and both are reachable from the account menu on the
  // application screen.
  //
  // They used to be let *past* the gates, which is the bug this replaces:
  // opening either one handed somebody with a half-finished application the
  // portal's own frame, a rail listing every screen and a dashboard tab that
  // was not locked, which reads as having got past an application they have
  // not sent. The gates take them now and whichever application screen owns
  // the account renders them as side rooms with a way back
  // (`OnboardingSideRoom`). Every other slug meets the gates as before.
  const sideRoom = sideRoomForSlug(resolvedSlug);

  return (
    <AdvisorOnboardingGate sideRoom={sideRoom}>
      <TeacherOnboardingGate sideRoom={sideRoom}>
        <TeacherPortal slug={isUnknownSlug ? DEFAULT_PORTAL_SLUG : resolvedSlug} />
      </TeacherOnboardingGate>
    </AdvisorOnboardingGate>
  );
}

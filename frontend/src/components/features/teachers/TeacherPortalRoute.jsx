"use client";

import { useEffect } from "react";
import { useRouter } from "next/navigation";
import TeacherPortal from "@/components/features/teachers/TeacherPortal";
import TeacherOnboardingGate from "@/components/features/teachers/onboarding/TeacherOnboardingGate";
import AdvisorOnboardingGate from "@/components/features/teachers/advisor-onboarding/AdvisorOnboardingGate";
import { useAuth } from "@/hooks/useAuth";
import { AUTH_ROLES } from "@/constants/auth";
import { ROUTES, getPortalRouteForRole } from "@/constants/routes";
import Loader from "@/components/ui/Loader";
import {
  DEFAULT_PORTAL_SLUG,
  isValidPortalSlug,
} from "@/components/features/portal/shell/portalNav";

const UNGATED_SLUGS = new Set(["messages", "profile"]);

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
  // Messages and Profile & settings are the two screens they don't stand in
  // front of. Neither is a teaching or advising surface — one is how somebody
  // still drafting an application reaches the admin reviewing it, the other is
  // their own account details — and both were reachable from the account menu
  // before they moved inside the portal. Every other slug still meets the
  // gates, so following any other link from here lands back on the
  // application.
  const isGated = !UNGATED_SLUGS.has(resolvedSlug);

  return (
    <AdvisorOnboardingGate enabled={isGated}>
      <TeacherOnboardingGate enabled={isGated}>
        <TeacherPortal slug={isUnknownSlug ? DEFAULT_PORTAL_SLUG : resolvedSlug} />
      </TeacherOnboardingGate>
    </AdvisorOnboardingGate>
  );
}

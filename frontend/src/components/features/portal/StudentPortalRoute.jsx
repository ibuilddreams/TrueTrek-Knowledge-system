"use client";

import { useEffect } from "react";
import { useRouter } from "next/navigation";
import { useAuth } from "@/hooks/useAuth";
import { AUTH_ROLES } from "@/constants/auth";
import { getPortalRouteForRole, ROUTES } from "@/constants/routes";
import Loader from "@/components/ui/Loader";
import StudentPortal from "./StudentPortal";
import StudentOnboardingGate from "./student-onboarding/StudentOnboardingGate";
import { DEFAULT_PORTAL_SLUG, isValidPortalSlug } from "./shell/portalNav";
import { PORTAL_LOADING_LABEL } from "./portalConstants";

// The client half of the student portal's route: who is allowed in, and
// which screen the URL asked for. The page itself stays a server component
// so it can `await params` the way every other route here does.
//
// Somebody who signed themselves up completes an application here first;
// somebody an admin created, invited or seeded — and anybody who came in
// through Google sign-in — falls straight through to the portal. The gate asks
// the server which this is rather than guessing, exactly as
// `TeacherPortalRoute`'s two gates do.
//
// Messages and Profile & settings are the two screens it doesn't stand in
// front of. Neither is a learning surface — one is how somebody still drafting
// an application reaches the admin reviewing them, the other is their own
// account details — and both are reachable from the account menu. Every other
// slug still meets the gate, so following any other link lands back on the
// application.
const UNGATED_SLUGS = new Set(["messages", "profile"]);

export default function StudentPortalRoute({ slug }) {
  const router = useRouter();
  const { isAuthenticated, role, status } = useAuth();

  const isResolving = status === "idle" || status === "loading";
  const isWrongRole = isAuthenticated && role !== AUTH_ROLES.STUDENT;
  const resolvedSlug = slug ?? DEFAULT_PORTAL_SLUG;
  const isUnknownSlug = !isValidPortalSlug(AUTH_ROLES.STUDENT, resolvedSlug);

  useEffect(() => {
    if (isResolving || !isWrongRole) return;
    router.replace(getPortalRouteForRole(role));
  }, [isResolving, isWrongRole, role, router]);

  // A slug nobody serves (a typo, a renamed screen) goes to the portal's
  // front page rather than rendering an empty frame.
  useEffect(() => {
    if (isUnknownSlug) router.replace(ROUTES.STUDENT_PORTAL);
  }, [isUnknownSlug, router]);

  if (isResolving) return <Loader tone="portal" label={PORTAL_LOADING_LABEL} />;
  if (isWrongRole) return <Loader tone="portal" label="Redirecting..." />;

  return (
    <StudentOnboardingGate enabled={!UNGATED_SLUGS.has(resolvedSlug)}>
      <StudentPortal slug={isUnknownSlug ? DEFAULT_PORTAL_SLUG : resolvedSlug} />
    </StudentOnboardingGate>
  );
}

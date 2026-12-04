"use client";

import { useTeacherApprovalState } from "@/hooks/useTeacherApprovalState";
import Loader from "@/components/ui/Loader";
import TeacherOnboardingScreen from "./TeacherOnboardingScreen";

/**
  * Stands in front of the Faculty Portal.
   *
   * A teacher an admin created holds no application and falls straight through —
   * which is the whole reason the server answers "requires_onboarding" rather
   * than the client guessing from a role. A teacher who signed themselves up
   * sees the application instead of the portal until an admin approves it.
   *
   * The gate is the honest part of the story, not the enforcement: the server
   * refuses course creation from an unapproved account regardless of what this
   * renders (`teacher_onboarding.permissions.IsApprovedTeacher`).
   */
export default function TeacherOnboardingGate({ enabled = true, children }) {
  // The query, and the minute's poll that reopens a portal the moment an
  // admin approves somebody, live in the hook — the banner and the sidebar's
  // locks read the same one, so the three can never disagree about the state.
  const { state, isLoading, isError } = useTeacherApprovalState();

  if (!enabled) return children;

  if (isLoading) {
    return <Loader tone="portal" label="Checking your access..." />;
  }

  // A failed check never locks a teacher out of a portal they may well be
  // entitled to — the server is still the thing that refuses anything real.
  if (isError || !state?.requires_onboarding || state?.can_access_portal) {
    return children;
  }

  return <TeacherOnboardingScreen />;
}

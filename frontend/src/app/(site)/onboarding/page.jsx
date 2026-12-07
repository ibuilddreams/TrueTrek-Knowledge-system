import OnboardingWizard from "@/components/features/onboarding/OnboardingWizard";
import StudentOnboardingGate from "@/components/features/portal/student-onboarding/StudentOnboardingGate";

export const metadata = {
  title: "Get Started | Cool Nerdz",
  description:
    "Sign up, tell us your goals, and get a personalized course pathway recommendation.",
};

/**
 * The pathway questionnaire — which bundle a student starts with.
 *
 * **It runs after the application, never before it**, which is what the gate
 * here is for. This flow ends in a checkout, and the server refuses one from
 * an account whose application has not been approved
 * (`student_onboarding.permissions.IsApprovedStudent`), so walking somebody
 * through picking a pathway, previewing it and reaching a payment screen only
 * to turn them away is worse than saying plainly that the application comes
 * first. `blockUntilApproved` is what makes this gate stricter than the
 * portal's — see `StudentOnboardingGate`.
 *
 * It falls straight through for every student who holds no application: the
 * ones an admin created, invited or seeded, and everybody who came in through
 * Google sign-in.
 */
export default function OnboardingPage() {
  return (
    <StudentOnboardingGate blockUntilApproved>
      <OnboardingWizard />
    </StudentOnboardingGate>
  );
}

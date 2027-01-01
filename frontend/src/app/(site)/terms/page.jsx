import LegalDocument from "@/components/features/legal/LegalDocument";
import { ROUTES } from "@/constants/routes";

export const metadata = {
  title: "Terms of Compliance | Cool Nerdz",
  description:
    "Cool Nerdz Terms of Compliance for accounts, portal access, and program participation.",
};

export default function TermsPage() {
  return (
    <LegalDocument
      title="Terms of Compliance"
      lead="What you agree to when you create a Cool Nerdz account and use the portal."
      backHref={ROUTES.SIGNUP}
      backLabel="Back to create account"
      relatedHref={ROUTES.PRIVACY}
      relatedLabel="Privacy Covenants"
      sections={[
        {
          heading: "Your account",
          body: (
            <p>
              By creating a Cool Nerdz account you agree to use the platform
              honestly, respect other members, and follow program rules for
              your role (student, teacher, or advisor). Access is authenticated
              and role-based. Misuse, harassment, or attempts to bypass
              safeguarding controls may result in account review or removal.
            </p>
          ),
        },
        {
          heading: "Access & enrollment",
          body: (
            <p>
              Course access, applications, and portal features are subject to
              approval and the enrollment or licensing terms that apply to your
              pathway. Plan and licensing details are confirmed during
              onboarding.
            </p>
          ),
        },
      ]}
    />
  );
}

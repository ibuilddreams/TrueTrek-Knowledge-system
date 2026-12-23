import LegalDocument from "@/components/features/legal/LegalDocument";
import { ROUTES } from "@/constants/routes";

export const metadata = {
  title: "Privacy Covenants | Cool Nerdz",
  description:
    "How Cool Nerdz handles student and account data under FERPA and COPPA-aligned practices.",
};

export default function PrivacyPage() {
  return (
    <LegalDocument
      title="Privacy Covenants"
      lead="How we handle account and student data on Cool Nerdz."
      backHref={ROUTES.SIGNUP}
      backLabel="Back to create account"
      relatedHref={ROUTES.TERMS}
      relatedLabel="Terms of Compliance"
      sections={[
        {
          heading: "Student privacy",
          body: (
            <p>
              Cool Nerdz portal experiences, including white-labeled
              institutional deployments, are built to operate within FERPA and
              COPPA student privacy requirements. Access is protected behind
              authenticated, role-based accounts.
            </p>
          ),
        },
        {
          heading: "What we collect",
          body: (
            <p>
              We collect the account and application details you provide (such
              as name, email, and verification materials) to run admissions,
              teaching, and support. Classroom and portal use must respect
              student privacy law; we do not sell student data.
            </p>
          ),
        },
        {
          heading: "Cookies",
          body: (
            <p>
              Cool Nerdz uses cookies to keep you signed in and to remember
              your cookie choice. You can accept or reject cookies from the
              cookie preferences box, and you can open that choice again from
              the footer.
            </p>
          ),
        },
      ]}
    />
  );
}

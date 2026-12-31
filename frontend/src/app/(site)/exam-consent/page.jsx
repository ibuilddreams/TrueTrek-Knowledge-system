"use client";

import { Suspense } from "react";
import GuardianExamConsentForm from "@/components/features/exam-consent/GuardianExamConsentForm";
import Loader from "@/components/ui/Loader";

/**
 * The page a parent or guardian lands on from the email we sent them.
 *
 * A public route with no session, like `/verify-email` beside it, and
 * `Suspense` for the same reason: the uid and token come from
 * `useSearchParams`, which a statically rendered page needs a boundary for.
 */
export default function ExamConsentPage() {
  return (
    <Suspense fallback={<Loader tone="cobalt" label="Loading..." />}>
      <GuardianExamConsentForm />
    </Suspense>
  );
}

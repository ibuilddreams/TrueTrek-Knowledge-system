"use client";

import { Suspense } from "react";
import VerifyEmailForm from "@/components/features/auth/VerifyEmailForm";
import Loader from "@/components/ui/Loader";

export default function VerifyEmailPage() {
  // `tone="cobalt"` because the page behind this fallback is cobalt now —
  // without it the hand-off flashes a pine spinner under a cobalt navbar, the
  // same mismatch /login and /signup already pass the tone to avoid.
  return (
    <Suspense fallback={<Loader tone="cobalt" label="Loading..." />}>
      <VerifyEmailForm />
    </Suspense>
  );
}

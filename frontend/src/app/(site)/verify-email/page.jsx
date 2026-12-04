"use client";

import { Suspense } from "react";
import VerifyEmailForm from "@/components/features/auth/VerifyEmailForm";
import Loader from "@/components/ui/Loader";

export default function VerifyEmailPage() {
  return (
    <Suspense fallback={<Loader label="Loading..." />}>
      <VerifyEmailForm />
    </Suspense>
  );
}

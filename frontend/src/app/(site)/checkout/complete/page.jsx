"use client";

import { Suspense } from "react";
import CheckoutResultScreen from "@/components/features/payments/CheckoutResultScreen";
import Loader from "@/components/ui/Loader";

// `useSearchParams` needs a Suspense boundary, and the fallback is cobalt
// because the screen behind it is — the same pairing /verify-email uses.
export default function CheckoutCompletePage() {
  return (
    <Suspense fallback={<Loader tone="cobalt" label="Checking your payment..." />}>
      <CheckoutResultScreen />
    </Suspense>
  );
}

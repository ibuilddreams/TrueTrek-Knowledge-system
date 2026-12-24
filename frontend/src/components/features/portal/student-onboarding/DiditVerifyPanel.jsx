"use client";

import { useState } from "react";
import { Loader2, ShieldCheck } from "lucide-react";
import {
  refreshDiditVerification,
  startDiditVerification,
} from "@/services/studentOnboardingService";
import { getApiErrorMessage } from "@/lib/apiErrors";
import { toastError, toastSuccess } from "@/lib/toast";
import { PRIMARY_BUTTON_CLASS } from "@/components/features/teachers/onboarding/fieldStyles";

/**
 * Hosted Didit check: photograph the ID, then a selfie, on a phone or webcam.
 * Children never see this panel. A parent who already passed can be reused.
 */
export default function DiditVerifyPanel({
  guardianId = null,
  status = "",
  disabled = false,
  title = "Verify ID",
  description = "Open the check on this phone or computer. Photograph the ID, then take a selfie.",
  onUpdated,
}) {
  const [busy, setBusy] = useState(false);
  const approved = status === "Approved";

  const start = async () => {
    setBusy(true);
    try {
      const response = await startDiditVerification(guardianId);
      const data = response?.data || {};
      if (data.already_verified) {
        toastSuccess("This person is already verified.");
        onUpdated?.();
        return;
      }
      if (!data.url) {
        toastError("The verification link was not returned. Try again.");
        return;
      }
      window.location.assign(data.url);
    } catch (error) {
      toastError(getApiErrorMessage(error, "Could not start ID verification."));
    } finally {
      setBusy(false);
    }
  };

  const refresh = async () => {
    setBusy(true);
    try {
      const response = await refreshDiditVerification(guardianId);
      const next = response?.data?.status || "";
      if (next === "Approved") toastSuccess("ID verification approved.");
      else toastSuccess(next ? `Verification status: ${next}` : "Verification status updated.");
      onUpdated?.();
    } catch (error) {
      toastError(getApiErrorMessage(error, "Could not refresh verification."));
    } finally {
      setBusy(false);
    }
  };

  return (
    <div className="rounded-xl border border-cn-p-line bg-cn-p-card p-4">
      <div className="flex items-start gap-3">
        <ShieldCheck className="mt-0.5 h-4 w-4 shrink-0 text-cn-p-accent" />
        <div className="min-w-0 flex-1">
          <p className="text-sm font-semibold text-cn-p-ink">{title}</p>
          <p className="mt-1 text-[13px] leading-relaxed text-cn-p-ink-2">{description}</p>
          <p className="mt-2 text-xs font-semibold text-cn-p-ink">
            {approved ? "Approved" : status ? `Status: ${status}` : "Not started"}
          </p>
          <div className="mt-3 flex flex-wrap gap-2">
            {!approved && (
              <button
                type="button"
                onClick={start}
                disabled={disabled || busy}
                className={PRIMARY_BUTTON_CLASS}
              >
                {busy ? <Loader2 className="h-4 w-4 animate-spin" /> : null}
                Start ID check
              </button>
            )}
            <button
              type="button"
              onClick={refresh}
              disabled={disabled || busy}
              className="inline-flex h-10 items-center rounded-lg border border-cn-p-line px-3 text-xs font-semibold text-cn-p-ink"
            >
              Check result
            </button>
          </div>
        </div>
      </div>
    </div>
  );
}

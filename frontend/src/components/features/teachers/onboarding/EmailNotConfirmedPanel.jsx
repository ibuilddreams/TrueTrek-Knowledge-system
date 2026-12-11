"use client";

import { useState } from "react";
import { Loader2, MailWarning } from "lucide-react";
import { resendVerificationEmail } from "@/services/authService";
import { toastError, toastSuccess } from "@/lib/toast";

/**
 * The one item on an application's checklist that cannot be fixed on the
 * screen showing it.
 *
 * Every other missing requirement names a step to go back to; this one needs
 * an email opened in another window, so it gets a panel of its own with the
 * button that sends a fresh link. Without it the checklist would tell an
 * applicant to confirm an address and leave them no way to ask for the link
 * again — the signup mail may be days old, in a spam folder, or expired.
 *
 * **Shared by all three applications** — the teacher's, the advisor's and
 * the student's — and it lives here for the reason every other shared piece
 * of those wizards does: `advisor_onboarding` and `portal/student-onboarding`
 * both import from `teachers/onboarding`, a one-way edge. The copy is
 * written for all three, so it names no role.
 *
 * It is only ever rendered when the server is actually asking for it
 * (`email_verification_required && email_verified === false`). A panel
 * saying "you cannot submit until you confirm" beside a Submit button that
 * works is worse than saying nothing, and the rule these review screens are
 * built on is that they never contradict `missing_requirements`.
 */
export default function EmailNotConfirmedPanel({ email }) {
  const [isSending, setIsSending] = useState(false);

  const handleResend = async () => {
    setIsSending(true);
    try {
      const result = await resendVerificationEmail();
      toastSuccess(result.message || "We've sent you a new confirmation link.");
    } catch (error) {
      toastError(error?.message || "Unable to send a new link. Please try again.");
    } finally {
      setIsSending(false);
    }
  };

  return (
    <div className="rounded-xl border border-cn-p-warn-bg bg-cn-p-bad-bg p-4">
      <div className="flex items-start gap-3">
        <MailWarning className="mt-0.5 h-4 w-4 shrink-0 text-cn-p-warn" />
        <div className="min-w-0 flex-1">
          <p className="text-sm font-semibold text-cn-p-ink">
            Confirm your email address first
          </p>
          <p className="mt-1 text-sm leading-relaxed font-light text-cn-p-ink-2">
            Open the link we sent to{" "}
            <span className="font-semibold text-cn-p-ink">{email || "your address"}</span>{" "}
            when you created your account. The decision on this application is
            emailed there, so we have to know it reaches you. Once you have
            opened it, come back and this page will let you send the
            application.
          </p>
          <button
            type="button"
            onClick={handleResend}
            disabled={isSending}
            className="mt-3 inline-flex items-center gap-2 rounded-cn-p-sm border border-cn-p-line bg-cn-p-card px-3.5 py-2 text-xs font-semibold text-cn-p-ink transition hover:border-cn-p-accent hover:text-cn-p-accent disabled:cursor-not-allowed disabled:opacity-60"
          >
            {isSending ? (
              <Loader2 className="h-3.5 w-3.5 animate-spin" />
            ) : (
              <MailWarning className="h-3.5 w-3.5" />
            )}
            {isSending ? "Sending..." : "Send me a new link"}
          </button>
        </div>
      </div>
    </div>
  );
}

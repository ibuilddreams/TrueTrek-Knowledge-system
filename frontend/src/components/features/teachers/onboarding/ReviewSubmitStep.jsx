"use client";

import { useState } from "react";
import { AlertCircle, Check, Loader2, MailWarning, Send } from "lucide-react";
import { resendVerificationEmail } from "@/services/authService";
import { toastError, toastSuccess } from "@/lib/toast";
import ApplicationSummary from "./ApplicationSummary";
import { PRIMARY_BUTTON_CLASS } from "./fieldStyles";

/* eslint-disable no-unused-vars -- `EmailNotConfirmedPanel` below has no
   caller while EMAIL VERIFICATION DISABLED is in force; it is kept whole so
   the feature comes back by uncommenting rather than by rewriting. */
/**
 * The one item on the checklist that cannot be fixed on this screen.
 *
 * Every other missing requirement names a step to go back to; this one needs
 * an email opened in another window, so it gets a panel of its own with the
 * button that sends a fresh link. Without it the checklist would tell an
 * applicant to confirm an address and leave them no way to ask for the link
 * again — the signup mail may be days old, in a spam folder, or expired.
 */
function EmailNotConfirmedPanel({ email }) {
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
            <span className="font-semibold text-cn-p-ink">{email || "your address"}</span>.
            The decision on this application is emailed there, so we have to know it
            reaches you. Once you have opened it, come back and this page will let you
            send the application.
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

/**
  * Step 5 — what the review team will see, and the one button that sends it.
   *
   * The checklist is `missing_requirements` straight from the server, which is
   * also what the submit endpoint refuses on: the screen can never offer a
   * submit the server then rejects, and it can never hide one it would accept.
   */
export default function ReviewSubmitStep({ application, onSubmit, isSubmitting }) {
  const missing = application.missing_requirements || [];
  const isComplete = missing.length === 0;
  /* --- EMAIL VERIFICATION DISABLED (Dec 2026) ------------------------
   * Off with the submit gate it explains. Left on, this panel would tell an
   * applicant their submit is blocked until they confirm an address — while
   * `missing_requirements` no longer asks for it and the Submit button works
   * regardless, which is worse than saying nothing. `EmailNotConfirmedPanel`
   * above is kept whole for the same reason. One switch:
   *     grep -rn "EMAIL VERIFICATION DISABLED" backend frontend/src
   *
   * `email_verified` is read off the application rather than the session,
   * which is a snapshot taken at sign-in — a teacher who opened the link in
   * another tab a moment ago would otherwise still be told to.
   *
   * const needsEmailConfirmation = application.email_verified === false;
   * ------------------------------------------------------------------- */

  return (
    <div className="space-y-6">
      {/* {needsEmailConfirmation && (
        <EmailNotConfirmedPanel email={application.teacher?.email} />
      )} */}
      {isComplete ? (
        <div className="flex items-start gap-3 p-4 rounded-xl bg-cn-p-ok-bg border border-cn-p-accent-soft">
          <Check className="w-4 h-4 text-cn-p-accent shrink-0 mt-0.5" />
          <p className="text-sm text-cn-p-accent font-light leading-relaxed">
            Your application is complete. Once you send it, the review team will read it and you
            will hear back by email — you cannot edit it while it is with them.
          </p>
        </div>
      ) : (
        <div className="p-4 rounded-xl bg-cn-p-soft border border-cn-p-soft">
          <div className="flex items-center gap-2 mb-2">
            <AlertCircle className="w-4 h-4 text-cn-p-soft-ink shrink-0" />
            <p className="text-sm font-semibold font-sans text-cn-p-ink">
              {missing.length} thing{missing.length === 1 ? "" : "s"} still to do
            </p>
          </div>
          <ul className="space-y-1.5 pl-6 list-disc marker:text-cn-p-accent">
            {missing.map((item) => (
              <li key={item} className="text-sm text-cn-p-ink-2 font-light leading-relaxed">
                {item}
              </li>
            ))}
          </ul>
        </div>
      )}

      <div className="p-5 bg-cn-p-card border border-cn-p-line rounded-cn-p">
        <h3 className="text-sm font-semibold font-sans text-cn-p-ink mb-1">Your application</h3>
        <ApplicationSummary application={application} />
      </div>

      <div className="flex justify-end">
        <button
          type="button"
          onClick={onSubmit}
          disabled={!isComplete || isSubmitting}
          title={isComplete ? "Send for review" : "Finish the checklist above first"}
          className={PRIMARY_BUTTON_CLASS}
        >
          {isSubmitting ? (
            <>
              <Loader2 className="w-3.5 h-3.5 animate-spin" />
              Sending...
            </>
          ) : (
            <>
              <Send className="w-3.5 h-3.5" />
              Submit for review
            </>
          )}
        </button>
      </div>
    </div>
  );
}

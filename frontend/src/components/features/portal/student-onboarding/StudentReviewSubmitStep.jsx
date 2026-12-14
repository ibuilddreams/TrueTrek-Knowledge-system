"use client";

import { AlertCircle, Check, Loader2, Send } from "lucide-react";
import EmailNotConfirmedPanel from "@/components/features/teachers/onboarding/EmailNotConfirmedPanel";
import { PRIMARY_BUTTON_CLASS } from "@/components/features/teachers/onboarding/fieldStyles";
import StudentApplicationSummary from "./StudentApplicationSummary";

/**
 * Step 7 — what the review team will see, and the one button that sends it.
 *
 * The checklist is `missing_requirements` straight from the server, which is
 * also what the submit endpoint refuses on: the screen can never offer a
 * submit the server then rejects, and it can never hide one it would accept.
 */
export default function StudentReviewSubmitStep({
  application,
  onSubmit,
  isSubmitting,
}) {
  const missing = application.missing_requirements || [];
  const isComplete = missing.length === 0;
  // Shown only when the server is actually asking for it — see
  // `EmailNotConfirmedPanel`, which all three applications share.
  //
  // `email_verified` is read off the application rather than the session,
  // which is a snapshot taken at sign-in: somebody who opened the link in
  // another tab a moment ago would otherwise still be told to.
  const needsEmailConfirmation =
    application.email_verification_required === true &&
    application.email_verified === false;

  return (
    <div className="space-y-6">
      {needsEmailConfirmation && (
        <EmailNotConfirmedPanel email={application.student?.email} />
      )}
      {isComplete ? (
        <div className="flex items-start gap-3 rounded-xl border border-cn-p-accent-soft bg-cn-p-ok-bg p-4">
          <Check className="mt-0.5 h-4 w-4 shrink-0 text-cn-p-accent" />
          <p className="text-sm leading-relaxed font-light text-cn-p-accent">
            Your application is complete. Once you send it, it goes to the
            review team and you&apos;ll hear back by email — you can&apos;t
            change it while it&apos;s with them.
          </p>
        </div>
      ) : (
        <div className="rounded-xl border border-cn-p-soft bg-cn-p-soft p-4">
          <div className="mb-2 flex items-center gap-2">
            <AlertCircle className="h-4 w-4 shrink-0 text-cn-p-soft-ink" />
            <p className="font-sans text-sm font-semibold text-cn-p-ink">
              {missing.length} thing{missing.length === 1 ? "" : "s"} still to do
            </p>
          </div>
          <ul className="list-disc space-y-1.5 pl-6 marker:text-cn-p-accent">
            {missing.map((item) => (
              <li
                key={item}
                className="text-sm leading-relaxed font-light text-cn-p-ink-2"
              >
                {item}
              </li>
            ))}
          </ul>
        </div>
      )}

      <div className="rounded-cn-p border border-cn-p-line bg-cn-p-card p-5">
        <h3 className="mb-1 font-sans text-sm font-semibold text-cn-p-ink">
          Your application
        </h3>
        <StudentApplicationSummary application={application} />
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
              <Loader2 className="h-3.5 w-3.5 animate-spin" />
              Sending...
            </>
          ) : (
            <>
              <Send className="h-3.5 w-3.5" />
              Submit for review
            </>
          )}
        </button>
      </div>
    </div>
  );
}

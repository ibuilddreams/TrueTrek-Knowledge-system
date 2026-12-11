"use client";

import { AlertCircle, Check, Loader2, Send } from "lucide-react";
import ApplicationSummary from "./ApplicationSummary";
import EmailNotConfirmedPanel from "./EmailNotConfirmedPanel";
import { PRIMARY_BUTTON_CLASS } from "./fieldStyles";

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
  // Shown only when the server is actually asking for it — see
  // `EmailNotConfirmedPanel`, which all three applications share.
  //
  // `email_verified` is read off the application rather than the session,
  // which is a snapshot taken at sign-in: a teacher who opened the link in
  // another tab a moment ago would otherwise still be told to.
  const needsEmailConfirmation =
    application.email_verification_required === true &&
    application.email_verified === false;

  return (
    <div className="space-y-6">
      {needsEmailConfirmation && (
        <EmailNotConfirmedPanel email={application.teacher?.email} />
      )}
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

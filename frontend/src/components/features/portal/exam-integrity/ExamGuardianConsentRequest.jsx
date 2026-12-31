"use client";

import { CheckCircle2, Loader2, Mail } from "lucide-react";
import { PortalButton } from "../shell/PortalUI";

/**
 * The adult's half of exam consent: ask us to send the link, then wait.
 *
 * Its own file because what it can offer changes completely with whether an
 * adult is on the student's application — and because **"sent" is the only
 * outcome this screen can report**. Whether permission was actually *given*
 * is the parent's to decide in their own inbox, which is the entire point
 * of asking them by email rather than with a checkbox here.
 */
export default function ExamGuardianConsentRequest({ consent, isSending, onSend }) {
  if (consent.guardian_consent_granted) {
    return (
      <p className="m-0 inline-flex items-center gap-1.5 text-[13px] font-semibold text-cn-p-ok">
        <CheckCircle2 aria-hidden="true" className="h-4 w-4" />
        Your parent or guardian has given permission.
      </p>
    );
  }

  if (!consent.guardian_on_file) return null;

  return (
    <div className="flex flex-col gap-2 rounded-xl border border-cn-p-line bg-cn-p-page p-3.5">
      <span className="text-sm font-bold text-cn-p-ink">
        A parent or guardian needs to agree too
      </span>
      <span className="text-[13px] leading-[1.5] text-cn-p-ink-2">
        Because you&apos;re under 18, we ask the adult on your account before
        recording an exam. We&apos;ll email {consent.guardian_email_hint || "them"} a
        link — they only have to open it and press one button.
      </span>
      <PortalButton
        as="button"
        type="button"
        variant="sec"
        size="sm"
        disabled={isSending}
        onClick={onSend}
        className="self-start"
      >
        {isSending ? (
          <Loader2 aria-hidden="true" className="h-3.5 w-3.5 animate-spin" />
        ) : (
          <Mail aria-hidden="true" className="h-3.5 w-3.5" />
        )}
        {consent.guardian_consent_requested_at ? "Send it again" : "Email them the link"}
      </PortalButton>
      {consent.guardian_consent_requested_at && (
        <span className="text-xs text-cn-p-muted">
          Sent. This page will update once they&apos;ve agreed — sending again
          replaces the earlier link.
        </span>
      )}
    </div>
  );
}

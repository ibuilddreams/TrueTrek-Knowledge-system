"use client";

import { useState } from "react";
import { CheckCircle2, Loader2, ShieldCheck } from "lucide-react";
import {
  useAcceptExamConsent,
  useRequestGuardianConsent,
} from "@/hooks/student/useExamIntegrity";
import { PortalButton, PortalPill } from "../shell/PortalUI";
import ExamRuleList from "./ExamRuleList";
import ExamGuardianConsentRequest from "./ExamGuardianConsentRequest";

/**
 * The gate in front of a supervised exam: what it does, and who has to agree.
 *
 * **The student's half and the adult's half are deliberately different
 * shapes**, because they are different kinds of thing. The student ticks a
 * box here, having read the list above it. The adult cannot — a child
 * ticking "my mum says it's fine" is the child's word for it — so their
 * half is a link mailed to the address on the application, and all this
 * screen can do is ask us to send it and then say that it is waiting.
 *
 * What is missing comes from the server (`consent_state`), never recomputed
 * here, so this screen can never offer a Start the server is about to
 * refuse.
 */
export default function ExamConsentPanel({ quizId, conditions, isLoading }) {
  const [hasRead, setHasRead] = useState(false);
  const acceptMutation = useAcceptExamConsent(quizId);
  const requestMutation = useRequestGuardianConsent(quizId);

  if (isLoading) {
    return (
      <div className="flex justify-center py-6" aria-busy="true">
        <Loader2 aria-hidden="true" className="h-5 w-5 animate-spin text-cn-p-muted" />
      </div>
    );
  }

  const consent = conditions?.consent;
  if (!consent) return null;

  const needsStudent =
    consent.student_consent_required && !consent.student_consent_granted;
  const needsGuardian =
    consent.guardian_consent_required && !consent.guardian_consent_granted;

  return (
    <div className="flex flex-col gap-5">
      <div className="flex flex-wrap items-center gap-2">
        <PortalPill tone="blue">
          <ShieldCheck aria-hidden="true" className="h-3 w-3" />
          Supervised exam
        </PortalPill>
        {consent.satisfied && <PortalPill tone="ok">Ready to start</PortalPill>}
      </div>

      <p className="m-0 text-sm leading-[1.6] text-cn-p-ink-2">
        This paper is sat under exam conditions. Here is exactly what that
        means before you begin.
      </p>

      <ExamRuleList policy={conditions.policy} />

      {needsStudent && (
        <label className="flex cursor-pointer items-start gap-2.5 rounded-xl border border-cn-p-line-2 bg-cn-p-card p-3.5">
          <input
            type="checkbox"
            checked={hasRead}
            onChange={(event) => setHasRead(event.target.checked)}
            className="mt-0.5 h-4 w-4 flex-none accent-cn-p-accent"
          />
          <span className="text-[13px] leading-[1.55] text-cn-p-ink-2">
            I&apos;ve read what happens during this exam and I agree to sit it
            under these conditions.
          </span>
        </label>
      )}

      {needsStudent && (
        <PortalButton
          as="button"
          type="button"
          disabled={!hasRead || acceptMutation.isPending}
          onClick={() => acceptMutation.mutate()}
          className="self-start"
        >
          {acceptMutation.isPending && (
            <Loader2 aria-hidden="true" className="h-4 w-4 animate-spin" />
          )}
          Agree and continue
        </PortalButton>
      )}

      {consent.student_consent_granted && (
        <p className="m-0 inline-flex items-center gap-1.5 text-[13px] font-semibold text-cn-p-ok">
          <CheckCircle2 aria-hidden="true" className="h-4 w-4" />
          You&apos;ve agreed to the exam conditions.
        </p>
      )}

      {consent.guardian_consent_required && (
        <ExamGuardianConsentRequest
          consent={consent}
          isSending={requestMutation.isPending}
          onSend={() => requestMutation.mutate()}
        />
      )}

      {!consent.satisfied && consent.missing?.length > 0 && (
        <ul className="m-0 flex list-none flex-col gap-1.5 rounded-xl border border-cn-p-line bg-cn-p-page p-3.5 pl-4">
          {consent.missing.map((item) => (
            <li key={item} className="text-[13px] leading-[1.5] text-cn-p-ink-2">
              • {item}
            </li>
          ))}
        </ul>
      )}

      {needsGuardian && !consent.guardian_on_file && (
        <p className="m-0 text-[13px] leading-[1.5] text-cn-p-bad">
          There&apos;s no parent or guardian on your account for us to ask.
          Your teacher can set this exam without a recording — message them
          and they&apos;ll sort it out.
        </p>
      )}
    </div>
  );
}

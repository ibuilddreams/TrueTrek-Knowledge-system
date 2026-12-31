"use client";

import { useCallback, useEffect, useState } from "react";
import { useSearchParams } from "next/navigation";
import { AlertCircle, CheckCircle2, Loader2, ShieldCheck } from "lucide-react";
import {
  getGuardianConsentRequest,
  grantGuardianConsent,
} from "@/services/examIntegrityService";
import { getApiErrorMessage } from "@/lib/apiErrors";
import {
  EXAM_NON_COLLECTION,
  EXAM_RULES,
  ruleVoice,
} from "@/components/features/portal/exam-integrity/examRules";

/**
 * Where a parent or guardian says yes to their child being recorded.
 *
 * **The one screen in this feature with no account behind it**, and that is
 * the whole point: the link goes to an inbox the student does not control,
 * which is what makes this somebody else's decision rather than the child's
 * word for it. `getGuardianConsentRequest` and `grantGuardianConsent` carry
 * the signed token instead of a session.
 *
 * Unlike `/verify-email`, which confirms **on arrival** because clicking the
 * link is itself the proof, this one asks for a press. Giving permission is
 * a decision, and a decision that happens to somebody because an email
 * client prefetched a URL is not one — so the page describes what is
 * recorded, says what is not, and then offers a button.
 *
 * The rules are read from the student's own `examRules.js` rather than
 * restated here, so the parent is reading exactly what their child agreed
 * to. Two copies of that list is how the two start saying different things.
 */

const CARD =
  "grid gap-6 rounded-cn-lg border border-cn-rule bg-white p-10 shadow-cn-2";
const BADGE = "grid h-14 w-14 place-items-center rounded-full";
const TITLE =
  "text-cn-2xl leading-[1.04] font-extrabold tracking-[-0.035em] text-cn-ink";
const PRIMARY_BUTTON =
  "inline-flex h-[50px] w-full items-center justify-center gap-2 rounded-cn-sm bg-cn-accent px-6 text-cn-base font-semibold text-white no-underline shadow-cn-1 transition-[background-color,transform] duration-150 ease-cn-out enabled:hover:-translate-y-px enabled:hover:bg-cn-accent-2 disabled:opacity-70";

export default function GuardianExamConsentForm() {
  const searchParams = useSearchParams();
  const [uid, setUid] = useState("");
  const [token, setToken] = useState("");
  const [request, setRequest] = useState(null);
  const [status, setStatus] = useState("loading");
  const [error, setError] = useState("");
  const [isSaving, setIsSaving] = useState(false);

  // Read after mount, the `useNextPath` rule this codebase already follows
  // on statically rendered pages.
  useEffect(() => {
    setUid(searchParams.get("uid") || "");
    setToken(searchParams.get("token") || "");
  }, [searchParams]);

  const load = useCallback(async () => {
    if (!uid || !token) {
      setStatus("invalid");
      return;
    }
    try {
      const response = await getGuardianConsentRequest({ uid, token });
      setRequest(response?.data || null);
      setStatus(response?.data?.already_granted ? "granted" : "ready");
    } catch (requestError) {
      setError(
        getApiErrorMessage(
          requestError,
          "This link has expired or has been replaced.",
        ),
      );
      setStatus("invalid");
    }
  }, [token, uid]);

  useEffect(() => {
    if (!uid && !token) return;
    load();
  }, [load, token, uid]);

  async function handleGrant() {
    setIsSaving(true);
    try {
      await grantGuardianConsent({ uid, token });
      setStatus("granted");
    } catch (grantError) {
      setError(
        getApiErrorMessage(grantError, "We couldn't record that just now."),
      );
      setStatus("invalid");
    } finally {
      setIsSaving(false);
    }
  }

  const studentName = request?.student_name || "your child";

  return (
    <section className="py-16">
      <div className="cn-container max-w-[560px]">
        <div className={CARD}>
          {status === "loading" && (
            <div className="flex items-center justify-center py-6" aria-busy="true">
              <Loader2 aria-hidden="true" className="h-6 w-6 animate-spin text-cn-muted" />
            </div>
          )}

          {status === "invalid" && (
            <>
              <span className={`${BADGE} bg-cn-paper-3 text-cn-accent`}>
                <AlertCircle aria-hidden="true" className="h-7 w-7" />
              </span>
              <h1 className={TITLE}>This link isn&apos;t valid any more</h1>
              <p className="m-0 text-cn-base leading-relaxed text-cn-ink-2">
                {error ||
                  "It may have expired, or a newer one may have replaced it."}{" "}
                Ask your child to send a fresh link from their exam screen, and
                it will arrive at this address.
              </p>
            </>
          )}

          {status === "granted" && (
            <>
              <span className={`${BADGE} bg-cn-paper-3 text-cn-accent`}>
                <CheckCircle2 aria-hidden="true" className="h-7 w-7" />
              </span>
              <h1 className={TITLE}>Thank you — permission recorded</h1>
              <p className="m-0 text-cn-base leading-relaxed text-cn-ink-2">
                {studentName} can now sit supervised exams on Cool Nerds. You
                can withdraw this at any time by replying to the email we sent
                you, or by speaking to their teacher.
              </p>
              <p className="m-0 text-cn-sm text-cn-muted">
                There&apos;s nothing else to do, and you don&apos;t need an
                account. You can close this page.
              </p>
            </>
          )}

          {status === "ready" && (
            <>
              <span className={`${BADGE} bg-cn-paper-3 text-cn-accent`}>
                <ShieldCheck aria-hidden="true" className="h-7 w-7" />
              </span>
              <h1 className={TITLE}>Permission for a supervised exam</h1>
              <p className="m-0 text-cn-base leading-relaxed text-cn-ink-2">
                {studentName} has been asked to sit an exam under supervised
                conditions. Before they can, we need your permission. Here is
                exactly what happens while an exam is open.
              </p>

              <ul className="m-0 flex list-none flex-col gap-3 p-0">
                {EXAM_RULES.map((rule) => {
                  const Icon = rule.icon;
                  // The guardian's voice: this page is read by the parent
                  // *about their child*, and the student's second-person
                  // copy would tell them their own screen is recorded.
                  const voice = ruleVoice(rule, { forGuardian: true });
                  return (
                    <li key={rule.key} className="flex items-start gap-3">
                      <span className="mt-0.5 grid h-8 w-8 flex-none place-items-center rounded-cn-sm bg-cn-paper-3 text-cn-accent">
                        <Icon aria-hidden="true" className="h-4 w-4" />
                      </span>
                      <span className="min-w-0">
                        <span className="block text-cn-base font-bold text-cn-ink">
                          {voice.title}
                        </span>
                        <span className="block text-cn-sm leading-relaxed text-cn-ink-2">
                          {voice.detail}
                        </span>
                      </span>
                    </li>
                  );
                })}
              </ul>

              <ul className="m-0 flex list-none flex-col gap-2 rounded-cn-sm bg-cn-paper-3 p-4">
                {EXAM_NON_COLLECTION.map((item) => {
                  const Icon = item.icon;
                  return (
                    <li
                      key={item.text}
                      className="flex items-start gap-2 text-cn-sm leading-relaxed text-cn-ink-2"
                    >
                      <Icon aria-hidden="true" className="mt-0.5 h-4 w-4 flex-none" />
                      <span>{item.guardianText || item.text}</span>
                    </li>
                  );
                })}
              </ul>

              <button
                type="button"
                onClick={handleGrant}
                disabled={isSaving}
                className={PRIMARY_BUTTON}
              >
                {isSaving && (
                  <Loader2 aria-hidden="true" className="h-4 w-4 animate-spin" />
                )}
                I give permission
              </button>

              <p className="m-0 text-cn-sm leading-relaxed text-cn-muted">
                If you&apos;d rather they weren&apos;t recorded, simply close
                this page — nothing happens, and their teacher can set the exam
                without it.
              </p>
            </>
          )}
        </div>
      </div>
    </section>
  );
}

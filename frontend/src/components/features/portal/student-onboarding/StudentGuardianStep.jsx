"use client";

import { useState } from "react";
import { useMutation, useQueryClient } from "@tanstack/react-query";
import { ShieldCheck, Users } from "lucide-react";
import {
  addStudentGuardian,
  deleteStudentGuardian,
  updateStudentGuardian,
} from "@/services/studentOnboardingService";
import { getApiErrorMessage } from "@/lib/apiErrors";
import { toastError, toastSuccess } from "@/lib/toast";
import {
  AGE_OF_MAJORITY,
  GUARDIAN_CONSENT_DECLARATION,
  MAX_GUARDIANS,
} from "@/constants/studentOnboarding";
import EmptyState from "@/components/ui/EmptyState";
import {
  ERROR_CLASS,
  LABEL_CLASS,
} from "@/components/features/teachers/onboarding/fieldStyles";
import StudentGuardianForm from "./StudentGuardianForm";
import StudentGuardianRow from "./StudentGuardianRow";

/**
 * Step 4 — the parent or guardian behind the applicant.
 *
 * **The step neither sibling application has**, and the reason this is a third
 * application rather than a checkbox on one of theirs. A teacher is an adult
 * vouching for themselves and an advisor is an adult being vetted; a student
 * may be nine years old, and who is responsible for them is not a question the
 * applicant can answer alone.
 *
 * It is also **the only conditional step in any of the three**: required while
 * the applicant is under eighteen, offered and never demanded once they are
 * over it. The screen says which of the two it is rather than showing the same
 * words to both, because "required" over an optional section and "optional"
 * over a required one are each their own kind of wrong.
 *
 * Like the documents step and unlike the rest of the wizard, the entries write
 * as they go rather than on Continue: each is its own request, so there is
 * nothing for the step save to batch. The consent tick is the exception — it
 * belongs to the application rather than to any one guardian, so the wizard
 * saves it with the step.
 *
 * **Since Dec 2026 this step also carries a minor's identity evidence.** The
 * adult ticks their own confirmation, attaches their own photo ID and writes
 * a line to the review team (`StudentGuardianForm`, `requireIdentity`), and
 * the applicant is asked for no document at all. The application used to ask
 * a child for proof of enrollment instead, which answered the wrong question:
 * a nine-year-old has no government ID, and a school record proves nothing
 * about who is standing behind them.
 */
export default function StudentGuardianStep({
  guardians = [],
  queryKey,
  disabled,
  isMinor,
  studentEmail,
  diditEnabled = false,
  consentAccepted,
  consentError,
  onConsentChange,
}) {
  const queryClient = useQueryClient();
  const [savingId, setSavingId] = useState(null);
  const [deletingId, setDeletingId] = useState(null);

  const invalidate = () => queryClient.invalidateQueries({ queryKey });

  const addMutation = useMutation({ mutationFn: addStudentGuardian });
  const updateMutation = useMutation({
    mutationFn: ({ id, payload }) => updateStudentGuardian(id, payload),
  });
  const deleteMutation = useMutation({ mutationFn: deleteStudentGuardian });

  const handleAdd = async (payload) => {
    try {
      await addMutation.mutateAsync(payload);
      await invalidate();
      toastSuccess("Added.");
      return true;
    } catch (error) {
      toastError(getApiErrorMessage(error, "Unable to add that person."));
      return false;
    }
  };

  const handleMakePrimary = async (guardian) => {
    setSavingId(guardian.id);
    try {
      await updateMutation.mutateAsync({
        id: guardian.id,
        payload: { is_primary: true },
      });
      await invalidate();
    } catch (error) {
      toastError(getApiErrorMessage(error, "Unable to save that change."));
    } finally {
      setSavingId(null);
    }
  };

  const handleDelete = async (guardian) => {
    setDeletingId(guardian.id);
    try {
      await deleteMutation.mutateAsync(guardian.id);
      await invalidate();
      toastSuccess("Removed.");
    } catch (error) {
      toastError(getApiErrorMessage(error, "Unable to remove that person."));
    } finally {
      setDeletingId(null);
    }
  };

  const isFull = guardians.length >= MAX_GUARDIANS;

  return (
    <div className="space-y-5">
      <p className="text-sm leading-relaxed font-light text-cn-p-ink-2">
        {isMinor ? (
          <>
            Everyone under {AGE_OF_MAJORITY} needs a parent, guardian or
            responsible adult on their application, so{" "}
            <strong className="font-semibold text-cn-p-ink">
              at least one is required here
            </strong>
            . It isn&apos;t a sign anything is wrong — it&apos;s the same for
            every applicant your age. They&apos;ll get the emails about your
            application too.
          </>
        ) : (
          <>
            You&apos;re {AGE_OF_MAJORITY} or over, so this step is{" "}
            <strong className="font-semibold text-cn-p-ink">optional</strong>.
            Add somebody if you&apos;d like them kept in the loop — they&apos;ll
            get the emails about your application as well as you.
          </>
        )}
      </p>

      {guardians.length > 0 ? (
        <ul className="space-y-3">
          {guardians.map((guardian) => (
            <StudentGuardianRow
              key={guardian.id}
              guardian={guardian}
              onMakePrimary={handleMakePrimary}
              onDelete={handleDelete}
              isSaving={savingId === guardian.id}
              isDeleting={deletingId === guardian.id}
              diditEnabled={diditEnabled && isMinor}
              onDiditUpdated={invalidate}
            />
          ))}
        </ul>
      ) : (
        <EmptyState
          tone="portal"
          icon={Users}
          label="Nobody added yet."
          description={
            isMinor
              ? "Add your parent or guardian below, with them."
              : "Add somebody below if you'd like them kept in the loop."
          }
          compact
        />
      )}

      {/* Said before the form rather than discovered inside it: for a minor
          this step needs the adult in the room, and somebody filling it in on
          a bus should find that out now rather than after typing an email
          address. It is also where the student's own documents went — this
          application used to ask a child for proof of enrollment, which
          answered the wrong question. */}
      {isMinor && (
        <div className="flex items-start gap-3 rounded-xl border border-cn-p-accent-soft bg-cn-p-soft p-4">
          <ShieldCheck className="mt-0.5 h-4 w-4 shrink-0 text-cn-p-soft-ink" />
          <p className="text-[13px] leading-relaxed font-light text-cn-p-ink-2">
            <strong className="font-semibold text-cn-p-ink">
              Do this part with your parent or guardian sitting with you.
            </strong>{" "}
            {diditEnabled
              ? "They tick a confirmation themselves, verify their ID on a phone or webcam, and write a line to the review team. Children are not asked for an ID — and it means "
              : "They tick a confirmation themselves, attach the front and back of their own ID or driver's license, record a short face video, and write a line to the review team. A reviewer checks that the face and the ID agree — and it means "}
            <strong className="font-semibold text-cn-p-ink">
              you don&apos;t have to send any documents of your own
            </strong>
            .
          </p>
        </div>
      )}

      {isFull ? (
        <p className="rounded-xl border border-cn-p-line bg-cn-p-page p-4 text-center text-xs text-cn-p-ink-2">
          You have reached the limit of {MAX_GUARDIANS}. Remove one to add
          another.
        </p>
      ) : (
        <StudentGuardianForm
          onAdd={handleAdd}
          isAdding={addMutation.isPending}
          disabled={disabled}
          studentEmail={studentEmail}
          requireIdentity={isMinor}
          diditEnabled={diditEnabled}
        />
      )}

      {/* Only an applicant who needs a guardian is asked to confirm one
          agreed. Asking an adult applicant would be asking them to sign for
          somebody who is not part of their application. */}
      {isMinor && (
        <div className="space-y-3 rounded-cn-p border border-cn-p-accent-soft bg-cn-p-soft p-5">
          <div className="flex items-center gap-2">
            <ShieldCheck className="h-4 w-4 text-cn-p-soft-ink" />
            <h3 className="font-sans text-sm font-semibold text-cn-p-ink">
              Their agreement <span className="text-cn-p-warn">*</span>
            </h3>
          </div>

          {/* Said plainly, because it is the one claim this application must
              not overstate: a checkbox cannot tell who ticked it. What makes
              it worth having is the real address above, which the server
              refuses to let match the applicant's own. */}
          <p className="text-[13px] leading-relaxed font-light text-cn-p-ink-2">
            Show this application to the person you added before you tick this.
            We know a box on a screen can&apos;t tell us who ticked it, which is
            why we ask for their own email address — the review team may write
            to them and check.
          </p>

          <div className="rounded-xl border border-cn-p-line bg-cn-p-card p-4">
            <span className={LABEL_CLASS}>Your confirmation</span>
            <label className="flex cursor-pointer items-start gap-3 text-sm leading-relaxed font-light text-cn-p-ink">
              <input
                type="checkbox"
                checked={Boolean(consentAccepted)}
                onChange={(event) => onConsentChange(event.target.checked)}
                disabled={disabled || guardians.length === 0}
                className="mt-0.5 h-4 w-4 shrink-0 accent-cn-p-accent"
              />
              <span>{GUARDIAN_CONSENT_DECLARATION}</span>
            </label>
            {consentError ? (
              <p className={ERROR_CLASS}>{consentError}</p>
            ) : (
              guardians.length === 0 && (
                <p className="mt-1.5 text-[11px] text-cn-p-ink-2">
                  Add your parent or guardian above first.
                </p>
              )
            )}
          </div>
        </div>
      )}
    </div>
  );
}

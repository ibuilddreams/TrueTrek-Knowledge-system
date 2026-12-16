"use client";

import { useState } from "react";
import { useMutation, useQueryClient } from "@tanstack/react-query";
import { FileText, ShieldCheck } from "lucide-react";
import {
  deleteStudentDocument,
  updateStudentDocument,
  uploadStudentDocument,
} from "@/services/studentOnboardingService";
import { getApiErrorMessage } from "@/lib/apiErrors";
import { toastError, toastSuccess } from "@/lib/toast";
import {
  DOCUMENT_TYPE_OPTIONS,
  ID_ISSUER_GROUPS,
  MAX_DOCUMENTS,
} from "@/constants/studentOnboarding";
import EmptyState from "@/components/ui/EmptyState";
import CredentialUploadForm from "@/components/features/teachers/onboarding/CredentialUploadForm";
import StudentDocumentRow from "./StudentDocumentRow";

/**
 * Step 5 — **one document, and only from an applicant over eighteen**: their
 * government ID or driver's license.
 *
 * This used to ask every applicant for proof of enrollment or a transcript,
 * and that answered the wrong question twice over (Dec 2026). What a reviewer
 * is deciding here is whether this is a real person who is who they say they
 * are — not whether they are enrolled somewhere, which the applicant has
 * already told us on step two and which a school record from another country
 * proves to nobody reading it. And a minor has no government ID at all, which
 * is why their half of the evidence sits on the adult behind them instead
 * (`StudentGuardianForm`) and this step asks them for nothing.
 *
 * The step is still *shown* to a minor rather than skipped, and says so in
 * words. A step that silently vanished would read as one the applicant had
 * somehow failed to reach, and the rail counts seven either way.
 *
 * `CredentialUploadForm` is the teacher application's own component, reused
 * rather than reimplemented: an ID and a degree certificate are the same
 * uploading problem, and what a reviewer may open is decided in one place
 * (`lib/fileTypes.js` and `teacher_onboarding/validators.py`). What differs is
 * the list of kinds and the words on two of its fields, so those are props.
 *
 * Unlike most steps, this one writes as it goes rather than on Continue: a
 * file upload is its own request, so there is nothing for the wizard's save to
 * batch.
 *
 * **Edit** reuses the same upload form prefilled, so a mistake is corrected
 * without deleting the row and creating it again from scratch.
 */
export default function StudentDocumentsStep({
  documents = [],
  queryKey,
  disabled,
  isMinor = false,
}) {
  const queryClient = useQueryClient();
  const [deletingId, setDeletingId] = useState(null);
  const [editing, setEditing] = useState(null);

  const invalidate = () => queryClient.invalidateQueries({ queryKey });

  const uploadMutation = useMutation({ mutationFn: uploadStudentDocument });
  const updateMutation = useMutation({
    mutationFn: ({ id, payload }) => updateStudentDocument(id, payload),
  });
  const deleteMutation = useMutation({ mutationFn: deleteStudentDocument });

  const isSaving = uploadMutation.isPending || updateMutation.isPending;

  const handleUpload = async (payload) => {
    try {
      if (editing) {
        await updateMutation.mutateAsync({ id: editing.id, payload });
        await invalidate();
        toastSuccess("Document updated.");
        setEditing(null);
        return true;
      }
      await uploadMutation.mutateAsync(payload);
      await invalidate();
      toastSuccess("Document added.");
      return true;
    } catch (error) {
      toastError(
        getApiErrorMessage(
          error,
          editing ? "Unable to update that document." : "Unable to upload that document.",
        ),
      );
      return false;
    }
  };

  const handleDelete = async (document) => {
    setDeletingId(document.id);
    try {
      await deleteMutation.mutateAsync(document.id);
      await invalidate();
      toastSuccess("Document removed.");
      if (editing?.id === document.id) setEditing(null);
    } catch (error) {
      toastError(getApiErrorMessage(error, "Unable to remove that document."));
    } finally {
      setDeletingId(null);
    }
  };

  const isFull = documents.length >= MAX_DOCUMENTS;
  const showForm = Boolean(editing) || !isFull;

  return (
    <div className="space-y-5">
      {isMinor ? (
        <div className="flex items-start gap-3 rounded-xl border border-cn-p-accent-soft bg-cn-p-soft p-4">
          <ShieldCheck className="mt-0.5 h-4 w-4 shrink-0 text-cn-p-soft-ink" />
          <p className="text-[13px] leading-relaxed font-light text-cn-p-ink-2">
            <strong className="font-semibold text-cn-p-ink">
              There&apos;s nothing for you to upload here.
            </strong>{" "}
            Your parent or guardian attached their ID on the step before, and
            that is the only identity document we need for an applicant under
            eighteen. No school records, no report cards, nothing else.
            Carry on to the next step.
          </p>
        </div>
      ) : (
        <p className="text-sm leading-relaxed font-light text-cn-p-ink-2">
          Upload{" "}
          <strong className="font-semibold text-cn-p-ink">
            a photo of your government ID or driver&apos;s license
          </strong>
          . That is the only document we ask for — no school records, no
          transcripts, nothing else. A clear photo taken on a phone is fine,
          as long as your name and the photograph are readable.
        </p>
      )}

      {documents.length > 0 ? (
        <ul className="space-y-3">
          {documents.map((document) => (
            <StudentDocumentRow
              key={document.id}
              document={document}
              onEdit={setEditing}
              onDelete={handleDelete}
              isDeleting={deletingId === document.id}
            />
          ))}
        </ul>
      ) : (
        !isMinor && (
          <EmptyState
            tone="portal"
            icon={FileText}
            label="No ID yet."
            description="Add a photo of your government ID or driver's license below."
            compact
          />
        )
      )}

      {!showForm ? (
        <p className="rounded-xl border border-cn-p-line bg-cn-p-page p-4 text-center text-xs text-cn-p-ink-2">
          You have reached the limit of {MAX_DOCUMENTS} documents. Remove one to
          add another.
        </p>
      ) : (
        // Still offered to a minor, below the note saying nothing is needed:
        // an applicant who wants to attach something is not refused, and a
        // form that disappeared would make the note look like a refusal.
        // Edit maps `document_type` onto the form's `credential_type` field.
        <CredentialUploadForm
          key={editing ? `edit-${editing.id}` : "add"}
          initial={
            editing
              ? {
                  ...editing,
                  credential_type: editing.document_type,
                }
              : null
          }
          onCancel={editing ? () => setEditing(null) : undefined}
          onUpload={handleUpload}
          isUploading={isSaving}
          disabled={disabled}
          typeOptions={DOCUMENT_TYPE_OPTIONS}
          titlePlaceholder="e.g. Driver's license"
          institutionLabel="Issued by"
          // Picked from a list rather than typed. This is the only one of the
          // three applications where that is possible — see
          // `ID_ISSUER_GROUPS` — and it is also the one with the youngest
          // applicants, who are least likely to know that "GA", "Georgia" and
          // "State of Georgia" are supposed to be the same answer.
          institutionOptions={ID_ISSUER_GROUPS}
          institutionOtherLabel="Somewhere else"
          institutionOtherPlaceholder="e.g. Ontario, Canada"
          // "Year issued" rather than "Expires", because the year list behind
          // it stops at this year + 1 on both the form and the server
          // (`validate_year_awarded`) — an expiry four years out would not be
          // on it, which is not an error anybody could act on.
          yearLabel="Year issued"
        />
      )}
    </div>
  );
}

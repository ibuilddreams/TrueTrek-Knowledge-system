"use client";

import { useState } from "react";
import { useMutation, useQueryClient } from "@tanstack/react-query";
import { FileText, ShieldCheck } from "lucide-react";
import {
  deleteStudentDocument,
  updateStudentDocument,
  uploadStudentDocument,
  verifyStudentIdSides,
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
 * Step 5 — **ID front and back, and only from an applicant over eighteen**.
 *
 * Phone photos of both sides of a government ID, driver's license or passport
 * — the same shape a parent uploads on the guardian step. The next step's
 * face video is what a reviewer checks against this card. A minor has no
 * government ID, so their half sits on the adult behind them instead
 * (`StudentGuardianForm`) and this step asks them for nothing.
 *
 * The step is still *shown* to a minor rather than skipped, and says so in
 * words. A step that silently vanished would read as one the applicant had
 * somehow failed to reach, and the rail counts seven either way.
 *
 * `CredentialUploadForm` is reused with `requireBackSide` so the front/back
 * UI matches the parent form's upload pattern without a second component.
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
        setEditing(null);
      } else {
        await uploadMutation.mutateAsync(payload);
      }
      await invalidate();

      // Adults: Gemini must confirm front+back are the same card before the
      // next step unlocks the camera. Stored files are reused server-side.
      if (!isMinor) {
        try {
          await verifyStudentIdSides();
          await invalidate();
          toastSuccess(
            "ID front and back match. You can open the camera on the next step.",
          );
        } catch (error) {
          toastError(
            getApiErrorMessage(
              error,
              "Front and back must be the same ID card. Upload both sides of one card.",
            ),
          );
          return false;
        }
      } else {
        toastSuccess(editing ? "Document updated." : "Document added.");
      }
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
            the front and back of your government ID, driver&apos;s license or
            passport
          </strong>
          . Clear photos taken on a phone are fine. Both sides must be the same
          card before the next step unlocks the camera, and your face must match
          the photo on the front — no school records, no transcripts, nothing
          else.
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
            description="Add front and back photos of your government ID, driver's license or passport below."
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
          institutionOptions={ID_ISSUER_GROUPS}
          institutionOtherLabel="Somewhere else"
          institutionOtherPlaceholder="e.g. Ontario, Canada"
          yearLabel="Year issued"
          requireBackSide={!isMinor}
        />
      )}
    </div>
  );
}

"use client";

import { useState } from "react";
import { useMutation, useQueryClient } from "@tanstack/react-query";
import { FileText } from "lucide-react";
import {
  deleteTeacherCredential,
  updateTeacherCredential,
  uploadTeacherCredential,
} from "@/services/teacherOnboardingService";
import { getApiErrorMessage } from "@/lib/apiErrors";
import { toastError, toastSuccess } from "@/lib/toast";
import { MAX_CREDENTIALS } from "@/constants/teacherOnboarding";
import EmptyState from "@/components/ui/EmptyState";
import CredentialRow from "./CredentialRow";
import CredentialUploadForm from "./CredentialUploadForm";

/**
  * Step 4 — supporting documents.
   *
   * For now any successfully uploaded supported file satisfies the step; the
   * older degree-or-resume type gate is off. Types still help a reviewer sort
   * what they are looking at.
   *
   * Unlike the other steps, this one writes as it goes rather than on Continue:
   * a file upload is its own request, so there is nothing for the wizard's save
   * to batch. Both mutations invalidate the application query, which is what the
   * list below (and the review step's checklist) re-reads.
   *
   * **Edit** reuses the same upload form prefilled, so a mistake is corrected
   * without deleting the row and creating it again from scratch.
   */
export default function CredentialsStep({ credentials = [], queryKey, disabled }) {
  const queryClient = useQueryClient();
  const [deletingId, setDeletingId] = useState(null);
  const [editing, setEditing] = useState(null);

  const invalidate = () => queryClient.invalidateQueries({ queryKey });

  const uploadMutation = useMutation({ mutationFn: uploadTeacherCredential });
  const updateMutation = useMutation({
    mutationFn: ({ id, payload }) => updateTeacherCredential(id, payload),
  });
  const deleteMutation = useMutation({ mutationFn: deleteTeacherCredential });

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

  const handleDelete = async (credential) => {
    setDeletingId(credential.id);
    try {
      await deleteMutation.mutateAsync(credential.id);
      await invalidate();
      toastSuccess("Document removed.");
      if (editing?.id === credential.id) setEditing(null);
    } catch (error) {
      toastError(getApiErrorMessage(error, "Unable to remove that document."));
    } finally {
      setDeletingId(null);
    }
  };

  const isFull = credentials.length >= MAX_CREDENTIALS;
  // Editing an existing row must still show the form even at the cap — the
  // limit is on *adding*, not on correcting what is already attached.
  const showForm = Boolean(editing) || !isFull;

  return (
    <div className="space-y-5">
      <p className="text-sm text-cn-p-ink-2 font-light leading-relaxed">
        Upload <strong className="font-semibold text-cn-p-ink">at least one supporting
        document</strong> — a degree, resume, licence, certification or award all count.
        You can add up to {MAX_CREDENTIALS}, and a clear photo of a certificate is as good
        as a scan.
      </p>

      {credentials.length > 0 ? (
        <ul className="space-y-3">
          {credentials.map((credential) => (
            <CredentialRow
              key={credential.id}
              credential={credential}
              onEdit={setEditing}
              onDelete={handleDelete}
              isDeleting={deletingId === credential.id}
            />
          ))}
        </ul>
      ) : (
        <EmptyState tone="portal"
          icon={FileText}
          label="No documents yet."
          description="Add a supporting document below."
          compact
        />
      )}

      {!showForm ? (
        <p className="text-xs text-cn-p-ink-2 text-center p-4 bg-cn-p-page border border-cn-p-line rounded-xl">
          You have reached the limit of {MAX_CREDENTIALS} documents. Remove one to add another.
        </p>
      ) : (
        <CredentialUploadForm
          key={editing ? `edit-${editing.id}` : "add"}
          initial={editing}
          onCancel={editing ? () => setEditing(null) : undefined}
          onUpload={handleUpload}
          isUploading={isSaving}
          disabled={disabled}
        />
      )}
    </div>
  );
}

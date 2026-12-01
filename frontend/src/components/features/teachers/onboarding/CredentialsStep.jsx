"use client";

import { useState } from "react";
import { useMutation, useQueryClient } from "@tanstack/react-query";
import { FileText } from "lucide-react";
import {
  deleteTeacherCredential,
  uploadTeacherCredential,
} from "@/services/teacherOnboardingService";
import { getApiErrorMessage } from "@/lib/apiErrors";
import { toastError, toastSuccess } from "@/lib/toast";
import { MAX_CREDENTIALS } from "@/constants/teacherOnboarding";
import EmptyState from "@/components/ui/EmptyState";
import CredentialRow from "./CredentialRow";
import CredentialUploadForm from "./CredentialUploadForm";

/**
  * Step 4 — the documents: a degree certificate or a resume, plus anything
  * else worth attaching.
   *
   * Unlike the other steps, this one writes as it goes rather than on Continue:
   * a file upload is its own request, so there is nothing for the wizard's save
   * to batch. Both mutations invalidate the application query, which is what the
   * list below (and the review step's checklist) re-reads.
   */
export default function CredentialsStep({ credentials = [], queryKey, disabled }) {
  const queryClient = useQueryClient();
  const [deletingId, setDeletingId] = useState(null);

  const invalidate = () => queryClient.invalidateQueries({ queryKey });

  const uploadMutation = useMutation({ mutationFn: uploadTeacherCredential });
  const deleteMutation = useMutation({ mutationFn: deleteTeacherCredential });

  const handleUpload = async (payload) => {
    try {
      await uploadMutation.mutateAsync(payload);
      await invalidate();
      toastSuccess("Document added.");
      return true;
    } catch (error) {
      toastError(getApiErrorMessage(error, "Unable to upload that document."));
      return false;
    }
  };

  const handleDelete = async (credential) => {
    setDeletingId(credential.id);
    try {
      await deleteMutation.mutateAsync(credential.id);
      await invalidate();
      toastSuccess("Document removed.");
    } catch (error) {
      toastError(getApiErrorMessage(error, "Unable to remove that document."));
    } finally {
      setDeletingId(null);
    }
  };

  const isFull = credentials.length >= MAX_CREDENTIALS;

  return (
    <div className="space-y-5">
      <p className="text-sm text-cn-p-ink-2 font-light leading-relaxed">
        Upload <strong className="font-semibold text-cn-p-ink">your degree certificate or
        your resume</strong> — either one satisfies the application, and both is better. A
        teaching licence, a certification or an award is worth attaching alongside it, but
        none of those can stand in for the first two. You can add up to {MAX_CREDENTIALS},
        and a clear photo of a certificate is as good as a scan.
      </p>

      {credentials.length > 0 ? (
        <ul className="space-y-3">
          {credentials.map((credential) => (
            <CredentialRow
              key={credential.id}
              credential={credential}
              onDelete={handleDelete}
              isDeleting={deletingId === credential.id}
            />
          ))}
        </ul>
      ) : (
        <EmptyState tone="portal"
          icon={FileText}
          label="No documents yet."
          description="Add your degree certificate or your resume below."
          compact
        />
      )}

      {isFull ? (
        <p className="text-xs text-cn-p-ink-2 text-center p-4 bg-cn-p-page border border-cn-p-line rounded-xl">
          You have reached the limit of {MAX_CREDENTIALS} documents. Remove one to add another.
        </p>
      ) : (
        <CredentialUploadForm
          onUpload={handleUpload}
          isUploading={uploadMutation.isPending}
          disabled={disabled}
        />
      )}
    </div>
  );
}

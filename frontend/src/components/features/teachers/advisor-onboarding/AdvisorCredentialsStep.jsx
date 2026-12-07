"use client";

import { useState } from "react";
import { useMutation, useQueryClient } from "@tanstack/react-query";
import { FileText } from "lucide-react";
import {
  deleteAdvisorCredential,
  uploadAdvisorCredential,
} from "@/services/advisorOnboardingService";
import { getApiErrorMessage } from "@/lib/apiErrors";
import { toastError, toastSuccess } from "@/lib/toast";
import {
  CREDENTIAL_TYPE_OPTIONS,
  MAX_CREDENTIALS,
} from "@/constants/advisorOnboarding";
import EmptyState from "@/components/ui/EmptyState";
import CredentialRow from "../onboarding/CredentialRow";
import CredentialUploadForm from "../onboarding/CredentialUploadForm";

/**
 * Step 4 — the documents: a professional licence or a resume, plus anything
 * else worth attaching.
 *
 * `CredentialRow` and `CredentialUploadForm` are the teacher application's own
 * components, reused rather than reimplemented: a licence and a degree
 * certificate are the same rendering problem, and what a reviewer may open is
 * decided in one place (`lib/fileTypes.js` and
 * `teacher_onboarding/validators.py`). What differs is the list of kinds, so
 * the form takes it as a prop.
 *
 * Unlike most steps, this one writes as it goes rather than on Continue: a
 * file upload is its own request, so there is nothing for the wizard's save to
 * batch.
 */
export default function AdvisorCredentialsStep({ credentials = [], queryKey, disabled }) {
  const queryClient = useQueryClient();
  const [deletingId, setDeletingId] = useState(null);

  const invalidate = () => queryClient.invalidateQueries({ queryKey });

  const uploadMutation = useMutation({ mutationFn: uploadAdvisorCredential });
  const deleteMutation = useMutation({ mutationFn: deleteAdvisorCredential });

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
      <p className="text-sm leading-relaxed font-light text-cn-p-ink-2">
        Upload{" "}
        <strong className="font-semibold text-cn-p-ink">
          your professional licence or your resume
        </strong>{" "}
        — either one satisfies the application, and both is better. A degree, a
        certification or an award is worth attaching alongside, but none of those can
        stand in for the first two: what matters here is either a regulator vouching for
        you now, or a career that shows the work.
      </p>

      <p className="rounded-xl border border-cn-p-line bg-cn-p-page p-4 text-[13px] leading-relaxed font-light text-cn-p-ink-2">
        <strong className="font-semibold text-cn-p-ink">
          A background check is welcome and is never required.
        </strong>{" "}
        What one is called, who may run it and whether your profession needs one at all
        differ completely by country and regulator, so we don&apos;t ask for a document
        that may not exist where you live. If you hold a current one, attach it — the
        review team reads it.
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
        <EmptyState
          tone="portal"
          icon={FileText}
          label="No documents yet."
          description="Add your professional licence or your resume below."
          compact
        />
      )}

      {isFull ? (
        <p className="rounded-xl border border-cn-p-line bg-cn-p-page p-4 text-center text-xs text-cn-p-ink-2">
          You have reached the limit of {MAX_CREDENTIALS} documents. Remove one to add
          another.
        </p>
      ) : (
        <CredentialUploadForm
          onUpload={handleUpload}
          isUploading={uploadMutation.isPending}
          disabled={disabled}
          typeOptions={CREDENTIAL_TYPE_OPTIONS}
          titlePlaceholder="e.g. State bar admission"
        />
      )}
    </div>
  );
}

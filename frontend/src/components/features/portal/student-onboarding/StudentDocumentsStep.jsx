"use client";

import { useState } from "react";
import { useMutation, useQueryClient } from "@tanstack/react-query";
import { FileText } from "lucide-react";
import {
  deleteStudentDocument,
  uploadStudentDocument,
} from "@/services/studentOnboardingService";
import { getApiErrorMessage } from "@/lib/apiErrors";
import { toastError, toastSuccess } from "@/lib/toast";
import {
  DOCUMENT_TYPE_OPTIONS,
  MAX_DOCUMENTS,
} from "@/constants/studentOnboarding";
import EmptyState from "@/components/ui/EmptyState";
import CredentialUploadForm from "@/components/features/teachers/onboarding/CredentialUploadForm";
import StudentDocumentRow from "./StudentDocumentRow";

/**
 * Step 5 — the documents: proof of enrollment or a transcript, plus anything
 * else worth attaching.
 *
 * `CredentialUploadForm` is the teacher application's own component, reused
 * rather than reimplemented: a school ID and a degree certificate are the same
 * uploading problem, and what a reviewer may open is decided in one place
 * (`lib/fileTypes.js` and `teacher_onboarding/validators.py`). What differs is
 * the list of kinds and the words on two of its fields, so those are props.
 *
 * Unlike most steps, this one writes as it goes rather than on Continue: a
 * file upload is its own request, so there is nothing for the wizard's save to
 * batch.
 */
export default function StudentDocumentsStep({ documents = [], queryKey, disabled }) {
  const queryClient = useQueryClient();
  const [deletingId, setDeletingId] = useState(null);

  const invalidate = () => queryClient.invalidateQueries({ queryKey });

  const uploadMutation = useMutation({ mutationFn: uploadStudentDocument });
  const deleteMutation = useMutation({ mutationFn: deleteStudentDocument });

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

  const handleDelete = async (document) => {
    setDeletingId(document.id);
    try {
      await deleteMutation.mutateAsync(document.id);
      await invalidate();
      toastSuccess("Document removed.");
    } catch (error) {
      toastError(getApiErrorMessage(error, "Unable to remove that document."));
    } finally {
      setDeletingId(null);
    }
  };

  const isFull = documents.length >= MAX_DOCUMENTS;

  return (
    <div className="space-y-5">
      <p className="text-sm leading-relaxed font-light text-cn-p-ink-2">
        Upload{" "}
        <strong className="font-semibold text-cn-p-ink">
          proof of enrollment or a transcript
        </strong>{" "}
        — either one is enough, and a clear photo of your school ID or your last
        report card counts. All we&apos;re checking is that you&apos;re at the
        school and in the year you told us.
      </p>

      {/* Said out loud, because a step that invites a letter without saying
          this reads as a step that expects one — and a reader who does not
          know an adult willing to write one would take that as a reason not to
          apply. The advantage is unevenly distributed, not earned (CN-603,
          CN-307). */}
      <p className="rounded-xl border border-cn-p-line bg-cn-p-page p-4 text-[13px] leading-relaxed font-light text-cn-p-ink-2">
        <strong className="font-semibold text-cn-p-ink">
          A letter of recommendation is welcome and is never required.
        </strong>{" "}
        Not everybody has a coach or a teacher who writes them, and that has
        nothing to do with how good an applicant you are. If you have one,
        attach it — the review team reads it.
      </p>

      {documents.length > 0 ? (
        <ul className="space-y-3">
          {documents.map((document) => (
            <StudentDocumentRow
              key={document.id}
              document={document}
              onDelete={handleDelete}
              isDeleting={deletingId === document.id}
            />
          ))}
        </ul>
      ) : (
        <EmptyState
          tone="portal"
          icon={FileText}
          label="No documents yet."
          description="Add proof of enrollment or a transcript below."
          compact
        />
      )}

      {isFull ? (
        <p className="rounded-xl border border-cn-p-line bg-cn-p-page p-4 text-center text-xs text-cn-p-ink-2">
          You have reached the limit of {MAX_DOCUMENTS} documents. Remove one to
          add another.
        </p>
      ) : (
        <CredentialUploadForm
          onUpload={handleUpload}
          isUploading={uploadMutation.isPending}
          disabled={disabled}
          typeOptions={DOCUMENT_TYPE_OPTIONS}
          titlePlaceholder="e.g. School ID card"
          institutionLabel="School or organization"
          institutionPlaceholder="e.g. Westview High School"
          yearLabel="Year"
        />
      )}
    </div>
  );
}

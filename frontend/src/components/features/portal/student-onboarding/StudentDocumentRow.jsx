"use client";

import { useMemo, useState } from "react";
import { ChevronDown, ChevronUp } from "lucide-react";
import CredentialRow from "@/components/features/teachers/onboarding/CredentialRow";
import CredentialPreview from "@/components/features/teachers/onboarding/CredentialPreview";

/**
 * One uploaded document on a student's application.
 *
 * **A wrapper rather than a third copy of the row.** A school ID, a degree
 * certificate and a professional licence are the same rendering problem — a
 * file a human reviewer opens — and `CredentialRow` already solves it for the
 * front. Government IDs also carry a back photo; that opens below the row so
 * CredentialRow itself stays shared with teacher/advisor.
 */
export default function StudentDocumentRow({
  document,
  onEdit,
  onDelete,
  isDeleting = false,
  readOnly = false,
}) {
  const [backOpen, setBackOpen] = useState(false);
  const credential = useMemo(
    () => ({
      ...document,
      credential_type: document.document_type,
      credential_type_display: document.has_document_back
        ? `${document.document_type_display} (front & back)`
        : document.document_type_display,
    }),
    [document],
  );

  return (
    <div className="space-y-2">
      <CredentialRow
        credential={credential}
        onEdit={onEdit ? () => onEdit(document) : undefined}
        onDelete={onDelete ? () => onDelete(document) : undefined}
        isDeleting={isDeleting}
        readOnly={readOnly}
      />
      {document.document_back_url && (
        <div className="pl-1">
          <button
            type="button"
            onClick={() => setBackOpen((open) => !open)}
            aria-expanded={backOpen}
            className="inline-flex h-7 items-center gap-1.5 rounded-lg border border-cn-p-line bg-cn-p-card px-2.5 text-[11px] font-semibold text-cn-p-ink-2 transition hover:border-cn-p-accent hover:text-cn-p-accent"
          >
            {backOpen ? "Hide back" : "View ID back"}
            {backOpen ? (
              <ChevronUp className="h-3 w-3" />
            ) : (
              <ChevronDown className="h-3 w-3" />
            )}
          </button>
          {backOpen && (
            <div className="mt-2 rounded-xl border border-cn-p-line bg-cn-p-card p-2.5">
              <CredentialPreview
                url={document.document_back_url}
                title={`${document.title} — back`}
                originalName={document.document_back_name}
              />
            </div>
          )}
        </div>
      )}
    </div>
  );
}

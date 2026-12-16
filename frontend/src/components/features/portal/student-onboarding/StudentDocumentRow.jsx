"use client";

import { useMemo } from "react";
import CredentialRow from "@/components/features/teachers/onboarding/CredentialRow";

/**
 * One uploaded document on a student's application.
 *
 * **A wrapper rather than a third copy of the row.** A school ID, a degree
 * certificate and a professional licence are the same rendering problem — a
 * file a human reviewer opens — and `CredentialRow` already solves it: the
 * right icon for the kind of file, the size and date, and the document opening
 * *inside* its own row rather than in a new tab or a nested dialog, for the
 * reasons that component documents. Reimplementing it here would be three
 * places for "how a reviewer reads an upload" to drift.
 *
 * What differs is only the field name: this app calls it `document_type`,
 * because a student's school ID is not a credential, while that component
 * reads `credential_type_display`. The adaptation lives here, in one place,
 * rather than being smuggled into the serializer — the API says what the model
 * says, and the UI maps it where the two meet.
 */
export default function StudentDocumentRow({
  document,
  onEdit,
  onDelete,
  isDeleting = false,
  readOnly = false,
}) {
  const credential = useMemo(
    () => ({
      ...document,
      credential_type: document.document_type,
      credential_type_display: document.document_type_display,
    }),
    [document],
  );

  return (
    <CredentialRow
      credential={credential}
      onEdit={onEdit ? () => onEdit(document) : undefined}
      onDelete={onDelete ? () => onDelete(document) : undefined}
      isDeleting={isDeleting}
      readOnly={readOnly}
    />
  );
}

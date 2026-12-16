"use client";

import { useState } from "react";
import {
  ChevronDown,
  ChevronUp,
  FileImage,
  FileText,
  FileType,
  Loader2,
  Pencil,
  Trash2,
} from "lucide-react";
import { formatDate } from "@/lib/adminFormatters";
import { fileKind, fileKindLabel, formatFileSize } from "@/lib/fileTypes";
import CredentialPreview from "./CredentialPreview";

// A glance at the icon should say what kind of file it is before the chip is
// read — a photographed certificate and a typed resume are different things
// to open.
const KIND_ICONS = {
  pdf: FileText,
  docx: FileType,
  doc: FileType,
  image: FileImage,
  other: FileText,
};

/**
 * One uploaded qualification document.
 *
 * `readOnly` is what the admin review modal and the teacher's own read-only
 * summary render it with: the same row, minus edit and delete, so everybody
 * is looking at the same list rather than at three renderings of it.
 *
 * **Edit** opens the same upload form prefilled (see `CredentialsStep`) so a
 * mistake can be fixed without deleting the row and creating it again.
 *
 * **The document opens inside the row**, not in a new tab and not in a dialog.
 * A reviewer's job is to read what was sent against the rest of the
 * application, and a tab switch puts the two in different windows; a dialog
 * is worse still, because this row is already inside one
 * (`TeacherOnboardingDetailModal`) and a Modal nested in a Modal renders off
 * screen. Download and "new tab" stay available inside the open panel for
 * anything a browser will not render — see `CredentialPreview`.
 */
export default function CredentialRow({
  credential,
  onEdit,
  onDelete,
  isDeleting = false,
  readOnly = false,
}) {
  // Closed until asked for. Rendering a PDF costs a fetch and a canvas per
  // page, and an application may carry several documents.
  const [isOpen, setIsOpen] = useState(false);

  const name = credential.original_name || "";
  const kind = fileKind(name) !== "other" ? fileKind(name) : fileKind(credential.document_url);
  const Icon = KIND_ICONS[kind] || FileText;

  const size = formatFileSize(credential.file_size);
  const meta = [
    credential.institution,
    credential.year_awarded ? String(credential.year_awarded) : null,
  ]
    .filter(Boolean)
    .join(" · ");

  const panelId = `credential-${credential.id}-preview`;

  return (
    <li className="overflow-hidden rounded-xl border border-cn-p-line bg-cn-p-page">
      <div className="flex items-start gap-3 p-4">
        <span className="flex h-10 w-10 shrink-0 items-center justify-center rounded-lg border border-cn-p-line bg-cn-p-card text-cn-p-accent">
          <Icon className="h-[18px] w-[18px]" />
        </span>

        <div className="min-w-0 flex-1">
          <div className="flex flex-wrap items-center gap-2">
            <p className="truncate text-sm font-semibold text-cn-p-ink">{credential.title}</p>
            <span className="shrink-0 rounded border border-cn-p-line bg-cn-p-card px-2 py-0.5 text-[10px] text-cn-p-ink-2">
              {credential.credential_type_display}
            </span>
          </div>
          {meta && <p className="mt-0.5 text-xs font-light text-cn-p-ink-2">{meta}</p>}
          <p className="mt-1 flex flex-wrap items-center gap-x-1.5 text-[11px] text-cn-p-ink-2">
            <span className="font-medium text-cn-p-ink-2">{fileKindLabel(name)}</span>
            {name ? <span className="min-w-0 truncate">· {name}</span> : null}
            {size ? <span>· {size}</span> : null}
            {credential.created_at ? <span>· {formatDate(credential.created_at)}</span> : null}
          </p>
        </div>

        <div className="flex shrink-0 items-center gap-1">
          {credential.document_url && (
            <button
              type="button"
              onClick={() => setIsOpen((open) => !open)}
              aria-expanded={isOpen}
              aria-controls={panelId}
              className="inline-flex h-8 items-center gap-1.5 rounded-lg border border-cn-p-line bg-cn-p-card px-2.5 text-[11px] font-semibold text-cn-p-ink-2 transition hover:border-cn-p-accent hover:text-cn-p-accent"
            >
              {isOpen ? "Hide" : "View"}
              {isOpen ? (
                <ChevronUp className="h-3.5 w-3.5" />
              ) : (
                <ChevronDown className="h-3.5 w-3.5" />
              )}
            </button>
          )}
          {!readOnly && onEdit && (
            <button
              type="button"
              onClick={() => onEdit(credential)}
              disabled={isDeleting}
              title={`Edit ${credential.title}`}
              aria-label={`Edit ${credential.title}`}
              className="flex h-8 w-8 items-center justify-center rounded-lg text-cn-p-ink-2 transition hover:bg-cn-p-card hover:text-cn-p-accent disabled:opacity-60"
            >
              <Pencil className="h-4 w-4" />
            </button>
          )}
          {!readOnly && onDelete && (
            <button
              type="button"
              onClick={() => onDelete(credential)}
              disabled={isDeleting}
              title={`Remove ${credential.title}`}
              aria-label={`Remove ${credential.title}`}
              className="flex h-8 w-8 items-center justify-center rounded-lg text-cn-p-ink-2 transition hover:bg-cn-p-card hover:text-cn-p-warn disabled:opacity-60"
            >
              {isDeleting ? (
                <Loader2 className="h-4 w-4 animate-spin" />
              ) : (
                <Trash2 className="h-4 w-4" />
              )}
            </button>
          )}
        </div>
      </div>

      {/* Mounted only while open, so opening ten documents does not fetch and
          render ten PDFs into one modal. */}
      {isOpen && credential.document_url && (
        <div id={panelId} className="border-t border-cn-p-line p-3">
          <CredentialPreview
            url={credential.document_url}
            title={credential.title}
            originalName={credential.original_name}
          />
        </div>
      )}
    </li>
  );
}

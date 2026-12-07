"use client";

import { useRef, useState } from "react";
import { Loader2, Paperclip, Upload } from "lucide-react";
import {
  ACCEPTED_DOCUMENT_TYPES,
  CREDENTIAL_TYPE_OPTIONS,
  MAX_DOCUMENT_SIZE_MB,
} from "@/constants/teacherOnboarding";
import {
  ERROR_CLASS,
  FIELD_CLASS,
  HINT_CLASS,
  LABEL_CLASS,
  PRIMARY_BUTTON_CLASS,
} from "./fieldStyles";

const CURRENT_YEAR = new Date().getFullYear();

/**
  * Adds one qualification document.
   *
   * The size and extension are checked here as well as on the server, because
   * the alternative is an applicant on a phone connection uploading a 200MB
   * video of their graduation before being told it is the wrong thing — the
   * server re-checks regardless, and `constants/teacherOnboarding.js` says
   * which file the two lists have to move with.
   *
   * **Every list and label is a prop, and the defaults are the teacher
   * application's.** The advisor application asks for the same kind of thing —
   * a document a human reviewer opens — from a different list (a professional
   * licence rather than a teaching one, a background check rather than an
   * award), and the student application from a third (a school ID, a report
   * card), where "Institution" and "Year awarded" are the wrong words for a
   * school and a school year. Each passes its own rather than carrying a
   * second copy of this form, and a caller that passes nothing behaves exactly
   * as it always did.
   */
export default function CredentialUploadForm({
  onUpload,
  isUploading,
  disabled,
  typeOptions = CREDENTIAL_TYPE_OPTIONS,
  titlePlaceholder = "e.g. BSc Mathematics",
  institutionLabel = "Institution",
  institutionPlaceholder = "e.g. State University",
  yearLabel = "Year awarded",
}) {
  const emptyForm = {
    credential_type: typeOptions[0].value,
    title: "",
    institution: "",
    year_awarded: "",
  };
  const [form, setForm] = useState(emptyForm);
  const [file, setFile] = useState(null);
  const [errors, setErrors] = useState({});
  const fileInputRef = useRef(null);

  const isResume = form.credential_type === "RESUME";

  const updateField = (field) => (event) => {
    setForm((previous) => ({ ...previous, [field]: event.target.value }));
    setErrors((previous) => ({ ...previous, [field]: undefined }));
  };

  const handleFileChange = (event) => {
    const selected = event.target.files?.[0] || null;
    setErrors((previous) => ({ ...previous, file: undefined }));

    if (!selected) {
      setFile(null);
      return;
    }
    if (selected.size > MAX_DOCUMENT_SIZE_MB * 1024 * 1024) {
      setErrors((previous) => ({
        ...previous,
        file: `That file is larger than ${MAX_DOCUMENT_SIZE_MB}MB.`,
      }));
      setFile(null);
      event.target.value = "";
      return;
    }
    setFile(selected);
  };

  const reset = () => {
    setForm(emptyForm);
    setFile(null);
    setErrors({});
    if (fileInputRef.current) fileInputRef.current.value = "";
  };

  const handleSubmit = async (event) => {
    event.preventDefault();

    const nextErrors = {};
    if (!form.title.trim()) nextErrors.title = "Give this document a name.";
    if (!file) nextErrors.file = "Choose a file to upload.";
    if (form.year_awarded) {
      const year = Number(form.year_awarded);
      if (!Number.isInteger(year) || year < 1950 || year > CURRENT_YEAR + 1) {
        nextErrors.year_awarded = `Enter a year between 1950 and ${CURRENT_YEAR + 1}.`;
      }
    }
    if (Object.keys(nextErrors).length > 0) {
      setErrors(nextErrors);
      return;
    }

    const uploaded = await onUpload({
      file,
      credentialType: form.credential_type,
      title: form.title.trim(),
      institution: form.institution.trim(),
      yearAwarded: form.year_awarded,
    });
    // Only clear on success — a failed upload should leave the teacher's
    // typing where it was so they can retry without re-entering it.
    if (uploaded) reset();
  };

  return (
    <form
      onSubmit={handleSubmit}
      className="p-5 bg-cn-p-card border border-cn-p-line rounded-cn-p space-y-4"
    >
      <div className="grid gap-4 sm:grid-cols-2">
        <div>
          <label htmlFor="credential-type" className={LABEL_CLASS}>
            Document type
          </label>
          <select
            id="credential-type"
            value={form.credential_type}
            onChange={updateField("credential_type")}
            disabled={disabled || isUploading}
            className={`${FIELD_CLASS} cn-p-select`}
          >
            {typeOptions.map((option) => (
              <option key={option.value} value={option.value}>
                {option.label}
              </option>
            ))}
          </select>
        </div>

        <div>
          <label htmlFor="credential-title" className={LABEL_CLASS}>
            Title <span className="text-cn-p-warn">*</span>
          </label>
          <input
            id="credential-title"
            type="text"
            maxLength={200}
            value={form.title}
            onChange={updateField("title")}
            disabled={disabled || isUploading}
            placeholder={isResume ? "e.g. Professional resume 2026" : titlePlaceholder}
            className={FIELD_CLASS}
          />
          {errors.title && <p className={ERROR_CLASS}>{errors.title}</p>}
        </div>

        <div>
          <label htmlFor="credential-institution" className={LABEL_CLASS}>
            {institutionLabel}
          </label>
          <input
            id="credential-institution"
            type="text"
            maxLength={200}
            value={form.institution}
            onChange={updateField("institution")}
            disabled={disabled || isUploading}
            placeholder={institutionPlaceholder}
            className={FIELD_CLASS}
          />
        </div>

        <div>
          <label htmlFor="credential-year" className={LABEL_CLASS}>
            {yearLabel}
          </label>
          <input
            id="credential-year"
            type="number"
            min={1950}
            max={CURRENT_YEAR + 1}
            inputMode="numeric"
            value={form.year_awarded}
            onChange={updateField("year_awarded")}
            disabled={disabled || isUploading}
            placeholder={String(CURRENT_YEAR)}
            className={FIELD_CLASS}
          />
          {errors.year_awarded && <p className={ERROR_CLASS}>{errors.year_awarded}</p>}
        </div>
      </div>

      <div>
        <span className={LABEL_CLASS}>
          File <span className="text-cn-p-warn">*</span>
        </span>
        <div className="flex flex-col sm:flex-row sm:items-center gap-3">
          <button
            type="button"
            onClick={() => fileInputRef.current?.click()}
            disabled={disabled || isUploading}
            className="inline-flex items-center gap-2 px-4 py-3 rounded-xl border border-cn-p-line bg-cn-p-page hover:bg-cn-p-card text-sm text-cn-p-ink transition disabled:opacity-60"
          >
            <Paperclip className="w-4 h-4" />
            {file ? "Choose a different file" : "Choose a file"}
          </button>
          <p className="text-xs text-cn-p-ink-2 truncate min-w-0">
            {file ? file.name : "No file chosen"}
          </p>
          <input
            ref={fileInputRef}
            id="credential-file"
            type="file"
            accept={ACCEPTED_DOCUMENT_TYPES}
            onChange={handleFileChange}
            disabled={disabled || isUploading}
            className="hidden"
          />
        </div>
        {errors.file ? (
          <p className={ERROR_CLASS}>{errors.file}</p>
        ) : (
          <p className={HINT_CLASS}>
            PDF, Word or an image, up to {MAX_DOCUMENT_SIZE_MB}MB. A scan or a clear
            photo is fine.
            {isResume
              ? " A .docx straight out of Word is read on screen by the review team, so there is no need to export it first."
              : ""}
          </p>
        )}
      </div>

      <div className="flex justify-end">
        <button type="submit" disabled={disabled || isUploading} className={PRIMARY_BUTTON_CLASS}>
          {isUploading ? (
            <>
              <Loader2 className="w-3.5 h-3.5 animate-spin" />
              Uploading...
            </>
          ) : (
            <>
              <Upload className="w-3.5 h-3.5" />
              Add document
            </>
          )}
        </button>
      </div>
    </form>
  );
}

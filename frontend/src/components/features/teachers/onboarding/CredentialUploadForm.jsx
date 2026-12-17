"use client";

import { useEffect, useRef, useState } from "react";
import { Loader2, Paperclip, Upload } from "lucide-react";
import {
  ACCEPTED_DOCUMENT_TYPES,
  CREDENTIAL_TYPE_OPTIONS,
  MAX_DOCUMENT_SIZE_MB,
  credentialYearOptions,
} from "@/constants/teacherOnboarding";
import {
  ERROR_CLASS,
  FIELD_CLASS,
  HINT_CLASS,
  LABEL_CLASS,
  PRIMARY_BUTTON_CLASS,
  SECONDARY_BUTTON_CLASS,
} from "./fieldStyles";

/**
 * The value the "Somewhere else" entry carries while it is selected.
 *
 * It never leaves this component: what is submitted is whatever was typed
 * into the field it reveals, so nothing downstream — the row, the reviewer's
 * panel, the database — ever holds a sentinel. The double underscores keep it
 * from colliding with a real issuer's name.
 */
const OTHER_INSTITUTION = "__other__";

/**
 * The default year list, built once rather than on every render — the two
 * callers that take it as it comes share one array instead of allocating a
 * seventy-eight-entry one per keystroke.
 */
const DEFAULT_YEAR_OPTIONS = credentialYearOptions();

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
   * award), and the student application from a third (a government ID), where
   * "Institution" and "Year awarded" are the wrong words for a state DMV and
   * the year a licence was issued. Each passes its own rather than carrying a
   * second copy of this form, and a caller that passes nothing behaves exactly
   * as it always did.
   *
   * **Two of its fields are dropdowns rather than typed lines** (Dec 2026).
   * The year always is, in all three flows: `credentialYearOptions` says why.
   * The issuer is one only where a caller hands over a list it can be picked
   * from — `institutionOptions` — which is the student's ID and nothing else,
   * because a university and a professional register cannot be enumerated and
   * a state DMV can. Both are still optional fields; neither dropdown forces
   * an answer, and the issuer's list always ends in "Somewhere else" so a
   * document from outside it is never squeezed into the nearest wrong entry.
   */
export default function CredentialUploadForm({
  onUpload,
  isUploading,
  disabled,
  // When set, the form is editing that row rather than adding a new one —
  // same fields, file optional, Save / Cancel instead of Add document.
  initial = null,
  onCancel = null,
  typeOptions = CREDENTIAL_TYPE_OPTIONS,
  titlePlaceholder = "e.g. BSc Mathematics",
  institutionLabel = "Institution",
  institutionPlaceholder = "e.g. State University",
  institutionOptions = null,
  institutionOtherLabel = "Somewhere else",
  institutionOtherPlaceholder = "Type who issued it",
  yearLabel = "Year awarded",
  yearOptions = DEFAULT_YEAR_OPTIONS,
  // Student government ID: front *and* back, same evidence shape as a parent.
  requireBackSide = false,
}) {
  const emptyForm = {
    credential_type: typeOptions[0].value,
    title: "",
    // Free text when there is no list, and what the "Somewhere else" entry
    // reveals when there is. Either way it is what gets submitted.
    institution: "",
    // Only used when `institutionOptions` is given: "" (not answered), one of
    // the options, or the sentinel above.
    institution_choice: "",
    year_awarded: "",
  };

  const formFromInitial = (entry) => {
    if (!entry) return emptyForm;
    const institution = entry.institution || "";
    const listed =
      Boolean(institutionOptions) &&
      institutionOptions.some((group) => group.options.includes(institution));
    return {
      credential_type: entry.credential_type || typeOptions[0].value,
      title: entry.title || "",
      institution: listed ? "" : institution,
      institution_choice: listed ? institution : institution ? OTHER_INSTITUTION : "",
      year_awarded: entry.year_awarded ? String(entry.year_awarded) : "",
    };
  };

  const [form, setForm] = useState(() => formFromInitial(initial));
  const [file, setFile] = useState(null);
  const [fileBack, setFileBack] = useState(null);
  const [errors, setErrors] = useState({});
  const fileInputRef = useRef(null);
  const backInputRef = useRef(null);
  const isEditing = Boolean(initial?.id);
  const hasExistingBack = Boolean(initial?.has_document_back || initial?.document_back_url);

  // Switching which row is being edited (or leaving edit) reloads the fields
  // from that row; otherwise the previous edit would stick in the boxes.
  useEffect(() => {
    setForm(formFromInitial(initial));
    setFile(null);
    setFileBack(null);
    setErrors({});
    if (fileInputRef.current) fileInputRef.current.value = "";
    if (backInputRef.current) backInputRef.current.value = "";
    // eslint-disable-next-line react-hooks/exhaustive-deps -- reload only when the edited row changes
  }, [initial?.id]);

  const isResume = form.credential_type === "RESUME";
  const picksInstitution = Boolean(institutionOptions);
  const pickedOtherInstitution =
    picksInstitution && form.institution_choice === OTHER_INSTITUTION;

  const updateField = (field) => (event) => {
    setForm((previous) => ({ ...previous, [field]: event.target.value }));
    setErrors((previous) => ({ ...previous, [field]: undefined }));
  };

  // Switching away from "Somewhere else" drops whatever was typed under it,
  // so a named issuer can never be submitted with a stale free-text answer
  // sitting behind it.
  const handleInstitutionChoice = (event) => {
    const choice = event.target.value;
    setForm((previous) => ({
      ...previous,
      institution_choice: choice,
      institution: choice === OTHER_INSTITUTION ? previous.institution : "",
    }));
    setErrors((previous) => ({ ...previous, institution: undefined }));
  };

  const pickSizedFile = (setter, errorKey) => (event) => {
    const selected = event.target.files?.[0] || null;
    setErrors((previous) => ({ ...previous, [errorKey]: undefined }));

    if (!selected) {
      setter(null);
      return;
    }
    if (selected.size > MAX_DOCUMENT_SIZE_MB * 1024 * 1024) {
      setErrors((previous) => ({
        ...previous,
        [errorKey]: `That file is larger than ${MAX_DOCUMENT_SIZE_MB}MB.`,
      }));
      setter(null);
      event.target.value = "";
      return;
    }
    setter(selected);
  };

  const reset = () => {
    setForm(emptyForm);
    setFile(null);
    setFileBack(null);
    setErrors({});
    if (fileInputRef.current) fileInputRef.current.value = "";
    if (backInputRef.current) backInputRef.current.value = "";
  };

  const handleSubmit = async (event) => {
    event.preventDefault();

    // The sentinel is resolved here and nowhere else: everything below this
    // line deals in the issuer's real name or in an empty string.
    const institution = picksInstitution
      ? pickedOtherInstitution
        ? form.institution.trim()
        : form.institution_choice
      : form.institution.trim();

    const nextErrors = {};
    if (!form.title.trim()) nextErrors.title = "Give this document a name.";
    // New rows need a file; edits keep the existing upload unless replaced.
    if (!isEditing && !file) {
      nextErrors.file = requireBackSide
        ? "Choose a photo of the front of your ID."
        : "Choose a file to upload.";
    }
    if (requireBackSide && !isEditing && !fileBack) {
      nextErrors.fileBack = "Choose a photo of the back of the same ID.";
    }
    if (requireBackSide && isEditing && !hasExistingBack && !fileBack) {
      nextErrors.fileBack = "Choose a photo of the back of the same ID.";
    }
    // The field itself is optional, but "Somewhere else" with nothing typed
    // under it would save a blank — which is not what was meant by picking it.
    if (pickedOtherInstitution && !institution) {
      nextErrors.institution = "Say who issued it.";
    }
    if (Object.keys(nextErrors).length > 0) {
      setErrors(nextErrors);
      return;
    }

    const uploaded = await onUpload({
      file,
      fileBack: requireBackSide ? fileBack : null,
      credentialType: form.credential_type,
      title: form.title.trim(),
      institution,
      // Every year comes from the list, so there is nothing to range-check
      // here any more; the server still re-checks (`validate_year_awarded`).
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
          <label
            htmlFor={picksInstitution ? "credential-institution-choice" : "credential-institution"}
            className={LABEL_CLASS}
          >
            {institutionLabel}
          </label>
          {picksInstitution ? (
            <>
              <select
                id="credential-institution-choice"
                value={form.institution_choice}
                onChange={handleInstitutionChoice}
                disabled={disabled || isUploading}
                className={`${FIELD_CLASS} cn-p-select`}
              >
                <option value="">Choose one</option>
                {institutionOptions.map((group) => (
                  <optgroup key={group.label} label={group.label}>
                    {group.options.map((option) => (
                      <option key={option} value={option}>
                        {option}
                      </option>
                    ))}
                  </optgroup>
                ))}
                <option value={OTHER_INSTITUTION}>{institutionOtherLabel}</option>
              </select>
              {pickedOtherInstitution && (
                <input
                  id="credential-institution"
                  type="text"
                  maxLength={200}
                  value={form.institution}
                  onChange={updateField("institution")}
                  disabled={disabled || isUploading}
                  placeholder={institutionOtherPlaceholder}
                  // The visible label belongs to the select above, so this
                  // field carries its own name rather than being read out as
                  // an unlabelled box.
                  aria-label={institutionLabel}
                  className={`${FIELD_CLASS} mt-2`}
                />
              )}
              {errors.institution && <p className={ERROR_CLASS}>{errors.institution}</p>}
            </>
          ) : (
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
          )}
        </div>

        <div>
          <label htmlFor="credential-year" className={LABEL_CLASS}>
            {yearLabel}
          </label>
          <select
            id="credential-year"
            value={form.year_awarded}
            onChange={updateField("year_awarded")}
            disabled={disabled || isUploading}
            className={`${FIELD_CLASS} cn-p-select`}
          >
            <option value="">Not sure</option>
            {yearOptions.map((year) => (
              <option key={year} value={String(year)}>
                {year}
              </option>
            ))}
          </select>
        </div>
      </div>

      <div>
        <span className={LABEL_CLASS}>
          {requireBackSide ? "Front of your ID or passport" : "File"}{" "}
          {!isEditing && <span className="text-cn-p-warn">*</span>}
        </span>
        <div className="flex flex-col sm:flex-row sm:items-center gap-3">
          <button
            type="button"
            onClick={() => fileInputRef.current?.click()}
            disabled={disabled || isUploading}
            className="inline-flex items-center gap-2 px-4 py-3 rounded-xl border border-cn-p-line bg-cn-p-page hover:bg-cn-p-card text-sm text-cn-p-ink transition disabled:opacity-60"
          >
            <Paperclip className="w-4 h-4" />
            {file
              ? "Choose a different file"
              : isEditing
                ? "Replace file"
                : "Choose a file"}
          </button>
          <p className="text-xs text-cn-p-ink-2 truncate min-w-0">
            {file
              ? file.name
              : isEditing
                ? initial.original_name || "Keeping the current file"
                : "No file chosen"}
          </p>
          <input
            ref={fileInputRef}
            id="credential-file"
            type="file"
            accept={ACCEPTED_DOCUMENT_TYPES}
            onChange={pickSizedFile(setFile, "file")}
            disabled={disabled || isUploading}
            className="hidden"
          />
        </div>
        {errors.file ? (
          <p className={ERROR_CLASS}>{errors.file}</p>
        ) : (
          <p className={HINT_CLASS}>
            {requireBackSide
              ? `Clear phone photo of the front — name and photograph readable. Up to ${MAX_DOCUMENT_SIZE_MB}MB.`
              : `PDF, Word or an image, up to ${MAX_DOCUMENT_SIZE_MB}MB. A scan or a clear photo is fine.`}
            {isEditing
              ? " Leave the file alone to keep what is already attached."
              : isResume
                ? " A .docx straight out of Word is read on screen by the review team, so there is no need to export it first."
                : ""}
          </p>
        )}
      </div>

      {requireBackSide && (
        <div>
          <span className={LABEL_CLASS}>
            Back of your ID or passport{" "}
            {(!isEditing || !hasExistingBack) && (
              <span className="text-cn-p-warn">*</span>
            )}
          </span>
          <div className="flex flex-col sm:flex-row sm:items-center gap-3">
            <button
              type="button"
              onClick={() => backInputRef.current?.click()}
              disabled={disabled || isUploading}
              className="inline-flex items-center gap-2 px-4 py-3 rounded-xl border border-cn-p-line bg-cn-p-page hover:bg-cn-p-card text-sm text-cn-p-ink transition disabled:opacity-60"
            >
              <Paperclip className="w-4 h-4" />
              {fileBack
                ? "Choose a different file"
                : isEditing && hasExistingBack
                  ? "Replace back"
                  : "Choose a file"}
            </button>
            <p className="text-xs text-cn-p-ink-2 truncate min-w-0">
              {fileBack
                ? fileBack.name
                : isEditing && hasExistingBack
                  ? initial.document_back_name || "Keeping the current back"
                  : "No file chosen"}
            </p>
            <input
              ref={backInputRef}
              id="credential-file-back"
              type="file"
              accept={ACCEPTED_DOCUMENT_TYPES}
              onChange={pickSizedFile(setFileBack, "fileBack")}
              disabled={disabled || isUploading}
              className="hidden"
            />
          </div>
          {errors.fileBack ? (
            <p className={ERROR_CLASS}>{errors.fileBack}</p>
          ) : (
            <p className={HINT_CLASS}>
              Clear phone photo of the back of the same card. Up to{" "}
              {MAX_DOCUMENT_SIZE_MB}MB.
              {isEditing && hasExistingBack
                ? " Leave alone to keep what is already attached."
                : ""}
            </p>
          )}
        </div>
      )}

      <div className="flex flex-col items-end gap-1.5">
        <div className="flex flex-wrap items-center justify-end gap-2">
          {isEditing && onCancel && (
            <button
              type="button"
              onClick={onCancel}
              disabled={disabled || isUploading}
              className={SECONDARY_BUTTON_CLASS}
            >
              Cancel
            </button>
          )}
          <button type="submit" disabled={disabled || isUploading} className={PRIMARY_BUTTON_CLASS}>
            {isUploading ? (
              <>
                <Loader2 className="w-3.5 h-3.5 animate-spin" />
                {isEditing ? "Saving..." : "Uploading..."}
              </>
            ) : (
              <>
                <Upload className="w-3.5 h-3.5" />
                {isEditing ? "Save changes" : "Add document"}
              </>
            )}
          </button>
        </div>
        {!isEditing && (
          <p className="max-w-[16rem] text-right text-[11px] leading-relaxed text-cn-p-ink-2">
            Choosing a file is not enough — click Add document to attach it. Save
            and continue unlocks after that.
          </p>
        )}
      </div>
    </form>
  );
}

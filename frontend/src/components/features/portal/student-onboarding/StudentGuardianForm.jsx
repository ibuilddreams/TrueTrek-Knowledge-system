"use client";

import { useEffect, useRef, useState } from "react";
import { Loader2, Paperclip, Plus, ShieldCheck } from "lucide-react";
import {
  ACCEPTED_DOCUMENT_TYPES,
  GUARDIAN_IDENTITY_DECLARATION,
  MAX_DOCUMENT_SIZE_MB,
  RELATIONSHIP_OPTIONS,
} from "@/constants/studentOnboarding";
import { getApiErrorMessage } from "@/lib/apiErrors";
import { isPartialUsPhoneNumber } from "@/lib/phone";
import {
  verifyStudentIdentity,
  verifyStudentIdSides,
} from "@/services/studentOnboardingService";
import {
  ERROR_CLASS,
  FIELD_CLASS,
  HINT_CLASS,
  LABEL_CLASS,
  PRIMARY_BUTTON_CLASS,
} from "@/components/features/teachers/onboarding/fieldStyles";
import PhoneNumberField from "@/components/ui/PhoneNumberField";
import FaceCameraScan from "./FaceCameraScan";

const EMPTY_FORM = {
  full_name: "",
  relationship: RELATIONSHIP_OPTIONS[0].value,
  email: "",
  phone_number: "",
  lives_with_student: true,
  identity_confirmed: false,
  verification_comment: "",
};

const isEmail = (value) => /^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(value);

/**
 * Adds one parent or guardian.
 *
 * **The rule this form exists to enforce is that the email is not the
 * applicant's own.** A guardian's inbox is the only thing on a student's
 * application that the applicant does not control, so a "parent" reachable at
 * the applicant's own address is the one piece of this flow that is trivially
 * faked — and trivially caught. The server refuses it
 * (`StudentGuardianWriteSerializer`), and the same check is made here so
 * somebody is told before the request rather than after it.
 *
 * `relationship` is asked rather than assumed because the adult responsible
 * for a young person is very often not a parent — the catalog's own CN-618 and
 * CN-620 are written against exactly that assumption — and a reviewer reading
 * "Grandparent" or "Carer" is reading a fact rather than an irregularity.
 *
 * **For a minor applicant this form also collects the identity evidence**
 * (Dec 2026): the adult ticks a confirmation written in their own voice,
 * attaches front *and* back of their own ID or driver's license, records a
 * short live face scan from the camera, and writes a line to the review
 * team. That replaced asking the child for proof of enrollment, which
 * answered the wrong question — a nine-year-old has no government ID, and a
 * school record from another country tells a reviewer nothing. They are
 * asked for together, in one request, because they are one person's evidence
 * and a half-filled adult is worse than none. Gemini checks that front and
 * back are the same card and that the face scan matches the ID photo before
 * the entry can be saved; a reviewer still sees the uploads afterward.
 *
 * `requireIdentity` is what makes them required, and it is the applicant's
 * age rather than a house rule: an adult applicant who adds somebody purely
 * to keep them in the loop is asked for none of it. The fields are still
 * offered to them, because an adult who wants to is welcome to confirm.
 */
export default function StudentGuardianForm({
  onAdd,
  isAdding,
  disabled,
  studentEmail,
  requireIdentity = false,
  diditEnabled = false,
}) {
  const [form, setForm] = useState(EMPTY_FORM);
  const [idFile, setIdFile] = useState(null);
  const [idBackFile, setIdBackFile] = useState(null);
  const [faceFile, setFaceFile] = useState(null);
  const [faceStill, setFaceStill] = useState(null);
  const [sameCardPassed, setSameCardPassed] = useState(false);
  const [isCheckingSides, setIsCheckingSides] = useState(false);
  const [isVerifying, setIsVerifying] = useState(false);
  const [errors, setErrors] = useState({});
  const fileInputRef = useRef(null);
  const backInputRef = useRef(null);
  // Camera stays locked until Gemini confirms front+back are the same card.
  const idSidesReady = Boolean(idFile && idBackFile);
  const cameraUnlocked = idSidesReady && sameCardPassed;

  useEffect(() => {
    if (cameraUnlocked || !faceFile) return;
    setFaceFile(null);
    setFaceStill(null);
  }, [cameraUnlocked, faceFile]);

  // Phase 1: as soon as both sides are chosen, check they are the same card.
  // Open camera only after that passes — never before.
  useEffect(() => {
    if (!idSidesReady || !idFile || !idBackFile) {
      setSameCardPassed(false);
      return;
    }

    let cancelled = false;
    setSameCardPassed(false);
    setIsCheckingSides(true);
    setErrors((previous) => ({
      ...previous,
      id_document_back: undefined,
      face_video: undefined,
    }));

    (async () => {
      try {
        const response = await verifyStudentIdSides({
          idDocument: idFile,
          idDocumentBack: idBackFile,
        });
        if (cancelled) return;
        const result = response?.data;
        if (!result?.same_card) {
          setSameCardPassed(false);
          setErrors((previous) => ({
            ...previous,
            id_document_back:
              result?.reason ||
              response?.message ||
              "Front and back must be the same ID card. Upload both sides of one card.",
          }));
          return;
        }
        setSameCardPassed(true);
      } catch (error) {
        if (cancelled) return;
        setSameCardPassed(false);
        setErrors((previous) => ({
          ...previous,
          id_document_back: getApiErrorMessage(
            error,
            "Front and back must be the same ID card. Upload both sides of one card.",
          ),
        }));
      } finally {
        if (!cancelled) setIsCheckingSides(false);
      }
    })();

    return () => {
      cancelled = true;
    };
  }, [idFile, idBackFile, idSidesReady]);

  const pickDocument = (setter, errorKey) => (event) => {
    const selected = event.target.files?.[0] || null;
    setErrors((previous) => ({ ...previous, [errorKey]: undefined }));
    // Changing either side invalidates the same-card pass and the face scan.
    setSameCardPassed(false);
    setFaceFile(null);
    setFaceStill(null);

    if (!selected) {
      setter(null);
      return;
    }
    // Checked here as well as on the server, for the reason
    // `CredentialUploadForm` checks it: the alternative is a parent on a phone
    // connection uploading a full-resolution photograph of their passport
    // before being told it is too big.
    if (selected.size > MAX_DOCUMENT_SIZE_MB * 1024 * 1024) {
      setErrors((previous) => ({
        ...previous,
        [errorKey]: `That file is larger than ${MAX_DOCUMENT_SIZE_MB}MB. A clear photo taken on a phone is usually well under it.`,
      }));
      setter(null);
      event.target.value = "";
      return;
    }
    setter(selected);
  };

  const updateField = (field) => (event) => {
    const value =
      event.target.type === "checkbox" ? event.target.checked : event.target.value;
    setForm((previous) => ({ ...previous, [field]: value }));
    setErrors((previous) => ({ ...previous, [field]: undefined }));
  };

  const handleSubmit = async (event) => {
    event.preventDefault();

    const nextErrors = {};
    const fullName = form.full_name.trim();
    const email = form.email.trim();
    const phoneNumber = form.phone_number.trim();

    if (!fullName) {
      nextErrors.full_name = "Enter their full name.";
    }
    if (!email) {
      nextErrors.email = "Enter an email address we can reach them on.";
    } else if (!isEmail(email)) {
      nextErrors.email = "That doesn't look like an email address.";
    } else if (
      studentEmail &&
      email.toLowerCase() === studentEmail.trim().toLowerCase()
    ) {
      nextErrors.email =
        "That's your own email address. Your parent or guardian needs to give us theirs, so we can reach them rather than you.";
    }

    // Blank is fine and complete is fine; a number somebody started and did
    // not finish is the only state worth saying anything about.
    if (isPartialUsPhoneNumber(phoneNumber)) {
      nextErrors.phone_number =
        "That number isn't finished — a US number is ten digits after the +1.";
    }

    // Only where the applicant's age makes this entry the identity evidence.
    // Front, back and face together — any piece alone is not enough to move
    // on, and a reviewer still checks that the face matches the ID.
    if (requireIdentity) {
      if (!form.identity_confirmed) {
        nextErrors.identity_confirmed =
          "Your parent or guardian needs to tick this themselves.";
      }
      if (!diditEnabled && !idFile) {
        nextErrors.id_document = "Attach a photo of the front of their ID.";
      }
      if (!diditEnabled && !idBackFile) {
        nextErrors.id_document_back =
          "Attach a photo of the back of their ID.";
      }
      if (!diditEnabled && !faceFile) {
        nextErrors.face_video =
          "Scan your parent or guardian's face with the camera.";
      }
      if (!form.verification_comment.trim()) {
        nextErrors.verification_comment =
          "Ask them to write a line for the review team.";
      }
    }

    if (Object.keys(nextErrors).length > 0) {
      setErrors(nextErrors);
      return;
    }

    if (requireIdentity && !diditEnabled) {
      if (!sameCardPassed) {
        setErrors({
          id_document_back:
            "Front and back must be confirmed as the same ID before the face scan.",
        });
        return;
      }
      setIsVerifying(true);
      try {
        const response = await verifyStudentIdentity({
          idDocument: idFile,
          idDocumentBack: idBackFile,
          faceImage: faceStill,
          faceVideo: faceStill ? null : faceFile,
        });
        const result = response?.data;
        if (!result?.passed || !result?.face_match) {
          // Do not keep a failed scan — they must record again until the live
          // face matches the portrait on the ID front.
          setFaceFile(null);
          setFaceStill(null);
          setErrors({
            face_video:
              result?.reason ||
              response?.message ||
              "That face does not match the photo on the front of the ID. Open the camera and scan again.",
          });
          return;
        }
      } catch (error) {
        setFaceFile(null);
        setFaceStill(null);
        setErrors({
          face_video: getApiErrorMessage(
            error,
            "That face does not match the photo on the front of the ID. Open the camera and scan again.",
          ),
        });
        return;
      } finally {
        setIsVerifying(false);
      }
    }

    const added = await onAdd({
      fullName,
      relationship: form.relationship,
      email,
      phoneNumber,
      livesWithStudent: form.lives_with_student,
      identityConfirmed: form.identity_confirmed,
      verificationComment: form.verification_comment.trim(),
      idDocument: idFile,
      idDocumentBack: idBackFile,
      faceVideo: faceFile,
    });
    // Only clear on success — a failed add should leave the typing where it
    // was so it can be retried without re-entering everything.
    if (added) {
      setForm(EMPTY_FORM);
      setIdFile(null);
      setIdBackFile(null);
      setFaceFile(null);
      setFaceStill(null);
      setSameCardPassed(false);
      setErrors({});
      if (fileInputRef.current) fileInputRef.current.value = "";
      if (backInputRef.current) backInputRef.current.value = "";
    }
  };

  const isBusy = disabled || isAdding || isVerifying || isCheckingSides;

  return (
    <form
      onSubmit={handleSubmit}
      className="space-y-4 rounded-cn-p border border-cn-p-line bg-cn-p-card p-5"
    >
      <div className="grid gap-4 sm:grid-cols-2">
        <div>
          <label htmlFor="student-guardian-name" className={LABEL_CLASS}>
            Their full name <span className="text-cn-p-warn">*</span>
          </label>
          <input
            id="student-guardian-name"
            type="text"
            maxLength={200}
            value={form.full_name}
            onChange={updateField("full_name")}
            disabled={isBusy}
            placeholder="e.g. Dana Rivers"
            className={FIELD_CLASS}
          />
          {errors.full_name && <p className={ERROR_CLASS}>{errors.full_name}</p>}
        </div>

        <div>
          <label htmlFor="student-guardian-relationship" className={LABEL_CLASS}>
            Who they are to you
          </label>
          <select
            id="student-guardian-relationship"
            value={form.relationship}
            onChange={updateField("relationship")}
            disabled={isBusy}
            className={`${FIELD_CLASS} cn-p-select`}
          >
            {RELATIONSHIP_OPTIONS.map((option) => (
              <option key={option.value} value={option.value}>
                {option.label}
              </option>
            ))}
          </select>
        </div>

        <div>
          <label htmlFor="student-guardian-email" className={LABEL_CLASS}>
            Their email <span className="text-cn-p-warn">*</span>
          </label>
          <input
            id="student-guardian-email"
            type="email"
            value={form.email}
            onChange={updateField("email")}
            disabled={isBusy}
            placeholder="their.name@example.com"
            className={FIELD_CLASS}
          />
          {errors.email ? (
            <p className={ERROR_CLASS}>{errors.email}</p>
          ) : (
            <p className={HINT_CLASS}>
              It has to be their own address, not yours — we email them about
              your application.
            </p>
          )}
        </div>

        <PhoneNumberField
          id="student-guardian-phone"
          label="Their phone number"
          value={form.phone_number}
          // Not `updateField`, which reads `event.target` — this field hands
          // back the stored value rather than an event, because it rewrites
          // what was typed. The error clearing is the same either way.
          onChange={(next) => {
            setForm((previous) => ({ ...previous, phone_number: next }));
            setErrors((previous) => ({ ...previous, phone_number: undefined }));
          }}
          disabled={isBusy}
          error={errors.phone_number}
          hint="Optional."
        />
      </div>

      <label className="flex cursor-pointer items-center gap-2.5 text-sm font-light text-cn-p-ink">
        <input
          type="checkbox"
          checked={form.lives_with_student}
          onChange={updateField("lives_with_student")}
          disabled={isBusy}
          className="h-4 w-4 shrink-0 accent-cn-p-accent"
        />
        I live with them
      </label>

      {/* The adult's own evidence. Addressed to the parent in the second
          person throughout, because the step above has already asked for them
          to be sitting there — a block that said "their ID" would read as one
          more thing for the child to go and find. */}
      <div className="space-y-4 rounded-cn-p border border-cn-p-accent-soft bg-cn-p-soft p-4">
        <div className="flex items-center gap-2">
          <ShieldCheck className="h-4 w-4 shrink-0 text-cn-p-soft-ink" />
          <h4 className="font-sans text-sm font-semibold text-cn-p-ink">
            For the parent or guardian
            {requireIdentity && <span className="text-cn-p-warn"> *</span>}
          </h4>
        </div>
        <p className="text-[13px] leading-relaxed font-light text-cn-p-ink-2">
          {requireIdentity
            ? diditEnabled
              ? "This part is yours rather than theirs. After this entry is saved, verify your ID on your phone or webcam: photograph the ID, then take a selfie. Children are not asked for an ID."
              : "This part is yours rather than theirs. We need the front and back of your ID, plus a short face video, so a reviewer can check that the person on the card is the person in the room — and so nobody can put a child's name on an application without a real, contactable adult standing behind it."
            : "Optional. If you'd like to confirm who you are and leave a note for the review team, this is where."}
        </p>

        <label className="flex cursor-pointer items-start gap-3 rounded-xl border border-cn-p-line bg-cn-p-card p-3.5 text-sm leading-relaxed font-light text-cn-p-ink">
          <input
            type="checkbox"
            checked={form.identity_confirmed}
            onChange={updateField("identity_confirmed")}
            disabled={isBusy}
            className="mt-0.5 h-4 w-4 shrink-0 accent-cn-p-accent"
          />
          <span>{GUARDIAN_IDENTITY_DECLARATION}</span>
        </label>
        {errors.identity_confirmed && (
          <p className={ERROR_CLASS}>{errors.identity_confirmed}</p>
        )}

        {!diditEnabled && (
        <>
        <div>
          <span className={LABEL_CLASS}>
            Front of your ID or driver&apos;s license
            {requireIdentity && <span className="text-cn-p-warn"> *</span>}
          </span>
          <div className="flex flex-col gap-3 sm:flex-row sm:items-center">
            <button
              type="button"
              onClick={() => fileInputRef.current?.click()}
              disabled={isBusy}
              className="inline-flex items-center gap-2 rounded-xl border border-cn-p-line bg-cn-p-card px-4 py-3 text-sm text-cn-p-ink transition hover:bg-cn-p-page disabled:opacity-60"
            >
              <Paperclip className="h-4 w-4" />
              {idFile ? "Choose a different file" : "Choose a file"}
            </button>
            <p className="min-w-0 truncate text-xs text-cn-p-ink-2">
              {idFile ? idFile.name : "No file chosen"}
            </p>
            <input
              ref={fileInputRef}
              id="student-guardian-id-front"
              type="file"
              accept={ACCEPTED_DOCUMENT_TYPES}
              onChange={pickDocument(setIdFile, "id_document")}
              disabled={isBusy}
              className="hidden"
            />
          </div>
          {errors.id_document ? (
            <p className={ERROR_CLASS}>{errors.id_document}</p>
          ) : (
            <p className={HINT_CLASS}>
              Clear photo of the front — name and photograph readable. Up to{" "}
              {MAX_DOCUMENT_SIZE_MB}MB. Only the review team ever sees it.
            </p>
          )}
        </div>

        <div>
          <span className={LABEL_CLASS}>
            Back of your ID or driver&apos;s license
            {requireIdentity && <span className="text-cn-p-warn"> *</span>}
          </span>
          <div className="flex flex-col gap-3 sm:flex-row sm:items-center">
            <button
              type="button"
              onClick={() => backInputRef.current?.click()}
              disabled={isBusy}
              className="inline-flex items-center gap-2 rounded-xl border border-cn-p-line bg-cn-p-card px-4 py-3 text-sm text-cn-p-ink transition hover:bg-cn-p-page disabled:opacity-60"
            >
              <Paperclip className="h-4 w-4" />
              {idBackFile ? "Choose a different file" : "Choose a file"}
            </button>
            <p className="min-w-0 truncate text-xs text-cn-p-ink-2">
              {idBackFile ? idBackFile.name : "No file chosen"}
            </p>
            <input
              ref={backInputRef}
              id="student-guardian-id-back"
              type="file"
              accept={ACCEPTED_DOCUMENT_TYPES}
              onChange={pickDocument(setIdBackFile, "id_document_back")}
              disabled={isBusy}
              className="hidden"
            />
          </div>
          {errors.id_document_back ? (
            <p className={ERROR_CLASS}>{errors.id_document_back}</p>
          ) : (
            <p className={HINT_CLASS}>
              Clear photo of the back of the same card. Up to{" "}
              {MAX_DOCUMENT_SIZE_MB}MB.
            </p>
          )}
        </div>

        <FaceCameraScan
          id="student-guardian-face"
          label="Your face scan"
          required={requireIdentity}
          value={faceFile}
          onChange={(file) => {
            setFaceFile(file);
            setErrors((previous) => ({ ...previous, face_video: undefined }));
          }}
          onStillCapture={setFaceStill}
          disabled={isBusy || !cameraUnlocked}
          locked={!cameraUnlocked}
          lockedHint={
            isCheckingSides
              ? "Checking that front and back are the same ID card…"
              : idSidesReady
                ? "Front and back must be the same ID card before the camera opens. Fix the photos above, then try again."
                : "Upload the front and back of your ID first. The camera stays closed until both sides are confirmed as the same card."
          }
          error={errors.face_video}
          maxSeconds={8}
          hint="Live camera — this face must match the photograph on the front of your ID."
        />
        </>
        )}

        <div>
          <label htmlFor="student-guardian-comment" className={LABEL_CLASS}>
            Your note to the review team
            {requireIdentity && <span className="text-cn-p-warn"> *</span>}
          </label>
          <textarea
            id="student-guardian-comment"
            rows={3}
            maxLength={2000}
            value={form.verification_comment}
            onChange={updateField("verification_comment")}
            disabled={isBusy}
            placeholder="A line or two — who you are to them, and anything you'd like us to know."
            className={`${FIELD_CLASS} resize-none`}
          />
          {errors.verification_comment ? (
            <p className={ERROR_CLASS}>{errors.verification_comment}</p>
          ) : (
            <p className={HINT_CLASS}>
              A sentence is plenty. It is read by the person reviewing the
              application.
            </p>
          )}
        </div>
      </div>

      <div>
        <div className="flex justify-end">
          <button type="submit" disabled={isBusy} className={PRIMARY_BUTTON_CLASS}>
            {isVerifying ? (
              <>
                <Loader2 className="h-3.5 w-3.5 animate-spin" />
                Checking ID and face...
              </>
            ) : isAdding ? (
              <>
                <Loader2 className="h-3.5 w-3.5 animate-spin" />
                Adding...
              </>
            ) : (
              <>
                <Plus className="h-3.5 w-3.5" />
                Add this person
              </>
            )}
          </button>
        </div>
        <p className={HINT_CLASS}>
          {requireIdentity
            ? "Their ID and face are checked first, then they are added to your application. Only the review team sees the uploads."
            : "Adds them to your application. You can come back and add another person if you need to."}
        </p>
      </div>
    </form>
  );
}

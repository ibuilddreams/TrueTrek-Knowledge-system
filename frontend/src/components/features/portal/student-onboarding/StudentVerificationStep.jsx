"use client";

import {
  BadgeCheck,
  HeartHandshake,
  ShieldCheck,
  Trash2,
} from "lucide-react";
import {
  CONDUCT_COMMITMENTS,
  CONDUCT_DECLARATION,
  IDENTITY_DECLARATION,
  verificationScript,
} from "@/constants/studentOnboarding";
import {
  ERROR_CLASS,
  LABEL_CLASS,
} from "@/components/features/teachers/onboarding/fieldStyles";
import FaceCameraScan from "./FaceCameraScan";

/**
 * Step 6 — the identity check, and the community commitment.
 *
 * The identity half is captured **live from the camera** (not a file picker):
 * the applicant opens the webcam / phone camera, says the verification code
 * on screen, and the clip is what a reviewer checks against the ID photos.
 * The code is what makes the recording evidence — it can only have been made
 * after this application existed.
 *
 * A minor is told to record it with their parent or guardian there.
 */
export default function StudentVerificationStep({
  form,
  errors,
  onChange,
  onFileSelected,
  onStillCapture,
  onRemoveFile,
  uploadedVideoUrl,
  uploadedVideoName,
  pendingFile,
  verificationCode,
  studentName,
  isMinor,
  disabled,
  /** Adults: camera stays closed until ID front+back are confirmed same card. */
  cameraLocked = false,
  cameraLockedHint = "",
  skipFaceScan = false,
}) {
  return (
    <div className="space-y-6">
      {!skipFaceScan && (
      <>
      <div className="flex items-start gap-3 rounded-xl border border-cn-p-soft bg-cn-p-soft p-4">
        <ShieldCheck className="mt-0.5 h-4 w-4 shrink-0 text-cn-p-soft-ink" />
        <p className="text-sm leading-relaxed font-light text-cn-p-ink">
          {isMinor ? (
            <>
              Live camera scan — phone or webcam. Record with your parent or
              guardian there. A reviewer checks this against the ID already on
              your application. Only the review team ever sees it.
            </>
          ) : (
            <>
              Live camera scan — phone or webcam. The camera opens only after
              your ID front and back are confirmed as the same card. Your face
              must match the photograph on the front of that ID before you can
              continue. Only the review team ever sees it.
            </>
          )}
        </p>
      </div>

      <div className="space-y-4 rounded-cn-p border border-cn-p-line bg-cn-p-card p-5">
        <div className="flex items-center gap-2">
          <BadgeCheck className="h-4 w-4 text-cn-p-accent" />
          <h3 className="font-sans text-sm font-semibold text-cn-p-ink">
            Say this on camera
          </h3>
        </div>

        <div className="rounded-xl border border-cn-p-line bg-cn-p-page p-4 text-center">
          <p className="mb-1.5 font-sans text-[10px] font-medium text-cn-p-ink-2">
            Your verification code
          </p>
          <p className="text-2xl font-semibold tracking-[0.12em] text-cn-p-ink select-all">
            {verificationCode || "—"}
          </p>
        </div>

        <blockquote className="border-l-2 border-cn-p-accent pl-4 text-sm leading-relaxed font-light text-cn-p-ink">
          &ldquo;{verificationScript(studentName, verificationCode)}&rdquo;
        </blockquote>

        <ul className="list-disc space-y-1.5 pl-5 text-[13px] leading-relaxed font-light text-cn-p-ink-2 marker:text-cn-p-accent">
          {isMinor && (
            <li>
              <strong className="font-semibold text-cn-p-ink">
                Record it with your parent or guardian there.
              </strong>{" "}
              That&apos;s the normal way to do this one.
            </li>
          )}
          <li>Open the camera below, face the lens somewhere with a bit of light.</li>
          <li>Say the sentence above, including the code, out loud.</li>
          <li>
            Add a sentence about what you want to work on if you like — the
            first part is what the review team has to hear.
          </li>
          <li>About twenty seconds is plenty.</li>
        </ul>
      </div>

      <div className="space-y-4 rounded-cn-p border border-cn-p-line bg-cn-p-card p-5">
        {uploadedVideoUrl && !pendingFile && (
          <div className="space-y-2">
            <p className={LABEL_CLASS}>Saved face scan</p>
            <video
              src={uploadedVideoUrl}
              controls
              preload="metadata"
              className="max-h-72 w-full rounded-xl bg-cn-p-ink"
            />
            <div className="flex items-center justify-between gap-3">
              <p className="truncate text-[11px] text-cn-p-ink-2">
                {uploadedVideoName}
              </p>
              <button
                type="button"
                onClick={onRemoveFile}
                disabled={disabled}
                className="inline-flex items-center gap-1.5 text-[11px] text-cn-p-ink-2 transition hover:text-cn-p-warn disabled:opacity-60"
              >
                <Trash2 className="h-3.5 w-3.5" />
                Remove
              </button>
            </div>
          </div>
        )}

        <FaceCameraScan
          id="student-verification-face"
          label={
            uploadedVideoUrl && !pendingFile
              ? "Scan again (optional)"
              : "Your face scan"
          }
          required={!uploadedVideoUrl && !pendingFile}
          value={pendingFile}
          onChange={(file) => {
            if (file) onFileSelected(file);
            else onRemoveFile();
          }}
          onStillCapture={onStillCapture}
          disabled={disabled || cameraLocked}
          locked={cameraLocked}
          lockedHint={
            cameraLockedHint ||
            "Upload the front and back of your ID on the previous step and confirm they are the same card — then you can open the camera."
          }
          error={errors.verification_video}
          maxSeconds={25}
          hint={
            isMinor
              ? "Live camera — say your code while facing the lens. Saves when you continue."
              : "Live camera — say your code. This face must match the photograph on the front of your ID."
          }
        />
      </div>
      </>
      )}

      <div className="rounded-cn-p border border-cn-p-line bg-cn-p-card p-5">
        <span className={LABEL_CLASS}>
          Your declaration <span className="text-cn-p-warn">*</span>
        </span>
        <label className="flex cursor-pointer items-start gap-3 text-sm leading-relaxed font-light text-cn-p-ink">
          <input
            type="checkbox"
            checked={Boolean(form.identity_declaration_accepted)}
            onChange={(event) =>
              onChange("identity_declaration_accepted", event.target.checked)
            }
            disabled={disabled}
            className="mt-0.5 h-4 w-4 shrink-0 accent-cn-p-accent"
          />
          <span>{IDENTITY_DECLARATION}</span>
        </label>
        {errors.identity_declaration_accepted && (
          <p className={ERROR_CLASS}>{errors.identity_declaration_accepted}</p>
        )}
      </div>

      <div className="space-y-4 rounded-cn-p border border-cn-p-accent-soft bg-cn-p-soft p-5">
        <div className="flex items-center gap-2">
          <HeartHandshake className="h-4 w-4 text-cn-p-soft-ink" />
          <h3 className="font-sans text-sm font-semibold text-cn-p-ink">
            How we treat each other here <span className="text-cn-p-warn">*</span>
          </h3>
        </div>

        <p className="text-[13px] leading-relaxed font-light text-cn-p-ink-2">
          This is a place full of other people&apos;s kids, so everybody here
          agrees to the same six things. Read them properly — an admin will.
        </p>

        <ol className="m-0 grid list-none gap-2.5 p-0">
          {CONDUCT_COMMITMENTS.map((commitment, index) => (
            <li
              key={commitment}
              className="flex items-start gap-3 rounded-xl border border-cn-p-line bg-cn-p-card p-3.5"
            >
              <span className="grid h-6 w-6 flex-none place-items-center rounded-full bg-cn-p-accent text-[11px] font-bold text-white">
                {index + 1}
              </span>
              <span className="min-w-0 text-[13px] leading-relaxed font-light text-cn-p-ink">
                {commitment}
              </span>
            </li>
          ))}
        </ol>

        <div className="rounded-xl border border-cn-p-line bg-cn-p-card p-4">
          <label className="flex cursor-pointer items-start gap-3 text-sm leading-relaxed font-light text-cn-p-ink">
            <input
              type="checkbox"
              checked={Boolean(form.conduct_declaration_accepted)}
              onChange={(event) =>
                onChange("conduct_declaration_accepted", event.target.checked)
              }
              disabled={disabled}
              className="mt-0.5 h-4 w-4 shrink-0 accent-cn-p-accent"
            />
            <span>{CONDUCT_DECLARATION}</span>
          </label>
          {errors.conduct_declaration_accepted && (
            <p className={ERROR_CLASS}>{errors.conduct_declaration_accepted}</p>
          )}
        </div>
      </div>
    </div>
  );
}

"use client";

import { useRef } from "react";
import { BadgeCheck, Film, HeartHandshake, Paperclip, ShieldCheck, Trash2 } from "lucide-react";
import {
  ACCEPTED_VIDEO_TYPES,
  IDENTITY_DECLARATION,
  MAX_VIDEO_SIZE_MB,
  SAFEGUARDING_COMMITMENTS,
  SAFEGUARDING_DECLARATION,
  verificationScript,
} from "@/constants/advisorOnboarding";
import { ERROR_CLASS, HINT_CLASS, LABEL_CLASS } from "../onboarding/fieldStyles";

/**
 * Step 5 — the identity check, and the safeguarding commitment.
 *
 * The identity half is the teacher application's, and works for the same
 * reason: a video of somebody's face proves very little on its own, because a
 * clip taken from a public profile shows a face just as well as one recorded
 * for us. What makes this evidence is the **code** — generated when the
 * application was created, shown here, and read out loud on camera, so the
 * recording can only have been made after the application existed and for it.
 * There is deliberately no "paste a link" alternative, unlike the optional
 * public video on the profile step: a link points at something already hosted
 * and already recorded, which is the one thing this cannot accept.
 *
 * The safeguarding half has **no counterpart on the teacher application**, and
 * it is the reason these are two applications rather than one. A teacher works
 * through recorded material and a classroom roster; an advisor sits alone with
 * one young person on video and answers questions about their money, their
 * contracts, their health or their family. The commitments are printed in
 * full rather than hidden behind a link, because somebody has to read them to
 * agree to them — and the reviewer's panel prints the same list, so an admin
 * approving an applicant can see exactly what was agreed to.
 *
 * The two declarations are ticked separately and stored separately. They are
 * different statements: one is about who the applicant is, the other about how
 * they will behave.
 */
export default function AdvisorVerificationStep({
  form,
  errors,
  onChange,
  onFileSelected,
  onRemoveFile,
  uploadedVideoUrl,
  uploadedVideoName,
  pendingFile,
  verificationCode,
  advisorName,
  disabled,
}) {
  const fileInputRef = useRef(null);

  const handleFileChange = (event) => {
    const selected = event.target.files?.[0] || null;
    onFileSelected(selected);
    // Let the same file be re-picked after a rejection, which a browser
    // otherwise suppresses because the input's value has not changed.
    event.target.value = "";
  };

  return (
    <div className="space-y-6">
      <div className="flex items-start gap-3 rounded-xl border border-cn-p-soft bg-cn-p-soft p-4">
        <ShieldCheck className="mt-0.5 h-4 w-4 shrink-0 text-cn-p-soft-ink" />
        <p className="text-sm leading-relaxed font-light text-cn-p-ink">
          This is a person checking your application, not face recognition. A reviewer
          watches your video, reads your documents and looks up the places you listed,
          and all three need to agree with each other. Nothing here is matched
          automatically against anything.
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
          &ldquo;{verificationScript(advisorName, verificationCode)}&rdquo;
        </blockquote>

        <ul className="list-disc space-y-1.5 pl-5 text-[13px] leading-relaxed font-light text-cn-p-ink-2 marker:text-cn-p-accent">
          <li>Record yourself, face to camera, in a reasonably lit room.</li>
          <li>Say the sentence above, including the code, out loud.</li>
          <li>
            Add a sentence or two about what you advise on if you like — the first part
            is what the review team has to hear.
          </li>
          <li>Thirty seconds is plenty. A phone camera is exactly right.</li>
        </ul>
      </div>

      <div className="space-y-4 rounded-cn-p border border-cn-p-line bg-cn-p-card p-5">
        <div className="flex items-center gap-2">
          <Film className="h-4 w-4 text-cn-p-accent" />
          <h3 className="font-sans text-sm font-semibold text-cn-p-ink">
            Upload your video <span className="text-cn-p-warn">*</span>
          </h3>
        </div>

        {uploadedVideoUrl && !pendingFile && (
          <div className="space-y-2">
            <video
              src={uploadedVideoUrl}
              controls
              preload="metadata"
              className="max-h-72 w-full rounded-xl bg-cn-p-ink"
            />
            <div className="flex items-center justify-between gap-3">
              <p className="truncate text-[11px] text-cn-p-ink-2">{uploadedVideoName}</p>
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

        <div className="flex flex-col gap-3 sm:flex-row sm:items-center">
          <button
            type="button"
            onClick={() => fileInputRef.current?.click()}
            disabled={disabled}
            className="inline-flex items-center gap-2 rounded-xl border border-cn-p-line bg-cn-p-page px-4 py-3 text-sm text-cn-p-ink transition hover:bg-cn-p-card disabled:opacity-60"
          >
            <Paperclip className="h-4 w-4" />
            {uploadedVideoUrl || pendingFile ? "Choose a different video" : "Choose a video"}
          </button>
          <p className="min-w-0 truncate text-xs text-cn-p-ink-2">
            {pendingFile ? `${pendingFile.name} — saves when you continue` : "No new file chosen"}
          </p>
          <input
            ref={fileInputRef}
            type="file"
            accept={ACCEPTED_VIDEO_TYPES}
            onChange={handleFileChange}
            disabled={disabled}
            className="hidden"
          />
        </div>
        {errors.verification_video ? (
          <p className={ERROR_CLASS}>{errors.verification_video}</p>
        ) : (
          <p className={HINT_CLASS}>
            MP4, WebM or MOV, up to {MAX_VIDEO_SIZE_MB}MB. Only the review team sees it —
            it is never shown on your advisor profile.
          </p>
        )}
      </div>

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

      {/* The half a teacher is never asked for. Printed in full, because
          somebody has to read it to agree to it — and the reviewer's panel
          prints the same list. */}
      <div className="space-y-4 rounded-cn-p border border-cn-p-accent-soft bg-cn-p-soft p-5">
        <div className="flex items-center gap-2">
          <HeartHandshake className="h-4 w-4 text-cn-p-soft-ink" />
          <h3 className="font-sans text-sm font-semibold text-cn-p-ink">
            Working with young people <span className="text-cn-p-warn">*</span>
          </h3>
        </div>

        <p className="text-[13px] leading-relaxed font-light text-cn-p-ink-2">
          Advisors meet students one to one, on video, and many of those students are
          under eighteen. These are the terms every advisor on this council works
          under. Read them properly — an admin will.
        </p>

        <ol className="m-0 grid list-none gap-2.5 p-0">
          {SAFEGUARDING_COMMITMENTS.map((commitment, index) => (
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
              checked={Boolean(form.safeguarding_declaration_accepted)}
              onChange={(event) =>
                onChange("safeguarding_declaration_accepted", event.target.checked)
              }
              disabled={disabled}
              className="mt-0.5 h-4 w-4 shrink-0 accent-cn-p-accent"
            />
            <span>{SAFEGUARDING_DECLARATION}</span>
          </label>
          {errors.safeguarding_declaration_accepted && (
            <p className={ERROR_CLASS}>{errors.safeguarding_declaration_accepted}</p>
          )}
        </div>
      </div>
    </div>
  );
}

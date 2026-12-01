"use client";

import { useRef } from "react";
import { BadgeCheck, Film, Paperclip, ShieldCheck, Trash2 } from "lucide-react";
import {
  ACCEPTED_VIDEO_TYPES,
  IDENTITY_DECLARATION,
  MAX_VIDEO_SIZE_MB,
  verificationScript,
} from "@/constants/teacherOnboarding";
import { ERROR_CLASS, HINT_CLASS, LABEL_CLASS } from "./fieldStyles";

/**
  * Step 5 — the identity check.
   *
   * A video of somebody's face proves very little on its own: a clip taken
   * from a public profile shows a face just as well as one recorded for us.
   * What makes this evidence is the **code** — generated when the application
   * was created, shown here, and read out loud on camera, so the recording
   * can only have been made after the application existed and for it.
   *
   * There is deliberately no "paste a link" alternative here, unlike the
   * optional public video on the profile step: a link points at something
   * already hosted and already recorded, which is the one thing this cannot
   * accept. The declaration underneath is signed separately, because a video
   * and a statement about who is in it are two different things to produce.
   */
export default function VerificationStep({
  form,
  errors,
  onChange,
  onFileSelected,
  onRemoveFile,
  uploadedVideoUrl,
  uploadedVideoName,
  pendingFile,
  verificationCode,
  teacherName,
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
      <div className="flex items-start gap-3 p-4 rounded-xl bg-cn-p-soft border border-cn-p-soft">
        <ShieldCheck className="w-4 h-4 text-cn-p-soft-ink shrink-0 mt-0.5" />
        <p className="text-sm text-cn-p-ink font-light leading-relaxed">
          This is a person checking your application, not face recognition. A reviewer
          watches your video, reads your documents and opens the profiles you listed, and
          all three need to agree with each other. Nothing here is matched automatically
          against anything.
        </p>
      </div>

      <div className="p-5 bg-cn-p-card border border-cn-p-line rounded-cn-p space-y-4">
        <div className="flex items-center gap-2">
          <BadgeCheck className="w-4 h-4 text-cn-p-accent" />
          <h3 className="text-sm font-semibold font-sans text-cn-p-ink">Say this on camera</h3>
        </div>

        <div className="p-4 rounded-xl bg-cn-p-page border border-cn-p-line text-center">
          <p className="text-[10px] font-sans text-cn-p-ink-2 font-medium mb-1.5">
            Your verification code
          </p>
          <p className="text-2xl font-semibold tracking-[0.12em] text-cn-p-ink select-all">
            {verificationCode || "—"}
          </p>
        </div>

        <blockquote className="text-sm text-cn-p-ink font-light leading-relaxed border-l-2 border-cn-p-accent pl-4">
          “{verificationScript(teacherName, verificationCode)}”
        </blockquote>

        <ul className="space-y-1.5 pl-5 list-disc marker:text-cn-p-accent text-[13px] text-cn-p-ink-2 font-light leading-relaxed">
          <li>Record yourself, face to camera, in a reasonably lit room.</li>
          <li>Say the sentence above, including the code, out loud.</li>
          <li>
            Add a sentence or two about what you teach if you like — the first part is what
            the review team has to hear.
          </li>
          <li>Thirty seconds is plenty. A phone camera is exactly right.</li>
        </ul>
      </div>

      <div className="p-5 bg-cn-p-card border border-cn-p-line rounded-cn-p space-y-4">
        <div className="flex items-center gap-2">
          <Film className="w-4 h-4 text-cn-p-accent" />
          <h3 className="text-sm font-semibold font-sans text-cn-p-ink">
            Upload your video <span className="text-cn-p-warn">*</span>
          </h3>
        </div>

        {uploadedVideoUrl && !pendingFile && (
          <div className="space-y-2">
            <video
              src={uploadedVideoUrl}
              controls
              preload="metadata"
              className="w-full max-h-72 rounded-xl bg-cn-p-ink"
            />
            <div className="flex items-center justify-between gap-3">
              <p className="text-[11px] text-cn-p-ink-2 truncate">{uploadedVideoName}</p>
              <button
                type="button"
                onClick={onRemoveFile}
                disabled={disabled}
                className="inline-flex items-center gap-1.5 text-[11px] text-cn-p-ink-2 hover:text-cn-p-warn transition disabled:opacity-60"
              >
                <Trash2 className="w-3.5 h-3.5" />
                Remove
              </button>
            </div>
          </div>
        )}

        <div className="flex flex-col sm:flex-row sm:items-center gap-3">
          <button
            type="button"
            onClick={() => fileInputRef.current?.click()}
            disabled={disabled}
            className="inline-flex items-center gap-2 px-4 py-3 rounded-xl border border-cn-p-line bg-cn-p-page hover:bg-cn-p-card text-sm text-cn-p-ink transition disabled:opacity-60"
          >
            <Paperclip className="w-4 h-4" />
            {uploadedVideoUrl || pendingFile ? "Choose a different video" : "Choose a video"}
          </button>
          <p className="text-xs text-cn-p-ink-2 truncate min-w-0">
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
            MP4, WebM or MOV, up to {MAX_VIDEO_SIZE_MB}MB. Only the review team sees it — it
            is never shown on your public profile.
          </p>
        )}
      </div>

      <div className="p-5 bg-cn-p-card border border-cn-p-line rounded-cn-p">
        <span className={LABEL_CLASS}>
          Your declaration <span className="text-cn-p-warn">*</span>
        </span>
        <label className="flex items-start gap-3 text-sm text-cn-p-ink font-light leading-relaxed cursor-pointer">
          <input
            type="checkbox"
            checked={Boolean(form.identity_declaration_accepted)}
            onChange={(event) =>
              onChange("identity_declaration_accepted", event.target.checked)
            }
            disabled={disabled}
            className="mt-0.5 w-4 h-4 accent-cn-p-accent shrink-0"
          />
          <span>{IDENTITY_DECLARATION}</span>
        </label>
        {errors.identity_declaration_accepted && (
          <p className={ERROR_CLASS}>{errors.identity_declaration_accepted}</p>
        )}
      </div>
    </div>
  );
}

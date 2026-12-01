"use client";

import { useEffect, useRef, useState } from "react";
import { Check, Paperclip, X } from "lucide-react";
import Modal from "@/components/ui/Modal";
import { PortalButton } from "../shell/PortalUI";

// The portal's own field: one type scale across the quests screen and the
// dialogs it opens (see BookMeetingDialog, which sets the same shape).
const FIELD_CLASS =
  "w-full rounded-cn-p-sm border border-cn-p-line-2 bg-cn-p-card px-3.5 py-2.5 text-sm text-cn-p-ink placeholder:text-cn-p-muted focus-visible:outline-2 focus-visible:outline-offset-1 focus-visible:outline-cn-p-accent";
const LABEL_CLASS = "block text-sm font-semibold text-cn-p-ink";

// Mirrors quests/validators.py so a bad file is caught before upload.
const ACCEPTED_PROOF = ".jpg,.jpeg,.png,.webp,.gif,.mp4,.mov,.webm";
const VIDEO_EXTENSIONS = [".mp4", ".mov", ".webm"];
const MAX_IMAGE_MB = 10;
const MAX_VIDEO_MB = 50;

function validateProof(file) {
  const name = file.name.toLowerCase();
  const isVideo = VIDEO_EXTENSIONS.some((extension) => name.endsWith(extension));
  const limitMb = isVideo ? MAX_VIDEO_MB : MAX_IMAGE_MB;

  if (file.size > limitMb * 1024 * 1024) {
    return `Proof must not exceed ${limitMb}MB for this file type.`;
  }
  return null;
}

/**
 * Confirms a task completion. Opened from a task card's "I Did This".
 *
 * A modal rather than an inline panel because the tasks sit in a grid, and
 * expanding one card in place would reflow every card beside it.
 *
 * Every field is optional: completion is self-attested (no admin review
 * queue), so proof is only ever a keepsake for the student's own history.
 */
export default function QuestCompleteModal({ isOpen, onClose, quest, onConfirm, isSubmitting }) {
  const [reflection, setReflection] = useState("");
  const [proofUrl, setProofUrl] = useState("");
  const [proofFile, setProofFile] = useState(null);
  const [fileError, setFileError] = useState("");
  const fileInputRef = useRef(null);

  // Reset between quests so one task's note doesn't follow the student into
  // the next card they open.
  useEffect(() => {
    if (!isOpen) return;
    setReflection("");
    setProofUrl("");
    setProofFile(null);
    setFileError("");
  }, [isOpen, quest?.id]);

  const handleFileChange = (event) => {
    const file = event.target.files?.[0];
    if (!file) {
      setProofFile(null);
      setFileError("");
      return;
    }

    const error = validateProof(file);
    if (error) {
      setFileError(error);
      setProofFile(null);
      if (fileInputRef.current) fileInputRef.current.value = "";
      return;
    }

    setFileError("");
    setProofFile(file);
  };

  const clearFile = () => {
    setProofFile(null);
    setFileError("");
    if (fileInputRef.current) fileInputRef.current.value = "";
  };

  const handleSubmit = (event) => {
    event.preventDefault();
    if (fileError) return;
    onConfirm({
      reflection: reflection.trim(),
      proofUrl: proofUrl.trim(),
      proofFile,
    });
  };

  return (
    <Modal
      isOpen={isOpen}
      onClose={isSubmitting ? undefined : onClose}
      icon={Check}
      title="Nice work — log it"
      subtitle={quest?.title}
      maxWidth="max-w-lg"
    >
      <form onSubmit={handleSubmit} className="space-y-5">
        <div className="rounded-cn-p-sm border border-cn-p-line bg-cn-p-page p-3.5">
          <p className="text-sm leading-relaxed text-cn-p-ink-2">
            We take you at your word — notes and proof are optional, and only ever for your own
            record. Your reward points are added as soon as you confirm.
          </p>
        </div>

        <div>
          <label
            htmlFor="quest-reflection"
            className={`${LABEL_CLASS} mb-2`}
          >
            What did you do? (optional)
          </label>
          <textarea
            id="quest-reflection"
            rows={3}
            maxLength={2000}
            value={reflection}
            onChange={(event) => setReflection(event.target.value)}
            placeholder="Removed 3 posts from freshman year that didn't match my brand."
            className={`${FIELD_CLASS} resize-none`}
          />
        </div>

        <div>
          <label
            htmlFor="quest-proof-url"
            className={`${LABEL_CLASS} mb-2`}
          >
            Link (optional)
          </label>
          <input
            id="quest-proof-url"
            type="url"
            value={proofUrl}
            onChange={(event) => setProofUrl(event.target.value)}
            placeholder="https://instagram.com/p/..."
            className={FIELD_CLASS}
          />
        </div>

        <div>
          <span className={`${LABEL_CLASS} mb-2`}>
            {quest?.proof_hint || "Screenshot or clip (optional)"}
          </span>

          {proofFile ? (
            <div className="flex items-center justify-between gap-3 rounded-cn-p-sm border border-cn-p-line bg-cn-p-page px-3.5 py-2.5">
              <span className="inline-flex min-w-0 items-center gap-2 text-sm text-cn-p-ink">
                <Paperclip className="h-3.5 w-3.5 shrink-0 text-cn-p-accent" />
                <span className="truncate">{proofFile.name}</span>
              </span>
              <button
                type="button"
                onClick={clearFile}
                className="shrink-0 text-cn-p-ink-2 transition-colors duration-150 hover:text-cn-p-ink"
                aria-label="Remove attached file"
              >
                <X className="w-4 h-4" />
              </button>
            </div>
          ) : (
            <input
              ref={fileInputRef}
              type="file"
              accept={ACCEPTED_PROOF}
              onChange={handleFileChange}
              className="block w-full cursor-pointer text-sm text-cn-p-ink-2 file:mr-3 file:cursor-pointer file:rounded-cn-p-sm file:border file:border-cn-p-line file:bg-cn-p-page file:px-4 file:py-2 file:text-[13px] file:font-semibold file:text-cn-p-ink"
            />
          )}

          {fileError && <p className="mt-2 text-sm text-cn-p-warn">{fileError}</p>}
        </div>

        <div className="flex flex-col-reverse gap-3 pt-1 sm:flex-row sm:justify-end">
          <PortalButton variant="sec" onClick={onClose} disabled={isSubmitting}>
            Cancel
          </PortalButton>
          <PortalButton
            type="submit"
            disabled={isSubmitting || Boolean(fileError)}
          >
            <Check className="h-4 w-4" />
            {isSubmitting
              ? "Saving..."
              : `Complete +${quest?.points_reward ?? 0} reward points`}
          </PortalButton>
        </div>
      </form>
    </Modal>
  );
}

"use client";

import { useState } from "react";
import {
  BadgeCheck,
  ChevronDown,
  ChevronUp,
  Home,
  Loader2,
  Mail,
  Phone,
  Quote,
  ShieldAlert,
  Trash2,
  UserRound,
} from "lucide-react";
import CredentialPreview from "@/components/features/teachers/onboarding/CredentialPreview";
import DiditVerifyPanel from "./DiditVerifyPanel";

/**
 * One parent or guardian on a student's application.
 *
 * `readOnly` is what the admin review modal and the applicant's own read-only
 * summary render it with: the same row, minus the controls, so everybody is
 * looking at the same list — the convention `CredentialRow` set.
 *
 * **The email is given the most prominence the row has**, because that is the
 * whole reason this section exists: it is the only thing on a student's
 * application that the applicant does not control, and the one detail a
 * reviewer can act on by writing to a real adult and asking. The primary chip
 * is beside it for the same reason — "contact the parent" has to resolve to
 * one address, and this row says which.
 *
 * **The adult's own ID opens inside the row** (Dec 2026), never in a new tab
 * and never in a dialog — `CredentialRow`'s rule, for `CredentialRow`'s
 * reasons: a reviewer reads evidence against the rest of the application, and
 * this row already sits inside the review modal, where a nested `Modal`
 * renders off screen. It is shown on the applicant's own summary too, because
 * an applicant who cannot open what was attached cannot tell the photograph
 * came out unreadable, which is exactly the error the review then has to
 * catch.
 */
export default function StudentGuardianRow({
  guardian,
  onMakePrimary,
  onDelete,
  isSaving = false,
  isDeleting = false,
  readOnly = false,
  diditEnabled = false,
  onDiditUpdated,
}) {
  // Closed until asked for — rendering a PDF costs a fetch and a canvas per
  // page, and an application may carry four adults.
  const [isIdOpen, setIsIdOpen] = useState(false);
  const idPanelId = `student-guardian-${guardian.id}-id`;

  return (
    <li className="flex items-start gap-3 rounded-xl border border-cn-p-line bg-cn-p-page p-4">
      <span className="flex h-9 w-9 shrink-0 items-center justify-center rounded-lg border border-cn-p-line bg-cn-p-card text-cn-p-accent">
        <UserRound className="h-4 w-4" />
      </span>

      <div className="min-w-0 flex-1">
        <div className="flex flex-wrap items-center gap-2">
          <p className="truncate text-sm font-semibold text-cn-p-ink">
            {guardian.display_name}
          </p>
          <span className="shrink-0 rounded border border-cn-p-line bg-cn-p-card px-2 py-0.5 text-[10px] text-cn-p-ink-2">
            {guardian.relationship_display}
          </span>
          {guardian.is_primary && (
            <span className="shrink-0 rounded border border-cn-p-accent-soft bg-cn-p-ok-bg px-2 py-0.5 text-[10px] text-cn-p-accent">
              We contact them first
            </span>
          )}
        </div>

        <p className="mt-1.5 flex min-w-0 items-center gap-1.5 text-[11px] text-cn-p-ink-2">
          <Mail className="h-3 w-3 shrink-0 text-cn-p-accent" />
          <span className="truncate">{guardian.email}</span>
        </p>
        {guardian.phone_number && (
          <p className="mt-1 flex min-w-0 items-center gap-1.5 text-[11px] text-cn-p-ink-2">
            <Phone className="h-3 w-3 shrink-0" />
            <span className="truncate">{guardian.phone_number}</span>
          </p>
        )}
        {guardian.lives_with_student && (
          <p className="mt-1 flex items-center gap-1.5 text-[11px] text-cn-p-ink-2">
            <Home className="h-3 w-3 shrink-0" />
            Lives with them
          </p>
        )}

        {/* Said either way round, because an entry carrying neither half is
            a contact detail rather than evidence, and on a minor's
            application that is a gap rather than a choice. */}
        <p
          className={`mt-2 flex items-center gap-1.5 text-[11px] ${
            guardian.is_verified_adult ? "text-cn-p-accent" : "text-cn-p-ink-2"
          }`}
        >
          {guardian.is_verified_adult ? (
            <BadgeCheck className="h-3.5 w-3.5 shrink-0" />
          ) : (
            <ShieldAlert className="h-3.5 w-3.5 shrink-0" />
          )}
          {guardian.is_verified_adult
            ? diditEnabled
              ? "Confirmed — ID check approved"
              : "Confirmed — ID front & back and face video attached"
            : guardian.has_id_document ||
                guardian.has_id_document_back ||
                guardian.has_face_video ||
                guardian.identity_confirmed
              ? "Identity evidence incomplete"
              : "No identity confirmation or ID"}
        </p>

        {guardian.verification_comment && (
          <p className="mt-2 flex gap-1.5 rounded-lg border border-cn-p-line bg-cn-p-card p-2.5 text-[11px] leading-relaxed font-light text-cn-p-ink-2">
            <Quote className="h-3 w-3 shrink-0 text-cn-p-ink-2" />
            <span className="min-w-0 break-words whitespace-pre-wrap">
              {guardian.verification_comment}
            </span>
          </p>
        )}

        {diditEnabled && !readOnly && !guardian.is_verified_adult && (
          <div className="mt-3">
            <DiditVerifyPanel
              guardianId={guardian.id}
              status={guardian.didit_status}
              title="Parent or guardian ID check"
              description="The adult verifies on their phone or webcam: photograph the ID, then take a selfie."
              onUpdated={onDiditUpdated}
            />
          </div>
        )}

        {(guardian.id_document_url ||
          guardian.id_document_back_url ||
          guardian.face_video_url) && (
          <div className="mt-2">
            <button
              type="button"
              onClick={() => setIsIdOpen((open) => !open)}
              aria-expanded={isIdOpen}
              aria-controls={idPanelId}
              className="inline-flex h-7 items-center gap-1.5 rounded-lg border border-cn-p-line bg-cn-p-card px-2.5 text-[11px] font-semibold text-cn-p-ink-2 transition hover:border-cn-p-accent hover:text-cn-p-accent"
            >
              {isIdOpen ? "Hide evidence" : "View ID & face"}
              {isIdOpen ? (
                <ChevronUp className="h-3 w-3" />
              ) : (
                <ChevronDown className="h-3 w-3" />
              )}
            </button>
            {/* Mounted only while open, so a queue of applications does not
                fetch and render every parent's passport at once. */}
            {isIdOpen && (
              <div
                id={idPanelId}
                className="mt-2 space-y-2 rounded-xl border border-cn-p-line bg-cn-p-card p-2.5"
              >
                {guardian.id_document_url && (
                  <CredentialPreview
                    url={guardian.id_document_url}
                    title={`${guardian.display_name} — ID front`}
                    originalName={guardian.id_document_name}
                  />
                )}
                {guardian.id_document_back_url && (
                  <CredentialPreview
                    url={guardian.id_document_back_url}
                    title={`${guardian.display_name} — ID back`}
                    originalName={guardian.id_document_back_name}
                  />
                )}
                {guardian.face_video_url && (
                  <video
                    src={guardian.face_video_url}
                    controls
                    className="max-h-48 w-full rounded-lg border border-cn-p-line bg-cn-p-page"
                  >
                    {guardian.face_video_name || "Face video"}
                  </video>
                )}
              </div>
            )}
          </div>
        )}
      </div>

      {!readOnly && (
        <div className="flex shrink-0 items-center gap-1">
          {!guardian.is_primary && (
            <button
              type="button"
              onClick={() => onMakePrimary(guardian)}
              disabled={isSaving || isDeleting}
              title={`Contact ${guardian.display_name} first`}
              className="h-8 rounded-lg px-2 text-[11px] text-cn-p-ink-2 transition hover:bg-cn-p-card hover:text-cn-p-accent disabled:opacity-60"
            >
              {isSaving ? (
                <Loader2 className="h-3.5 w-3.5 animate-spin" />
              ) : (
                "Contact them first"
              )}
            </button>
          )}
          <button
            type="button"
            onClick={() => onDelete(guardian)}
            disabled={isSaving || isDeleting}
            title={`Remove ${guardian.display_name}`}
            aria-label={`Remove ${guardian.display_name}`}
            className="flex h-8 w-8 items-center justify-center rounded-lg text-cn-p-ink-2 transition hover:bg-cn-p-card hover:text-cn-p-warn disabled:opacity-60"
          >
            {isDeleting ? (
              <Loader2 className="h-4 w-4 animate-spin" />
            ) : (
              <Trash2 className="h-4 w-4" />
            )}
          </button>
        </div>
      )}
    </li>
  );
}

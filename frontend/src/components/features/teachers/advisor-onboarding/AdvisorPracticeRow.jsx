"use client";

import {
  Building2,
  ExternalLink,
  Landmark,
  Loader2,
  ShieldCheck,
  Trash2,
} from "lucide-react";

/**
 * One place the applicant practises.
 *
 * `readOnly` is what the admin review modal and the applicant's own read-only
 * summary render it with: the same row, minus the controls, so everybody is
 * looking at the same list — the convention `CredentialRow` set.
 *
 * **What a reviewer can check is given the most prominence the row has**,
 * because that is the whole reason this section exists. For most entries that
 * is a link; for a lawyer, an accountant or a licensed adviser it is a
 * registration number and the body that issued it, which is often the only
 * public record of them there is. The row shows whichever the entry carries
 * rather than preferring one, since demanding the wrong one of a whole
 * profession is how an application gets set aside for the wrong reason.
 */
export default function AdvisorPracticeRow({
  practice,
  onToggleCurrent,
  onDelete,
  isSaving = false,
  isDeleting = false,
  readOnly = false,
}) {
  const Icon = practice.is_registered ? Landmark : Building2;
  const meta = [practice.role, practice.started_year ? `since ${practice.started_year}` : null]
    .filter(Boolean)
    .join(" · ");

  return (
    <li className="flex items-start gap-3 rounded-xl border border-cn-p-line bg-cn-p-page p-4">
      <span className="flex h-9 w-9 shrink-0 items-center justify-center rounded-lg border border-cn-p-line bg-cn-p-card text-cn-p-accent">
        <Icon className="h-4 w-4" />
      </span>

      <div className="min-w-0 flex-1">
        <div className="flex flex-wrap items-center gap-2">
          <p className="truncate text-sm font-semibold text-cn-p-ink">
            {practice.display_name}
          </p>
          <span
            className={`shrink-0 rounded border px-2 py-0.5 text-[10px] ${
              practice.is_current
                ? "border-cn-p-accent-soft bg-cn-p-ok-bg text-cn-p-accent"
                : "border-cn-p-line bg-cn-p-card text-cn-p-ink-2"
            }`}
          >
            {practice.is_current ? "Here now" : "Previously"}
          </span>
        </div>
        {practice.display_name !== practice.practice_type_display && (
          <p className="mt-0.5 text-xs font-light text-cn-p-ink-2">
            {practice.practice_type_display}
          </p>
        )}
        {meta && <p className="mt-1 truncate text-[11px] text-cn-p-ink-2">{meta}</p>}

        {practice.registration_number && (
          <p className="mt-1.5 flex min-w-0 items-center gap-1.5 text-[11px] text-cn-p-ink-2">
            <ShieldCheck className="h-3 w-3 shrink-0 text-cn-p-accent" />
            <span className="truncate">
              {practice.registration_number}
              {practice.regulator ? ` · ${practice.regulator}` : ""}
            </span>
          </p>
        )}

        {practice.profile_url && (
          <a
            href={practice.profile_url}
            target="_blank"
            rel="noopener noreferrer"
            className="mt-1.5 inline-flex max-w-full items-center gap-1.5 text-[11px] text-cn-p-accent transition hover:text-cn-p-accent-hover"
          >
            <ExternalLink className="h-3 w-3 shrink-0" />
            <span className="truncate">{practice.profile_url}</span>
          </a>
        )}
      </div>

      {!readOnly && (
        <div className="flex shrink-0 items-center gap-1">
          <button
            type="button"
            onClick={() => onToggleCurrent(practice)}
            disabled={isSaving || isDeleting}
            title={
              practice.is_current
                ? "Mark as somewhere you used to be"
                : "Mark as somewhere you are now"
            }
            className="h-8 rounded-lg px-2 text-[11px] text-cn-p-ink-2 transition hover:bg-cn-p-card hover:text-cn-p-accent disabled:opacity-60"
          >
            {isSaving ? (
              <Loader2 className="h-3.5 w-3.5 animate-spin" />
            ) : practice.is_current ? (
              "Not any more"
            ) : (
              "I'm here now"
            )}
          </button>
          <button
            type="button"
            onClick={() => onDelete(practice)}
            disabled={isSaving || isDeleting}
            title={`Remove ${practice.display_name}`}
            aria-label={`Remove ${practice.display_name}`}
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

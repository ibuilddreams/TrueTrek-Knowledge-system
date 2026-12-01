"use client";

import { ExternalLink, GraduationCap, Globe, Loader2, Trash2, Users } from "lucide-react";

/**
  * One place the applicant teaches.
   *
   * `readOnly` is what the admin review modal renders it with: the same row,
   * minus the controls, so a reviewer sees exactly the list the applicant
   * sees — the convention `CredentialRow` set.
   *
   * The link is given the most prominence the row has, because opening it is
   * the whole reason this section exists: it is the one claim in an
   * application a reviewer can check against something the applicant does not
   * control.
   */
export default function TeachingPlatformRow({
  platform,
  onToggleCurrent,
  onDelete,
  isSaving = false,
  isDeleting = false,
  readOnly = false,
}) {
  const Icon = platform.is_online ? Globe : GraduationCap;
  const meta = [
    platform.role,
    platform.learners_taught
      ? `${Number(platform.learners_taught).toLocaleString()} learners`
      : null,
  ]
    .filter(Boolean)
    .join(" · ");

  return (
    <li className="flex items-start gap-3 p-4 bg-cn-p-page border border-cn-p-line rounded-xl">
      <span className="w-9 h-9 shrink-0 rounded-lg bg-cn-p-card border border-cn-p-line text-cn-p-accent flex items-center justify-center">
        <Icon className="w-4 h-4" />
      </span>

      <div className="min-w-0 flex-1">
        <div className="flex flex-wrap items-center gap-2">
          <p className="text-sm font-semibold text-cn-p-ink truncate">
            {platform.display_name}
          </p>
          <span
            className={`text-[10px] px-2 py-0.5 rounded border shrink-0 ${
              platform.is_current
                ? "bg-cn-p-ok-bg border-cn-p-accent-soft text-cn-p-accent"
                : "bg-cn-p-card border-cn-p-line text-cn-p-ink-2"
            }`}
          >
            {platform.is_current ? "Teaching now" : "Previously"}
          </span>
        </div>
        {platform.display_name !== platform.platform_display && (
          <p className="text-xs text-cn-p-ink-2 font-light mt-0.5">
            {platform.platform_display}
          </p>
        )}
        {meta && (
          <p className="text-[11px] text-cn-p-ink-2 mt-1 flex items-center gap-1.5">
            {platform.learners_taught ? <Users className="w-3 h-3 shrink-0" /> : null}
            <span className="truncate">{meta}</span>
          </p>
        )}
        {platform.profile_url && (
          <a
            href={platform.profile_url}
            target="_blank"
            rel="noopener noreferrer"
            className="mt-1.5 inline-flex items-center gap-1.5 text-[11px] text-cn-p-accent hover:text-cn-p-accent-hover transition max-w-full"
          >
            <ExternalLink className="w-3 h-3 shrink-0" />
            <span className="truncate">{platform.profile_url}</span>
          </a>
        )}
      </div>

      {!readOnly && (
        <div className="flex items-center gap-1 shrink-0">
          <button
            type="button"
            onClick={() => onToggleCurrent(platform)}
            disabled={isSaving || isDeleting}
            title={
              platform.is_current
                ? "Mark as somewhere you used to teach"
                : "Mark as somewhere you teach now"
            }
            className="px-2 h-8 rounded-lg text-[11px] text-cn-p-ink-2 hover:text-cn-p-accent hover:bg-cn-p-card transition disabled:opacity-60"
          >
            {isSaving ? (
              <Loader2 className="w-3.5 h-3.5 animate-spin" />
            ) : platform.is_current ? (
              "Not any more"
            ) : (
              "I teach here now"
            )}
          </button>
          <button
            type="button"
            onClick={() => onDelete(platform)}
            disabled={isSaving || isDeleting}
            title={`Remove ${platform.display_name}`}
            aria-label={`Remove ${platform.display_name}`}
            className="w-8 h-8 rounded-lg flex items-center justify-center text-cn-p-ink-2 hover:text-cn-p-warn hover:bg-cn-p-card transition disabled:opacity-60"
          >
            {isDeleting ? (
              <Loader2 className="w-4 h-4 animate-spin" />
            ) : (
              <Trash2 className="w-4 h-4" />
            )}
          </button>
        </div>
      )}
    </li>
  );
}

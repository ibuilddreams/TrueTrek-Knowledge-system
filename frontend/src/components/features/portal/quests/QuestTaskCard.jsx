"use client";

import { Check, Clock, ExternalLink, Paperclip, SkipForward } from "lucide-react";
import PortalCard from "../shell/PortalCard";
import { PortalButton, PortalPill } from "../shell/PortalUI";
import { getQuestCategoryMeta, QUEST_DIFFICULTY_TONE } from "./questConstants";

/**
 * One task on the daily dashboard.
 *
 * The primary action is a full-width "I Did This" button rather than a small
 * link: completing a quest is the single thing a student comes to this
 * screen to do, and the earlier compact variant left that unclear.
 *
 * Type is the portal's throughout — `PortalPill` for the two chips, `text-sm`
 * for body copy, `PortalButton` for the actions — so a quest card and the
 * drill card beside it in the same tab strip read as one screen.
 */
export default function QuestTaskCard({ assignment, onComplete, onSkip, isBusy = false }) {
  const { quest } = assignment;
  const isCompleted = assignment.status === "COMPLETED";
  const isSkipped = assignment.status === "SKIPPED";

  const categoryMeta = getQuestCategoryMeta(quest.category);
  const CategoryIcon = categoryMeta.icon;

  return (
    <PortalCard
      // A ring rather than a second `border-*` class: `PortalCard` already
      // sets the border, and Tailwind resolves two utilities for one property
      // by the order the stylesheet emits them, not the order they are written
      // in (the note `PortalCard` leaves about its own `bg-*`).
      className={`relative flex flex-col gap-4 overflow-hidden p-5 transition-colors ${
        isCompleted ? "ring-1 ring-cn-p-accent-soft ring-inset" : ""
      } ${isSkipped ? "opacity-60" : ""}`}
    >
      <div className="flex items-start justify-between gap-3">
        <div
          className={`flex h-11 w-11 shrink-0 items-center justify-center rounded-cn-p-sm border ${categoryMeta.tone}`}
        >
          <CategoryIcon className="h-5 w-5" />
        </div>

        <div className="flex flex-wrap items-center justify-end gap-2">
          <PortalPill>{quest.category_display}</PortalPill>
          <PortalPill tone={QUEST_DIFFICULTY_TONE[quest.difficulty] || "blue"}>
            {quest.difficulty_display}
          </PortalPill>
        </div>
      </div>

      <div className="min-w-0">
        <h3 className="text-base leading-snug font-bold text-cn-p-ink">{quest.title}</h3>
        <p className="mt-1.5 text-sm leading-relaxed text-cn-p-ink-2">{quest.instructions}</p>
      </div>

      <div className="flex items-center gap-3 text-sm">
        <span className="font-bold tabular-nums text-cn-p-ink">
          {isCompleted ? `+${assignment.points_awarded}` : `+${quest.points_reward}`}
          <span className="ml-1 font-normal text-cn-p-ink-2">reward pts</span>
        </span>
        <span className="inline-flex items-center gap-1 text-cn-p-ink-2">
          <Clock className="h-3.5 w-3.5" />
          {quest.estimated_minutes} min
        </span>
      </div>

      {isCompleted && assignment.reflection && (
        <div className="rounded-cn-p-sm border border-cn-p-line bg-cn-p-page p-3">
          <p className="mb-1 text-xs font-semibold text-cn-p-ink-2">Your note</p>
          <p className="text-sm leading-relaxed text-cn-p-ink">{assignment.reflection}</p>
        </div>
      )}

      {isCompleted && (assignment.proof_file_url || assignment.proof_url) && (
        <div className="flex flex-wrap items-center gap-3">
          {assignment.proof_file_url && (
            <a
              href={assignment.proof_file_url}
              target="_blank"
              rel="noopener noreferrer"
              className="inline-flex items-center gap-1.5 text-[13px] font-semibold text-cn-p-accent hover:underline"
            >
              <Paperclip className="h-3.5 w-3.5" />
              {assignment.proof_original_name || "View proof"}
            </a>
          )}
          {assignment.proof_url && (
            <a
              href={assignment.proof_url}
              target="_blank"
              rel="noopener noreferrer"
              className="inline-flex items-center gap-1.5 text-[13px] font-semibold text-cn-p-accent hover:underline"
            >
              <ExternalLink className="h-3.5 w-3.5" />
              Open link
            </a>
          )}
        </div>
      )}

      <div className="mt-auto pt-1">
        {isCompleted ? (
          <div className="inline-flex h-11 w-full items-center justify-center gap-2 rounded-cn-p-sm border border-cn-p-accent-soft bg-cn-p-soft text-sm font-semibold text-cn-p-accent">
            <Check className="h-4 w-4" />
            Completed
          </div>
        ) : isSkipped ? (
          <div className="inline-flex h-11 w-full items-center justify-center gap-2 rounded-cn-p-sm border border-cn-p-line bg-cn-p-page text-sm font-semibold text-cn-p-ink-2">
            Skipped for today
          </div>
        ) : (
          <div className="space-y-2">
            <PortalButton
              onClick={() => onComplete?.(assignment)}
              disabled={isBusy}
              className="w-full"
            >
              <Check className="h-4 w-4" />
              I did this
            </PortalButton>
            <button
              type="button"
              onClick={() => onSkip?.(assignment)}
              disabled={isBusy}
              className="inline-flex h-9 w-full items-center justify-center gap-1.5 rounded-cn-p-sm text-[13px] font-semibold text-cn-p-ink-2 transition-colors duration-150 hover:bg-cn-p-page hover:text-cn-p-ink disabled:cursor-not-allowed disabled:opacity-50"
            >
              <SkipForward className="h-3.5 w-3.5" />
              Skip for today
            </button>
          </div>
        )}
      </div>
    </PortalCard>
  );
}

"use client";

import { Building2, Loader2, Lock, RotateCcw, ShieldAlert } from "lucide-react";
import { isMatchRunWorking } from "@/lib/brandKit";
import PortalCard from "../shell/PortalCard";
import { PortalButton } from "../shell/PortalUI";
import SponsorMatchCard from "./SponsorMatchCard";

/**
 * The shortlist of businesses that would sponsor this athlete.
 *
 * Gated on the review, not on a button: a kit that is not ready is a wasted
 * first impression, and the server refuses a run below the bar anyway
 * (`kit_services.match_readiness`). So the locked state shows the server's own
 * reason rather than a second copy of the rule that could disagree with it.
 */
export default function SponsorMatchPanel({ kit, onStartMatching, isStarting }) {
  const run = kit.match_run;
  const isWorking = isMatchRunWorking(run);
  const matches = run?.status === "COMPLETED" ? run.matches || [] : [];

  if (!kit.can_match_sponsors) {
    return (
      <PortalCard className="p-6">
        <div className="flex gap-4">
          <span className="grid h-10 w-10 flex-none place-items-center rounded-cn-p-sm bg-cn-p-neutral-bg text-cn-p-ink-2">
            <Lock className="h-5 w-5" />
          </span>
          <div className="min-w-0">
            <h3 className="text-sm font-bold text-cn-p-ink">Sponsor matches</h3>
            <p className="mt-1.5 text-[13px] leading-relaxed text-cn-p-ink-2">
              {kit.match_blocked_reason ||
                `Get your kit to ${kit.min_match_score}/100 and we'll show you the kinds of business that would back you.`}
            </p>
          </div>
        </div>
      </PortalCard>
    );
  }

  if (isWorking) {
    return (
      <PortalCard className="flex flex-col items-center gap-3 p-10 text-center">
        <span className="grid h-12 w-12 place-items-center rounded-cn-p-sm bg-cn-p-soft text-cn-p-accent">
          <Loader2 className="h-5 w-5 animate-spin" />
        </span>
        <h3 className="text-base font-bold text-cn-p-ink">Finding your matches</h3>
        <p className="max-w-sm text-[13px] leading-relaxed text-cn-p-ink-2">
          We&apos;re working out which kinds of business your kit actually fits, and drafting
          the email to each one.
        </p>
      </PortalCard>
    );
  }

  if (run?.status === "FAILED") {
    return (
      <PortalCard className="flex flex-col items-center gap-3 p-8 text-center">
        <h3 className="text-base font-bold text-cn-p-ink">We couldn&apos;t finish that shortlist</h3>
        <p className="max-w-sm text-[13px] text-cn-p-ink-2">
          {run.error_message || "Something went wrong while matching your kit."}
        </p>
        <PortalButton size="sm" onClick={onStartMatching} disabled={isStarting}>
          <RotateCcw className="h-3.5 w-3.5" />
          Try again
        </PortalButton>
      </PortalCard>
    );
  }

  if (matches.length === 0) {
    return (
      <PortalCard className="p-6">
        <div className="flex flex-col gap-4 sm:flex-row sm:items-center">
          <span className="grid h-10 w-10 flex-none place-items-center rounded-cn-p-sm bg-cn-p-soft text-cn-p-accent">
            <Building2 className="h-5 w-5" />
          </span>
          <div className="min-w-0 flex-1">
            <h3 className="text-sm font-bold text-cn-p-ink">Your kit is ready to send</h3>
            <p className="mt-1 text-[13px] leading-relaxed text-cn-p-ink-2">
              See the kinds of business that fit what you offer, and get a draft email for
              each one.
            </p>
          </div>
          <PortalButton size="sm" onClick={onStartMatching} disabled={isStarting}>
            {isStarting ? "Finding matches..." : "Find my sponsors"}
          </PortalButton>
        </div>
      </PortalCard>
    );
  }

  return (
    <div className="space-y-4">
      <PortalCard className="p-6">
        <div className="flex flex-col gap-4 sm:flex-row sm:items-start">
          <span className="grid h-10 w-10 flex-none place-items-center rounded-cn-p-sm bg-cn-p-soft text-cn-p-accent">
            <Building2 className="h-5 w-5" />
          </span>
          <div className="min-w-0 flex-1">
            <h3 className="text-sm font-bold text-cn-p-ink">Where you stand</h3>
            {run.headline && (
              <p className="mt-1.5 text-[13px] leading-relaxed font-light text-cn-p-ink-2">
                {run.headline}
              </p>
            )}
          </div>
          <PortalButton variant="sec" size="sm" onClick={onStartMatching} disabled={isStarting}>
            <RotateCcw className="h-3.5 w-3.5" />
            Refresh
          </PortalButton>
        </div>
      </PortalCard>

      {/* Ours, not the model's — attached to every run on the server so a
          shortlist can never arrive without it. */}
      {(run.safety_notes || []).length > 0 && (
        <div className="rounded-2xl border border-cn-p-warn-bg bg-cn-p-warn-bg/40 p-5">
          <div className="mb-2.5 flex items-center gap-2.5">
            <ShieldAlert className="h-4 w-4 text-cn-p-warn" />
            <h3 className="text-sm font-bold text-cn-p-ink">Before you contact anyone</h3>
          </div>
          <ul className="space-y-2">
            {run.safety_notes.map((note, index) => (
              <li key={index} className="text-[13px] leading-relaxed text-cn-p-ink">
                — {note}
              </li>
            ))}
          </ul>
        </div>
      )}

      <div className="grid gap-4">
        {matches.map((match, index) => (
          <SponsorMatchCard key={`${match.business_type}-${index}`} match={match} index={index} />
        ))}
      </div>

      <p className="px-1 text-[11px] leading-relaxed text-cn-p-muted">
        These are kinds of business, not a list of companies. We never name a real business or
        make up a contact detail for one — you find the real ones near you, and nobody here can
        promise that any of them will say yes.
      </p>
    </div>
  );
}

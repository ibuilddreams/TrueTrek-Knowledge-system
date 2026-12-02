"use client";

import { useState } from "react";
import { Handshake } from "lucide-react";
import { INTRO_STATUS_LABELS, INTRO_STATUS_TONES } from "@/lib/brandKit";
import { formatDateTime } from "@/lib/adminFormatters";
import PortalCard from "../shell/PortalCard";
import { PortalButton, PortalPill } from "../shell/PortalUI";

/**
 * Asking the Cool Nerds team to make an introduction.
 *
 * The half of "we'll connect you with the right companies" that no model can
 * do. Only offered on a kit that already cleared the review — the same gate
 * the shortlist is behind, because an introduction is the one thing a student
 * cannot take back and try again next week.
 */
export default function TeamIntroPanel({ kit, onShare, isSharing }) {
  const [message, setMessage] = useState("");

  if (!kit.can_match_sponsors && kit.intro_status === "NOT_SHARED") return null;

  if (kit.intro_status !== "NOT_SHARED") {
    return (
      <PortalCard className="p-6">
        <div className="flex gap-4">
          <span className="grid h-10 w-10 flex-none place-items-center rounded-cn-p-sm bg-cn-p-ok-bg text-cn-p-ok">
            <Handshake className="h-5 w-5" />
          </span>
          <div className="min-w-0 flex-1">
            <div className="flex flex-wrap items-center gap-2.5">
              <h3 className="text-sm font-bold text-cn-p-ink">Your kit is with the team</h3>
              <PortalPill tone={INTRO_STATUS_TONES[kit.intro_status] || "neutral"}>
                {kit.intro_status_label || INTRO_STATUS_LABELS[kit.intro_status]}
              </PortalPill>
            </div>
            <p className="mt-1.5 text-[13px] leading-relaxed text-cn-p-ink-2">
              {kit.team_notes ||
                "We'll look at your kit and come back to you about businesses we can introduce you to."}
            </p>
            {kit.shared_at && (
              <p className="mt-2 text-[11px] text-cn-p-muted">
                Sent {formatDateTime(kit.shared_at)}
              </p>
            )}
          </div>
        </div>
      </PortalCard>
    );
  }

  return (
    <PortalCard className="p-6">
      <div className="flex gap-4">
        <span className="grid h-10 w-10 flex-none place-items-center rounded-cn-p-sm bg-cn-p-soft text-cn-p-accent">
          <Handshake className="h-5 w-5" />
        </span>
        <div className="min-w-0 flex-1">
          <h3 className="text-sm font-bold text-cn-p-ink">Want us to make an introduction?</h3>
          <p className="mt-1.5 text-[13px] leading-relaxed text-cn-p-ink-2">
            Your kit is good enough to send. Share it with the Cool Nerds team and we&apos;ll
            look for businesses we can put you in front of ourselves.
          </p>

          <label htmlFor="intro-message" className="mt-4 mb-1.5 block text-[11px] font-semibold text-cn-p-ink-2">
            Anything we should know? (optional)
          </label>
          <textarea
            id="intro-message"
            rows={3}
            maxLength={2000}
            value={message}
            onChange={(event) => setMessage(event.target.value)}
            placeholder="I'm looking for local gyms or sports shops in the Atlanta area."
            className="w-full resize-none rounded-cn-p-sm border border-cn-p-line bg-cn-p-card px-3.5 py-2.5 text-sm text-cn-p-ink placeholder:text-cn-p-muted transition focus:border-cn-p-accent focus:ring-2 focus:ring-cn-p-accent/30 focus:outline-none"
          />

          <div className="mt-3 flex flex-wrap items-center gap-3">
            <PortalButton size="sm" onClick={() => onShare(message.trim())} disabled={isSharing}>
              {isSharing ? "Sending..." : "Share with the team"}
            </PortalButton>
            <p className="text-[11px] text-cn-p-muted">
              A parent or guardian should be part of any conversation that follows.
            </p>
          </div>
        </div>
      </div>
    </PortalCard>
  );
}

"use client";

import { useState } from "react";
import { Check, Copy, Mail, MapPin, Target } from "lucide-react";
import { toastError, toastSuccess } from "@/lib/toast";

/**
 * One kind of business that would sponsor this athlete, and the email to send.
 *
 * It names a *category*, never a real company — see
 * `brand_validator/sponsor_prompts.py`. The card says so out loud rather than
 * leaving a student to wonder why there is no name and no address here, and
 * the draft keeps its `[business name]` blanks visible for the same reason.
 */
export default function SponsorMatchCard({ match, index }) {
  const [copied, setCopied] = useState(false);

  const draft = `Subject: ${match.outreach_subject || ""}\n\n${match.outreach_body || ""}`;

  const copyDraft = async () => {
    try {
      await navigator.clipboard.writeText(draft);
      setCopied(true);
      toastSuccess("Draft copied — fill in the blanks before you send it.");
      setTimeout(() => setCopied(false), 2000);
    } catch {
      toastError("We couldn't copy that. Select the text and copy it by hand.");
    }
  };

  return (
    <div className="rounded-2xl border border-cn-p-line bg-cn-p-card p-5 shadow-sm">
      <div className="flex items-start gap-3">
        <span className="flex h-7 w-7 shrink-0 items-center justify-center rounded-lg bg-cn-p-accent text-[12px] font-bold tabular-nums text-white">
          {index + 1}
        </span>
        <div className="min-w-0 flex-1">
          <h4 className="text-[15px] font-bold text-cn-p-ink">{match.business_type}</h4>
          {match.why_fit && (
            <p className="mt-1.5 text-[13px] leading-relaxed font-light text-cn-p-ink-2">
              {match.why_fit}
            </p>
          )}
        </div>
      </div>

      <div className="mt-4 space-y-3 border-t border-cn-p-line pt-4">
        {match.pitch_angle && (
          <div className="flex gap-2.5">
            <Target className="mt-0.5 h-4 w-4 shrink-0 text-cn-p-accent" />
            <div className="min-w-0">
              <p className="text-[11px] font-semibold text-cn-p-ink-2">Lead with this</p>
              <p className="text-[13px] leading-relaxed text-cn-p-ink">{match.pitch_angle}</p>
            </div>
          </div>
        )}

        {(match.deliverables || []).length > 0 && (
          <ul className="flex flex-wrap gap-1.5">
            {match.deliverables.map((item, position) => (
              <li
                key={`${item}-${position}`}
                className="rounded-lg border border-cn-p-line bg-cn-p-page px-2.5 py-1 text-[11px] text-cn-p-ink"
              >
                {item}
              </li>
            ))}
          </ul>
        )}

        {match.where_to_find && (
          <div className="flex gap-2.5">
            <MapPin className="mt-0.5 h-4 w-4 shrink-0 text-cn-p-ink-2" />
            <div className="min-w-0">
              <p className="text-[11px] font-semibold text-cn-p-ink-2">Finding real ones</p>
              <p className="text-[13px] leading-relaxed text-cn-p-ink">{match.where_to_find}</p>
            </div>
          </div>
        )}
      </div>

      {(match.outreach_subject || match.outreach_body) && (
        <div className="mt-4 rounded-xl border border-cn-p-line bg-cn-p-page p-4">
          <div className="mb-2 flex items-center gap-2">
            <Mail className="h-3.5 w-3.5 text-cn-p-ink-2" />
            <p className="text-[11px] font-semibold text-cn-p-ink-2">Your draft email</p>
            <button
              type="button"
              onClick={copyDraft}
              className="ml-auto inline-flex items-center gap-1.5 rounded-cn-p-sm border border-cn-p-line bg-cn-p-card px-2.5 py-1 text-[11px] font-semibold text-cn-p-ink-2 transition hover:text-cn-p-ink"
            >
              {copied ? <Check className="h-3 w-3" /> : <Copy className="h-3 w-3" />}
              {copied ? "Copied" : "Copy"}
            </button>
          </div>
          {match.outreach_subject && (
            <p className="mb-2 text-[13px] font-semibold text-cn-p-ink">
              {match.outreach_subject}
            </p>
          )}
          <p className="text-[13px] leading-relaxed whitespace-pre-line text-cn-p-ink-2">
            {match.outreach_body}
          </p>
        </div>
      )}
    </div>
  );
}

"use client";

import { useState } from "react";
import { useQuery } from "@tanstack/react-query";
import {
  ChevronDown,
  ChevronUp,
  Clock3,
  Eye,
  Loader2,
  Mail,
  ShieldX,
} from "lucide-react";
import { getMyAdvisorApplication } from "@/services/advisorOnboardingService";
import { useAdvisorApprovalState } from "@/hooks/useAdvisorApprovalState";
import { formatDateTime } from "@/lib/adminFormatters";
import { APPLICATION_STATUS } from "@/constants/advisorOnboarding";
import StatusBadge from "@/components/ui/StatusBadge";
import ReviewProgress from "../onboarding/ReviewProgress";
import AdvisorApplicationSummary from "./AdvisorApplicationSummary";
import { ADVISOR_APPLICATION_QUERY_KEY } from "./queryKeys";

// Only the statuses that can actually reach the portal appear here: an
// applicant whose application is still waiting on them never gets this far,
// because the gate hands them the wizard instead.
const BANNERS = {
  [APPLICATION_STATUS.SUBMITTED]: {
    icon: Clock3,
    tone: "waiting",
    title: "Your advisor application is with the review team",
    body: "A person reads every application. You join the advisor roster — and students can start booking you — the moment an admin approves you, and the decision comes by email as well as here.",
  },
  [APPLICATION_STATUS.UNDER_REVIEW]: {
    icon: Eye,
    tone: "waiting",
    title: "A reviewer is reading your advisor application",
    body: "Nothing more is needed from you. You join the advisor roster as soon as they approve you.",
  },
  [APPLICATION_STATUS.REJECTED]: {
    icon: ShieldX,
    tone: "bad",
    title: "Your advisor application wasn’t approved",
    body: "The reviewer’s notes are below. If you think something was missed, reply to the decision email and the team can reopen your application.",
  },
};

const TONES = {
  waiting: {
    shell: "border-cn-p-soft bg-cn-p-soft",
    icon: "border-cn-p-soft bg-cn-p-card text-cn-p-soft-ink",
  },
  bad: {
    shell: "border-cn-p-warn-bg bg-cn-p-bad-bg",
    icon: "border-cn-p-warn-bg bg-cn-p-card text-cn-p-warn",
  },
};

/**
 * The strip across the top of the Faculty Portal for an advisor applicant
 * whose application has been submitted but not yet approved.
 *
 * This exists because submitting opens the portal rather than parking them on
 * a read-only page — so the portal itself has to say where the review has got
 * to, and why most of it is locked. It renders nothing at all for an approved
 * advisor, or for one who never had an application (every advisor an admin
 * appointed, and the client's own council roster).
 *
 * Three things, in the order somebody waiting asks for them: **what is
 * happening** (the sentence and the badge), **what is left** (`ReviewProgress`
 * — a status word alone does not answer that), and **what was sent**, folded
 * away because it is reference rather than news. The full application is only
 * fetched when that last one is opened.
 *
 * It reads the gate's own status query rather than taking a prop, so the two
 * can never disagree about the state. The sidebar's locked tabs read the same
 * one.
 */
export default function AdvisorApplicationBanner() {
  const [isExpanded, setIsExpanded] = useState(false);

  const { state } = useAdvisorApprovalState();

  const applicationQuery = useQuery({
    queryKey: ADVISOR_APPLICATION_QUERY_KEY,
    queryFn: async () => (await getMyAdvisorApplication())?.data,
    enabled: isExpanded,
  });

  if (!state?.requires_onboarding || state.is_approved) return null;

  const banner = BANNERS[state.status];
  if (!banner) return null;

  const Icon = banner.icon;
  const tone = TONES[banner.tone];
  const application = applicationQuery.data;

  return (
    <div className={`mb-8 overflow-hidden rounded-cn-p border ${tone.shell}`}>
      <div className="p-5 sm:p-6">
        <div className="flex flex-col gap-4 sm:flex-row sm:items-start">
          <span
            className={`flex h-11 w-11 shrink-0 items-center justify-center rounded-xl border ${tone.icon}`}
          >
            <Icon className="h-5 w-5" />
          </span>

          <div className="min-w-0 flex-1">
            <div className="flex flex-wrap items-center gap-3">
              <h2 className="text-base font-bold tracking-[-0.01em] text-cn-p-ink sm:text-lg">
                {banner.title}
              </h2>
              <StatusBadge tone="cobalt" size="lg" status={state.status} />
            </div>
            <p className="mt-1.5 max-w-3xl text-sm leading-relaxed font-light text-cn-p-ink-2">
              {banner.body}
            </p>
          </div>
        </div>

        <div className="mt-5">
          <ReviewProgress status={state.status} />
        </div>

        <button
          type="button"
          onClick={() => setIsExpanded((previous) => !previous)}
          aria-expanded={isExpanded}
          className="mt-4 inline-flex items-center gap-1.5 rounded-cn-p-sm border border-cn-p-line bg-cn-p-card px-3 py-2 text-xs font-semibold text-cn-p-ink transition hover:border-cn-p-accent hover:text-cn-p-accent"
        >
          {isExpanded ? "Hide my application" : "View my application"}
          {isExpanded ? (
            <ChevronUp className="h-3.5 w-3.5" />
          ) : (
            <ChevronDown className="h-3.5 w-3.5" />
          )}
        </button>
      </div>

      {isExpanded && (
        <div className="border-t border-cn-p-line bg-cn-p-card p-5 sm:p-6">
          {applicationQuery.isLoading && (
            <p className="flex items-center gap-2 text-sm font-light text-cn-p-ink-2">
              <Loader2 className="h-4 w-4 animate-spin" />
              Loading your application...
            </p>
          )}

          {application && (
            <div className="space-y-5">
              {application.review_notes && <ReviewNotes application={application} />}

              <div className="flex flex-wrap gap-x-8 gap-y-3 rounded-xl border border-cn-p-line bg-cn-p-page px-4 py-3">
                {application.submitted_at && (
                  <TimelineFact
                    label="Submitted"
                    value={formatDateTime(application.submitted_at)}
                  />
                )}
                {application.reviewed_at && (
                  <TimelineFact
                    label="Reviewed"
                    value={formatDateTime(application.reviewed_at)}
                  />
                )}
                <TimelineFact
                  label="Decision goes to"
                  value={application.advisor?.email || "your email address"}
                  icon={Mail}
                />
              </div>

              <AdvisorApplicationSummary application={application} />
            </div>
          )}
        </div>
      )}
    </div>
  );
}

function ReviewNotes({ application }) {
  return (
    <div className="rounded-xl border border-cn-p-line bg-cn-p-page p-4">
      <p className="mb-1.5 text-[11px] font-semibold tracking-[0.04em] text-cn-p-ink-2 uppercase">
        Notes from the review team
        {application.reviewed_at ? ` · ${formatDateTime(application.reviewed_at)}` : ""}
      </p>
      <p className="text-sm leading-relaxed font-light whitespace-pre-wrap text-cn-p-ink">
        {application.review_notes}
      </p>
    </div>
  );
}

function TimelineFact({ label, value, icon: Icon }) {
  return (
    <div className="min-w-0">
      <p className="text-[11px] font-semibold tracking-[0.04em] text-cn-p-ink-2 uppercase">
        {label}
      </p>
      <p className="mt-0.5 flex min-w-0 items-center gap-1.5 text-sm font-light text-cn-p-ink">
        {Icon ? <Icon className="h-3.5 w-3.5 shrink-0 text-cn-p-ink-2" /> : null}
        <span className="truncate">{value}</span>
      </p>
    </div>
  );
}

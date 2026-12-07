"use client";

import { Clock3, Mail, ShieldX } from "lucide-react";
import { formatDateTime } from "@/lib/adminFormatters";
import { APPLICATION_STATUS } from "@/constants/studentOnboarding";
import StatusBadge from "@/components/ui/StatusBadge";
import ReviewProgress from "@/components/features/teachers/onboarding/ReviewProgress";
import StudentApplicationSummary from "./StudentApplicationSummary";

const PANELS = {
  WAITING: {
    icon: Clock3,
    shell: "border-cn-p-soft bg-cn-p-soft",
    icon_accent: "border-cn-p-soft bg-cn-p-card text-cn-p-soft-ink",
    title: "Your application is with the review team",
    body: "A real person reads every application and checks what you sent. We'll email you as soon as there's a decision, and you'll find it here too. You can't change it while it's being reviewed.",
  },
  REJECTED: {
    icon: ShieldX,
    shell: "border-cn-p-warn-bg bg-cn-p-bad-bg",
    icon_accent: "border-cn-p-warn-bg bg-cn-p-card text-cn-p-warn",
    title: "Your application wasn’t approved",
    body: "The reviewer’s notes are below. If you think something was missed, reply to the decision email and the team can reopen your application.",
  },
};

function Fact({ label, value, icon: Icon }) {
  return (
    <div className="min-w-0">
      <dt className="text-[11px] font-semibold tracking-[0.04em] text-cn-p-ink-2 uppercase">
        {label}
      </dt>
      <dd className="mt-0.5 flex min-w-0 items-center gap-1.5 text-sm font-light text-cn-p-ink">
        {Icon ? <Icon className="h-3.5 w-3.5 shrink-0 text-cn-p-ink-2" /> : null}
        <span className="truncate">{value}</span>
      </dd>
    </div>
  );
}

/**
 * The read-only face of an application that is no longer the applicant's to
 * edit.
 *
 * Submitting opens the student portal, so in the steady state an applicant
 * sees `StudentApplicationBanner` inside the portal rather than this. This is
 * the handover: between the submit landing and the gate's status query
 * catching up, the screen is still mounted holding an application it may no
 * longer edit, and this is what it renders in that window. It is also what
 * stands on the pathway questionnaire for a submitted applicant, because that
 * flow ends in a checkout the server would refuse — and the correct fallback
 * for any other way the pair can disagree, since a half-rendered wizard over a
 * submitted application is never right.
 *
 * It shares `ReviewProgress` with the banner and with both sibling
 * applications' panels: three stages that answer *what is left*, which a
 * status word alone does not.
 */
export default function StudentApplicationStatusPanel({ application }) {
  const isRejected = application.status === APPLICATION_STATUS.REJECTED;
  const panel = isRejected ? PANELS.REJECTED : PANELS.WAITING;
  const Icon = panel.icon;

  // Everything about this application is emailed to the guardians as well as
  // to the applicant, so the panel says who — a thirteen-year-old wondering
  // whether their parent has heard should not have to guess.
  const guardianEmails = (application.guardians || [])
    .map((guardian) => guardian.email)
    .filter(Boolean);

  return (
    <div className="space-y-6">
      <div className={`rounded-cn-p border p-6 sm:p-7 ${panel.shell}`}>
        <div className="flex flex-col gap-4 sm:flex-row sm:items-start">
          <span
            className={`flex h-12 w-12 shrink-0 items-center justify-center rounded-xl border ${panel.icon_accent}`}
          >
            <Icon className="h-6 w-6" />
          </span>
          <div className="min-w-0 flex-1">
            <div className="mb-1.5 flex flex-wrap items-center gap-3">
              <h2 className="text-xl font-bold tracking-[-0.015em] text-cn-p-ink sm:text-2xl">
                {panel.title}
              </h2>
              <StatusBadge tone="cobalt" size="lg" status={application.status} />
            </div>
            <p className="max-w-2xl text-sm leading-relaxed font-light text-cn-p-ink-2">
              {panel.body}
            </p>
          </div>
        </div>

        <div className="mt-5">
          <ReviewProgress status={application.status} />
        </div>

        <dl className="mt-5 flex flex-wrap gap-x-8 gap-y-3 border-t border-cn-p-line pt-5">
          {application.submitted_at && (
            <Fact label="Submitted" value={formatDateTime(application.submitted_at)} />
          )}
          {application.reviewed_at && (
            <Fact label="Reviewed" value={formatDateTime(application.reviewed_at)} />
          )}
          <Fact
            label="Decision goes to"
            value={
              [application.student?.email, ...guardianEmails]
                .filter(Boolean)
                .join(", ") || "your email address"
            }
            icon={Mail}
          />
        </dl>

        {application.review_notes && (
          <div className="mt-5 rounded-xl border border-cn-p-line bg-cn-p-card p-4">
            <p className="mb-1.5 text-[11px] font-semibold tracking-[0.04em] text-cn-p-ink-2 uppercase">
              Notes from the review team
            </p>
            <p className="text-sm leading-relaxed font-light whitespace-pre-wrap text-cn-p-ink">
              {application.review_notes}
            </p>
          </div>
        )}
      </div>

      <div className="rounded-cn-p border border-cn-p-line bg-cn-p-card p-5 sm:p-6">
        <h3 className="mb-4 text-sm font-bold text-cn-p-ink">What you submitted</h3>
        <StudentApplicationSummary application={application} />
      </div>
    </div>
  );
}

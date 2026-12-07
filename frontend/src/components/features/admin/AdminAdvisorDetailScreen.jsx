"use client";

import { useState } from "react";
import { useQuery } from "@tanstack/react-query";
import { CalendarClock, CalendarDays, Clock, MessageCircleQuestion, UserRound } from "lucide-react";
import { getAdminAdvisor } from "@/services/advisorService";
import { formatDate, formatDateTime } from "@/lib/adminFormatters";
import { AUTH_ROLES } from "@/constants/auth";
import Loader from "@/components/ui/Loader";
import StatusBadge from "@/components/ui/StatusBadge";
import AdvisorAvatar from "@/components/ui/AdvisorAvatar";
import { advisorSpecialities } from "@/components/features/portal/advisor/advisorMeetingUtils";
import AdminAdvisorConversationsPanel from "@/components/features/admin/AdminAdvisorConversationsPanel";
import AdminAdvisorInquiriesPanel from "@/components/features/admin/AdminAdvisorInquiriesPanel";
import AdminAdvisorMeetingsPanel from "@/components/features/admin/AdminAdvisorMeetingsPanel";
import AdminAdvisorAvailabilityPanel from "@/components/features/admin/AdminAdvisorAvailabilityPanel";
import PortalCard, { PortalStat } from "@/components/features/portal/shell/PortalCard";
import { portalHref } from "@/components/features/portal/shell/portalNav";
import {
  PortalButton,
  PortalCrumbs,
  PortalEmpty,
  PortalPageHead,
  PortalPill,
  PortalTabs,
} from "@/components/features/portal/shell/PortalUI";

// The advisor's own portal orders these the same way (`AdvisorQuestionsTab`),
// so an admin and the advisor are looking at the same four screens in the
// same order. "Student questions" and "From the website" are deliberately
// apart: those come from signed-in students and are answered in the portal,
// these from visitors with no account and are answered by email.
const VIEWS = [
  { value: "students", label: "Student questions" },
  { value: "website", label: "From the website" },
  { value: "meetings", label: "Meetings" },
  { value: "availability", label: "Availability" },
];

/**
 * Admin → Advisors → one advisor.
 *
 * The same four views the advisor has in their own portal, read by the person
 * who maintains the roster: the Q&A threads signed-in students opened with
 * them, the questions visitors sent from the public homepage, the meetings
 * students asked them for, and the weekly pattern that makes those meetings
 * bookable at all.
 *
 * The first of those is the one worth being deliberate about. A student's
 * thread with their advisor is a private conversation between two accounts,
 * and until this screen there was no admin read path to any conversation
 * anywhere in the app — `messaging`'s own endpoints are all scoped to the
 * caller's own threads. It is here because the roster's owner needs to see
 * whether the council is actually answering its students, which is the same
 * reason every other panel on this page exists. The consequences are held
 * down in three places rather than assumed: the route is `IsAdmin` and names
 * the advisor in the path (`advisor/urls.py`), reading a thread cannot mark
 * it read, and there is no composer, so nothing an admin does here can appear
 * in somebody else's conversation.
 *
 * Everything is read-only. The one thing an admin changes about an advisor is
 * the `is_advisor` flag on their account, which lives on the teacher's own
 * record — hence the link out rather than a second copy of that form.
 */
export default function AdminAdvisorDetailScreen({ advisorId, onBack }) {
  const [view, setView] = useState("students");

  const advisorQuery = useQuery({
    queryKey: ["admin-advisor", String(advisorId)],
    queryFn: async () => (await getAdminAdvisor(advisorId))?.data || null,
    enabled: Boolean(advisorId),
    retry: false,
  });

  if (advisorQuery.isLoading) {
    return (
      <div className="flex min-h-[40vh] items-center justify-center" aria-busy="true">
        <Loader tone="cobalt" fullScreen={false} label="Loading advisor..." />
      </div>
    );
  }

  const advisor = advisorQuery.data?.advisor;

  if (!advisor) {
    return (
      <PortalCard className="mx-auto max-w-lg">
        <PortalEmpty
          icon={UserRound}
          title="We couldn't load that advisor"
          text="They may no longer be flagged as one. Go back to the list and try again."
        >
          <PortalButton size="sm" onClick={onBack} className="mt-2">
            Back to advisors
          </PortalButton>
        </PortalEmpty>
      </PortalCard>
    );
  }

  const windows = advisorQuery.data?.windows || [];
  const slotMinutes = advisorQuery.data?.slot_minutes;
  // Answered for this one advisor rather than annotated onto the roster,
  // which does not show it — see `meetings.advisor_messaging_summary`.
  const messaging = advisorQuery.data?.messaging || {};

  return (
    <div className="grid grid-cols-[minmax(0,1fr)] gap-6">
      <PortalPageHead
        crumbs={
          <PortalCrumbs
            items={[{ label: "Advisors", onClick: onBack }, { label: advisor.name }]}
          />
        }
        title={advisor.name}
        subtitle={advisor.email}
      >
        <StatusBadge tone="cobalt" size="lg" status={advisor.account_status} />
        {/* How they reached the roster, which is not what their account
            status answers. Absent for an advisor an admin appointed, who
            holds no application at all. */}
        {advisor.application_status ? (
          <span className="inline-flex items-center gap-2 text-xs font-semibold text-cn-p-ink-2">
            Application
            <StatusBadge tone="cobalt" size="lg" status={advisor.application_status} />
          </span>
        ) : null}
        {/* The advisor flag, the account's status and everything else about
            this person is edited on their teacher record — one form rather
            than a second copy of it here. */}
        <PortalButton
          as="link"
          variant="sec"
          href={`${portalHref(AUTH_ROLES.ADMIN, "teachers")}?teacherId=${advisor.id}`}
        >
          Manage account
        </PortalButton>
      </PortalPageHead>

      <PortalCard className="flex flex-wrap items-center gap-4 p-5">
        <AdvisorAvatar
          name={advisor.name}
          src={advisor.avatar}
          className="h-14 w-14 flex-none rounded-full object-cover text-lg"
          fallbackClassName="bg-cn-p-soft text-cn-p-soft-ink"
        />
        <div className="min-w-0 flex-1">
          <p className="text-sm font-semibold text-cn-p-ink">
            {advisor.headline || "Cool Nerdz advisor"}
          </p>
          <div className="mt-2 flex flex-wrap items-center gap-2">
            {/* Only the specialities the headline has not already said — a
                seeded council member's headline carries their category
                verbatim, so printing both put the same word on screen twice. */}
            {advisorSpecialities(advisor).map((skill) => (
              <PortalPill key={skill} tone="neutral">
                {skill}
              </PortalPill>
            ))}
            <span className="text-[13px] text-cn-p-ink-2">
              Joined {formatDate(advisor.date_joined)}
              {advisor.last_inquiry_at
                ? ` · last website question ${formatDateTime(advisor.last_inquiry_at)}`
                : ""}
            </span>
          </div>
        </div>
      </PortalCard>

      <div className="grid gap-3 sm:grid-cols-2 xl:grid-cols-4">
        <PortalStat
          label="Website questions"
          value={advisor.inquiry_count ?? 0}
          hint={
            advisor.new_inquiry_count
              ? `${advisor.new_inquiry_count} still unread`
              : "All read"
          }
          icon={MessageCircleQuestion}
        />
        <PortalStat
          label="Meetings"
          value={advisor.meeting_count ?? 0}
          hint={`${advisor.upcoming_meeting_count ?? 0} still ahead`}
          icon={CalendarDays}
        />
        <PortalStat
          label="Requests waiting"
          value={advisor.pending_meeting_count ?? 0}
          hint="Students waiting on an answer"
          icon={CalendarClock}
          tone={advisor.pending_meeting_count ? "warn" : "accent"}
        />
        {/* A number, like the three beside it — the date of the last question
            lives on the profile line above, where a sentence fits. A tile
            whose value is "12/02/2026, 2:05 PM ET" set in 32px overflows its
            card on a narrow column. */}
        <PortalStat
          label="Weekly windows"
          value={advisor.availability_window_count ?? 0}
          hint={
            advisor.availability_window_count
              ? "Hours students can book into"
              : "None set — nobody can book"
          }
          icon={Clock}
          tone={advisor.availability_window_count ? "accent" : "neutral"}
        />
      </div>

      {/* `count` is what is still *waiting* on the advisor, not how many rows
          the view holds — and it is left off entirely at zero rather than
          rendered as a "0" chip, because an empty badge beside a tab reads as
          a queue rather than as the absence of one. */}
      <PortalTabs
        options={VIEWS.map((tab) => {
          if (tab.value === "students" && messaging.awaiting_advisor_count) {
            return { ...tab, count: messaging.awaiting_advisor_count };
          }
          if (tab.value === "website" && advisor.new_inquiry_count) {
            return { ...tab, count: advisor.new_inquiry_count };
          }
          if (tab.value === "meetings" && advisor.pending_meeting_count) {
            return { ...tab, count: advisor.pending_meeting_count };
          }
          return tab;
        })}
        value={view}
        onChange={setView}
        ariaLabel="Advisor views"
      />

      {view === "students" && (
        <AdminAdvisorConversationsPanel advisorId={advisorId} advisorName={advisor.name} />
      )}
      {view === "website" && <AdminAdvisorInquiriesPanel advisorId={advisorId} />}
      {view === "meetings" && <AdminAdvisorMeetingsPanel advisorId={advisorId} />}
      {view === "availability" && (
        <AdminAdvisorAvailabilityPanel
          windows={windows}
          slotMinutes={slotMinutes}
          advisorName={advisor.name}
        />
      )}
    </div>
  );
}

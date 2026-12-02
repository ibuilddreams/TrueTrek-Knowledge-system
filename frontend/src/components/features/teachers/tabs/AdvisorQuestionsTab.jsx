"use client";

import { useMemo, useState } from "react";
import { useQuery, useQueryClient } from "@tanstack/react-query";
import { CalendarCheck } from "lucide-react";
import ConversationList from "@/components/features/messaging/ConversationList";
import MessageThread from "@/components/features/messaging/MessageThread";
import EmptyThreadState from "@/components/features/messaging/EmptyThreadState";
import PortalCard from "@/components/features/portal/shell/PortalCard";
import {
  PortalEmpty,
  PortalPageHead,
  PortalTabs,
} from "@/components/features/portal/shell/PortalUI";
import AdvisorMeetingRoom from "@/components/features/portal/advisor/AdvisorMeetingRoom";
import AvailabilityEditor from "@/components/features/portal/advisor/AvailabilityEditor";
import MeetingCard from "@/components/features/portal/advisor/MeetingCard";
import WebsiteInquiries from "@/components/features/portal/advisor/WebsiteInquiries";
import { isOpenMeeting } from "@/components/features/portal/advisor/advisorMeetingUtils";
import { getAdvisorInquiries, getAdvisorMeetings } from "@/services/advisorService";
import Loader from "@/components/ui/Loader";

const VIEWS = [
  { value: "questions", label: "Questions" },
  // Questions from people with no account, sent from the public homepage.
  // Its own view rather than mixed into the one beside it: those are threads
  // with a signed-in student and these are answered by email, so the two do
  // not share a reply box. See `WebsiteInquiries`.
  { value: "website", label: "From the website" },
  { value: "meetings", label: "Meetings" },
  { value: "availability", label: "Availability" },
];

/**
 * The advisor's own side of the feature, in one place.
 *
 * Three views rather than three nav entries: questions, meetings and the
 * calendar that makes meetings possible are one job, and an advisor who
 * cannot find where to open their availability never gets booked. It stays
 * on the existing `advisor` slug, which `TeacherPortal` already gates on
 * `user.isAdvisor`.
 */
export default function AdvisorQuestionsTab() {
  const [view, setView] = useState("questions");
  const [selectedConversation, setSelectedConversation] = useState(null);
  const [openMeeting, setOpenMeeting] = useState(null);
  const queryClient = useQueryClient();

  const meetingsQuery = useQuery({
    queryKey: ["advisorMeetings"],
    queryFn: async () => (await getAdvisorMeetings())?.data || [],
    refetchInterval: 60000,
  });

  // Only for the tab's unread count — `WebsiteInquiries` runs the same query
  // and TanStack shares the one result between them.
  const inquiriesQuery = useQuery({
    queryKey: ["advisorInquiries"],
    queryFn: async () => (await getAdvisorInquiries())?.data || [],
    refetchInterval: 60000,
  });
  const newInquiryCount = (inquiriesQuery.data || []).filter(
    (inquiry) => inquiry.status === "NEW",
  ).length;

  const meetings = meetingsQuery.data || [];
  const open = useMemo(() => meetings.filter(isOpenMeeting), [meetings]);
  const history = useMemo(() => meetings.filter((m) => !isOpenMeeting(m)), [meetings]);
  const pendingCount = open.filter((m) => m.state === "REQUESTED").length;

  if (openMeeting) {
    return (
      <AdvisorMeetingRoom
        meeting={openMeeting}
        onClose={() => {
          setOpenMeeting(null);
          queryClient.invalidateQueries({ queryKey: ["advisorMeetings"] });
        }}
      />
    );
  }

  return (
    <div className="grid grid-cols-[minmax(0,1fr)] gap-6">
      <PortalPageHead
        title="Ask an advisor"
        subtitle="Questions students sent you, questions from the website, the meetings people booked, and when you are free to take them."
      />

      <PortalTabs
        options={VIEWS.map((tab) => {
          if (tab.value === "meetings" && pendingCount) {
            return { ...tab, label: `${tab.label} (${pendingCount})` };
          }
          if (tab.value === "website" && newInquiryCount) {
            return { ...tab, label: `${tab.label} (${newInquiryCount})` };
          }
          return tab;
        })}
        value={view}
        onChange={setView}
        ariaLabel="Advisor views"
      />

      {view === "questions" && (
        <PortalCard className="relative flex h-[calc(100vh-280px)] min-h-[520px] flex-col overflow-hidden sm:flex-row">
          <div
            className={`${selectedConversation ? "hidden" : "flex"} min-h-0 w-full flex-1 flex-col border-b border-cn-p-line sm:flex sm:w-[300px] sm:flex-none sm:border-b-0 sm:border-r`}
          >
            <ConversationList
              conversationType="advisor"
              selectedConversationId={selectedConversation?.id}
              onSelectConversation={setSelectedConversation}
              emptyLabel="No questions yet"
              emptyDescription="Student questions sent to you as an advisor show up here."
            />
          </div>

          <div
            className={`${selectedConversation ? "flex" : "hidden"} min-h-0 min-w-0 flex-1 flex-col sm:flex`}
          >
            {selectedConversation ? (
              <MessageThread
                conversation={selectedConversation}
                onBack={() => setSelectedConversation(null)}
              />
            ) : (
              <EmptyThreadState />
            )}
          </div>
        </PortalCard>
      )}

      {view === "meetings" &&
        (meetingsQuery.isLoading ? (
          <PortalCard className="p-10">
            <Loader fullScreen={false} tone="portal" label="Loading your meetings..." />
          </PortalCard>
        ) : meetings.length === 0 ? (
          <PortalCard>
            <PortalEmpty
              icon={CalendarCheck}
              title="No meetings yet"
              text="Once you set your availability, students can book time with you and it appears here."
            />
          </PortalCard>
        ) : (
          <div className="grid gap-4">
            {open.map((meeting) => (
              <MeetingCard key={meeting.id} meeting={meeting} onJoin={setOpenMeeting} />
            ))}
            {history.map((meeting) => (
              <MeetingCard key={meeting.id} meeting={meeting} onJoin={setOpenMeeting} />
            ))}
          </div>
        ))}

      {view === "website" && <WebsiteInquiries />}

      {view === "availability" && <AvailabilityEditor />}
    </div>
  );
}

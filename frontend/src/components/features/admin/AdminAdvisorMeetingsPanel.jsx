"use client";

import { useQuery } from "@tanstack/react-query";
import { CalendarDays } from "lucide-react";
import { getAdminAdvisorMeetings } from "@/services/advisorService";
import { getApiErrorMessage } from "@/lib/apiErrors";
import {
  formatMeetingTime,
  formatMeetingWhen,
  meetingStateLabel,
} from "@/components/features/portal/advisor/advisorMeetingUtils";
import Loader from "@/components/ui/Loader";
import PortalCard from "@/components/features/portal/shell/PortalCard";
import {
  PortalEmpty,
  PortalPill,
  PortalTable,
  PortalTd,
  PortalTh,
  PortalTr,
} from "@/components/features/portal/shell/PortalUI";

/**
 * Everything on one advisor's calendar, for an admin.
 *
 * A table rather than the portals' `MeetingCard`: that card is written for a
 * **party** to the meeting — it owns the confirm, decline, cancel and join
 * buttons, and reads `viewer_role` and `can_join` to decide which of them to
 * show. An admin is none of those things, so reusing it would mean rendering
 * a card with every control stripped out of it.
 *
 * `state` is the server's own derived value (`advisor/meetings.py::live_state`)
 * read through the shared `meetingStateLabel`, never recomputed here — the
 * server owns the clock the room door is measured against, and the labels
 * stay the ones the advisor and the student are reading.
 *
 * Joining is **not** offered at any state. A channel is joinable by anybody
 * holding a token for it, the payload deliberately carries none, and an admin
 * walking into a student's 1:1 with their advisor is not a thing this product
 * does.
 */
export default function AdminAdvisorMeetingsPanel({ advisorId }) {
  const meetingsQuery = useQuery({
    queryKey: ["admin-advisor-meetings", String(advisorId)],
    queryFn: async () => (await getAdminAdvisorMeetings(advisorId))?.data || [],
    enabled: Boolean(advisorId),
  });

  if (meetingsQuery.isLoading) {
    return (
      <PortalCard className="p-10">
        <Loader fullScreen={false} tone="portal" label="Loading meetings..." />
      </PortalCard>
    );
  }

  if (meetingsQuery.isError) {
    return (
      <PortalCard>
        <PortalEmpty
          icon={CalendarDays}
          title="We couldn't load those meetings"
          text={getApiErrorMessage(meetingsQuery.error, "Try again in a moment.")}
        />
      </PortalCard>
    );
  }

  const meetings = meetingsQuery.data || [];

  if (meetings.length === 0) {
    return (
      <PortalCard>
        <PortalEmpty
          icon={CalendarDays}
          title="No meetings yet"
          text="Once this advisor sets their weekly availability, students can book time with them and it appears here."
        />
      </PortalCard>
    );
  }

  return (
    <PortalCard className="overflow-hidden">
      <PortalTable>
        <thead>
          <tr>
            <PortalTh>Student</PortalTh>
            <PortalTh>Topic</PortalTh>
            <PortalTh>When</PortalTh>
            <PortalTh>Status</PortalTh>
            <PortalTh>Arrivals</PortalTh>
          </tr>
        </thead>
        <tbody>
          {meetings.map((meeting) => {
            const state = meetingStateLabel(meeting.state);
            return (
              <PortalTr key={meeting.id}>
                <PortalTd>
                  <span className="block font-semibold text-cn-p-ink">
                    {meeting.student?.name || "—"}
                  </span>
                  <span className="block text-xs text-cn-p-ink-2">
                    {meeting.student?.email}
                  </span>
                </PortalTd>
                <PortalTd>
                  <span className="block text-cn-p-ink">{meeting.topic}</span>
                  {meeting.response_note && (
                    <span className="mt-0.5 block text-xs text-cn-p-ink-2">
                      {meeting.state === "CANCELLED"
                        ? `${meeting.cancelled_by_name || "Someone"} cancelled: `
                        : "Note: "}
                      {meeting.response_note}
                    </span>
                  )}
                </PortalTd>
                <PortalTd className="text-sm text-cn-p-ink-2">
                  <span className="block whitespace-nowrap">
                    {formatMeetingWhen(meeting.scheduled_at)}
                  </span>
                  <span className="block text-xs whitespace-nowrap">
                    {meeting.duration_minutes} min, ends{" "}
                    {formatMeetingTime(meeting.ends_at)}
                  </span>
                </PortalTd>
                <PortalTd>
                  <PortalPill tone={state.tone}>{state.label}</PortalPill>
                </PortalTd>
                {/* Arrival evidence, not attendance: a browser that crashes
                    never reports leaving, so the only honest thing to show is
                    whether each side opened the room. */}
                <PortalTd className="text-sm text-cn-p-ink-2">
                  <span className="block whitespace-nowrap">
                    Advisor {meeting.advisor_joined_at ? "joined" : "did not join"}
                  </span>
                  <span className="block whitespace-nowrap">
                    Student {meeting.student_joined_at ? "joined" : "did not join"}
                  </span>
                </PortalTd>
              </PortalTr>
            );
          })}
        </tbody>
      </PortalTable>
    </PortalCard>
  );
}

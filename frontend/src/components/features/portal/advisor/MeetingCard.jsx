"use client";

import { useState } from "react";
import { useMutation, useQueryClient } from "@tanstack/react-query";
import { CalendarDays, Clock, Video } from "lucide-react";
import {
  cancelAdvisorMeeting,
  respondToAdvisorMeeting,
} from "@/services/advisorService";
import { getApiErrorMessage } from "@/lib/apiErrors";
import { toastError, toastSuccess } from "@/lib/toast";
import PortalCard from "../shell/PortalCard";
import { PortalButton, PortalPill } from "../shell/PortalUI";
import { formatMeetingTime, formatMeetingWhen, meetingStateLabel } from "./advisorMeetingUtils";

/**
 * One meeting, as either party sees it.
 *
 * The same card serves both portals because the server already decided what
 * this viewer may do: `viewer_role` says which side they are on and
 * `can_join` says whether the room is open *for them, right now*. Neither is
 * recomputed here — the server owns the clock the door is measured against,
 * and a card that re-derived it would be wrong the day a window changes.
 */
export default function MeetingCard({ meeting, onJoin }) {
  const queryClient = useQueryClient();
  const [declineNote, setDeclineNote] = useState("");
  const [isDeclining, setIsDeclining] = useState(false);

  const isAdvisor = meeting.viewer_role === "advisor";
  const counterpart = isAdvisor ? meeting.student : meeting.advisor;
  const state = meetingStateLabel(meeting.state);

  const invalidate = () => {
    queryClient.invalidateQueries({ queryKey: ["advisorMeetings"] });
    queryClient.invalidateQueries({ queryKey: ["advisorSlots"] });
  };

  const respondMutation = useMutation({
    mutationFn: ({ accept, note }) => respondToAdvisorMeeting(meeting.id, { accept, note }),
    onSuccess: (_data, variables) => {
      toastSuccess(variables.accept ? "Meeting confirmed." : "Meeting declined.");
      setIsDeclining(false);
      setDeclineNote("");
      invalidate();
    },
    onError: (error) =>
      toastError(getApiErrorMessage(error, "That could not be saved. Try again.")),
  });

  const cancelMutation = useMutation({
    mutationFn: () => cancelAdvisorMeeting(meeting.id),
    onSuccess: () => {
      toastSuccess("Meeting cancelled.");
      invalidate();
    },
    onError: (error) =>
      toastError(getApiErrorMessage(error, "That could not be cancelled. Try again.")),
  });

  const isBusy = respondMutation.isPending || cancelMutation.isPending;
  const isOver = ["ENDED", "DECLINED", "CANCELLED"].includes(meeting.state);

  return (
    <PortalCard className="grid gap-4 p-5">
      <div className="flex flex-wrap items-start justify-between gap-3">
        <div className="min-w-0">
          <b className="block text-base font-bold text-cn-p-ink">{meeting.topic}</b>
          <p className="mt-0.5 text-sm text-cn-p-ink-2">
            {isAdvisor ? "With" : "With"} {counterpart?.name || "—"}
          </p>
        </div>
        <PortalPill tone={state.tone}>{state.label}</PortalPill>
      </div>

      <div className="flex flex-wrap gap-x-5 gap-y-1.5 text-sm text-cn-p-ink-2">
        <span className="inline-flex items-center gap-1.5">
          <CalendarDays className="h-4 w-4 text-cn-p-muted" />
          {formatMeetingWhen(meeting.scheduled_at)}
        </span>
        <span className="inline-flex items-center gap-1.5">
          <Clock className="h-4 w-4 text-cn-p-muted" />
          {meeting.duration_minutes} min, ends {formatMeetingTime(meeting.ends_at)}
        </span>
      </div>

      {meeting.details && (
        <p className="rounded-cn-p-sm bg-cn-p-page p-3.5 text-sm whitespace-pre-wrap text-cn-p-ink-2">
          {meeting.details}
        </p>
      )}

      {meeting.response_note && (
        <p className="text-sm text-cn-p-ink-2">
          <span className="font-semibold text-cn-p-ink">
            {meeting.state === "CANCELLED"
              ? `${meeting.cancelled_by_name || "Someone"} cancelled:`
              : "Note:"}
          </span>{" "}
          {meeting.response_note}
        </p>
      )}

      {!isOver && (
        <div className="flex flex-wrap items-center gap-3">
          {meeting.can_join && (
            <PortalButton onClick={() => onJoin(meeting)}>
              <Video className="h-4 w-4" />
              Join meeting
            </PortalButton>
          )}

          {isAdvisor && meeting.state === "REQUESTED" && !isDeclining && (
            <>
              <PortalButton
                disabled={isBusy}
                onClick={() => respondMutation.mutate({ accept: true, note: "" })}
              >
                Confirm
              </PortalButton>
              <PortalButton variant="sec" disabled={isBusy} onClick={() => setIsDeclining(true)}>
                Decline
              </PortalButton>
            </>
          )}

          {!(isAdvisor && isDeclining) && (
            <PortalButton
              variant="sec"
              disabled={isBusy}
              onClick={() => cancelMutation.mutate()}
            >
              Cancel meeting
            </PortalButton>
          )}
        </div>
      )}

      {isAdvisor && isDeclining && (
        <div className="grid gap-2 rounded-cn-p-sm bg-cn-p-page p-4">
          <label
            htmlFor={`decline-${meeting.id}`}
            className="text-sm font-semibold text-cn-p-ink"
          >
            Why can&apos;t you take this time?
          </label>
          {/* Required by the server too. A refusal with no reason reads to a
              student as being ignored. */}
          <p className="text-xs text-cn-p-muted">
            The student sees this, so a short, kind reason is enough.
          </p>
          <textarea
            id={`decline-${meeting.id}`}
            value={declineNote}
            onChange={(event) => setDeclineNote(event.target.value)}
            rows={2}
            maxLength={1000}
            className="w-full resize-none rounded-cn-p-sm border border-cn-p-line-2 bg-cn-p-card px-3.5 py-2.5 text-sm text-cn-p-ink focus-visible:outline-2 focus-visible:outline-offset-1 focus-visible:outline-cn-p-accent"
          />
          <div className="flex flex-wrap gap-3">
            <PortalButton
              disabled={!declineNote.trim() || isBusy}
              onClick={() =>
                respondMutation.mutate({ accept: false, note: declineNote.trim() })
              }
            >
              Send decline
            </PortalButton>
            <PortalButton variant="sec" onClick={() => setIsDeclining(false)}>
              Back
            </PortalButton>
          </div>
        </div>
      )}
    </PortalCard>
  );
}

"use client";

import { useEffect, useMemo, useState } from "react";
import { createPortal } from "react-dom";
import { Mic, MicOff, PhoneOff, Video, VideoOff } from "lucide-react";
import { useAgoraCall } from "@/hooks/useAgoraCall";
import { joinAdvisorMeeting, leaveAdvisorMeeting } from "@/services/advisorService";
import VideoTile from "@/components/features/classroom/VideoTile";
import { isServiceUid } from "@/components/features/classroom/classSessionUtils";
import { formatMeetingWhen } from "./advisorMeetingUtils";

/**
 * The 1:1 room an advisor meeting happens in.
 *
 * Rendered as a full-screen portal over the tab — the convention
 * `ClassroomStage` and `LiveRoomStage` set, and for the same reason: a tab
 * change must not tear the call down.
 *
 * It is deliberately *not* `ClassroomStage`. That component carries a
 * whiteboard, a recorder, a notes pipeline, a participants panel and a
 * roster of thirty; this room holds two people and none of those products
 * are wired to it. What the two share is the part worth sharing — the SDK
 * lifecycle in `useAgoraCall`, which takes the join and leave requests as
 * arguments precisely so a second room can exist without a second copy of
 * it, and `VideoTile`, which is already generic.
 */
export default function AdvisorMeetingRoom({ meeting, onClose }) {
  const [mounted, setMounted] = useState(false);
  useEffect(() => setMounted(true), []);

  const call = useAgoraCall(meeting?.id, {
    joinRequest: joinAdvisorMeeting,
    leaveRequest: leaveAdvisorMeeting,
    withVideo: true,
    // Both people arrive able to speak. A meeting of two is a conversation,
    // not a broadcast with a floor to be handed over.
    startMuted: false,
  });

  const { join, leave, status } = call;

  useEffect(() => {
    if (!meeting?.id) return undefined;
    join();
    return () => {
      leave({ ended: true });
    };
    // `join`/`leave` are stable for a given meeting id; re-running this on
    // every render would tear the call down and rebuild it continuously.
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [meeting?.id]);

  const rosterByUid = useMemo(() => {
    const map = new Map();
    (call.roster || []).forEach((person) => map.set(person.uid, person));
    return map;
  }, [call.roster]);

  // Agora's own service bots sit in a uid range far above any user id. None
  // joins an advisor meeting today, but the filter costs nothing and keeps a
  // nameless black tile from ever appearing if one ever does.
  const people = (call.remoteUsers || []).filter((user) => !isServiceUid(user.uid));
  const other = people[0] || null;
  const otherName =
    rosterByUid.get(other?.uid)?.name ||
    (call.roster || []).find((person) => person.uid !== call.localUid)?.name ||
    "Waiting for them to join";

  const handleLeave = async () => {
    await leave({ ended: true });
    onClose?.();
  };

  if (!mounted || !meeting) return null;

  const isConnecting = status === "connecting" || status === "idle";

  return createPortal(
    <div className="fixed inset-0 z-[120] flex flex-col bg-cn-p-ink">
      <header className="flex flex-wrap items-center justify-between gap-3 border-b border-white/10 px-5 py-3">
        <div className="min-w-0">
          <p className="truncate text-sm font-semibold text-white">{meeting.topic}</p>
          <p className="truncate text-xs text-white/70">
            {formatMeetingWhen(meeting.scheduled_at)} ·{" "}
            {meeting.viewer_role === "advisor"
              ? meeting.student?.name
              : meeting.advisor?.name}
          </p>
        </div>
        <span className="rounded-full bg-white/10 px-3 py-1 text-xs font-semibold text-white/80">
          {isConnecting ? "Connecting…" : "Connected"}
        </span>
      </header>

      <main className="grid min-h-0 flex-1 gap-4 p-4 sm:grid-cols-2">
        <VideoTile
          track={call.localVideoTrack}
          name="You"
          label="You"
          isLocal
          isMuted={!call.isMicOn}
          isSpeaking={call.activeSpeakerUid === call.localUid}
          fill
        />
        <VideoTile
          track={other?.videoTrack}
          name={otherName}
          label={otherName}
          isSpeaking={Boolean(other) && call.activeSpeakerUid === other.uid}
          fill
        />
      </main>

      {call.error && (
        <p className="px-5 pb-2 text-center text-sm text-white/80" role="alert">
          {call.error}
        </p>
      )}

      <footer className="flex items-center justify-center gap-3 border-t border-white/10 px-5 py-4">
        <RoomButton
          onClick={call.toggleMic}
          active={call.isMicOn}
          label={call.isMicOn ? "Mute microphone" : "Unmute microphone"}
        >
          {call.isMicOn ? <Mic className="h-5 w-5" /> : <MicOff className="h-5 w-5" />}
        </RoomButton>
        <RoomButton
          onClick={call.toggleCamera}
          active={call.isCameraOn}
          label={call.isCameraOn ? "Turn camera off" : "Turn camera on"}
        >
          {call.isCameraOn ? <Video className="h-5 w-5" /> : <VideoOff className="h-5 w-5" />}
        </RoomButton>
        <button
          type="button"
          onClick={handleLeave}
          aria-label="Leave the meeting"
          className="inline-flex h-12 items-center justify-center gap-2 rounded-full bg-cn-p-bad px-6 text-sm font-semibold text-white transition-colors duration-150 hover:bg-red-700"
        >
          <PhoneOff className="h-5 w-5" />
          Leave
        </button>
      </footer>
    </div>,
    document.body,
  );
}

function RoomButton({ onClick, active, label, children }) {
  return (
    <button
      type="button"
      onClick={onClick}
      aria-label={label}
      aria-pressed={active}
      title={label}
      className={`grid h-12 w-12 place-items-center rounded-full transition-colors duration-150 ${
        active
          ? "bg-white/15 text-white hover:bg-white/25"
          : "bg-cn-p-bad text-white hover:bg-red-700"
      }`}
    >
      {children}
    </button>
  );
}

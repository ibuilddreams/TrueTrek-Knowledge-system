"use client";

import { useEffect, useMemo, useRef } from "react";
import { useQuery } from "@tanstack/react-query";
import { useRouter } from "next/navigation";
import { ArrowLeft, MessageCircle, Users } from "lucide-react";
import { useAuth } from "@/hooks/useAuth";
import { ROUTES } from "@/constants/routes";
import Loader from "@/components/ui/Loader";
import { PortalEmpty } from "@/components/features/portal/shell/PortalUI";
import { getRoomMessages } from "@/services/warRoomService";
import { ROOM_SCOPE, roomKey, roomScopeInfo } from "@/lib/warRoom";
import RoomAvatar from "./RoomAvatar";
import RoomMessageBubble from "./RoomMessageBubble";
import RoomComposer from "./RoomComposer";

export default function RoomThread({ room, onBack }) {
  const router = useRouter();
  const { isFaculty } = useAuth();
  const key = roomKey(room);
  const scope = roomScopeInfo(room?.scope);
  const isCourseRoom = (room?.scope || ROOM_SCOPE.COURSE) === ROOM_SCOPE.COURSE;
  const bottomRef = useRef(null);

  const messagesQuery = useQuery({
    // Keyed by the room's `key`, never its id — a course and a pathway can
    // share one, and two rooms sharing a cache entry would show each other's
    // messages.
    queryKey: ["warroomRooms", key, "messages"],
    queryFn: async () => {
      const response = await getRoomMessages(room, { pageSize: 50 });
      return response?.data?.results || [];
    },
    enabled: Boolean(key),
    refetchInterval: 4000,
  });

  // The API returns newest-first pages; the thread displays oldest -> newest.
  const messages = useMemo(() => [...(messagesQuery.data || [])].reverse(), [messagesQuery.data]);

  useEffect(() => {
    bottomRef.current?.scrollIntoView({ block: "end" });
  }, [messages.length]);

  return (
    <div className="flex-1 flex flex-col min-h-0">
      <div className="px-4 py-3 border-b border-cn-p-line flex items-center gap-3 shrink-0">
        {onBack && (
          <button
            type="button"
            onClick={onBack}
            aria-label="Back to rooms"
            className="sm:hidden w-8 h-8 -ml-1 shrink-0 flex items-center justify-center rounded-full text-cn-p-ink-2 hover:bg-cn-p-page transition cursor-pointer"
          >
            <ArrowLeft className="w-4 h-4" />
          </button>
        )}
        <RoomAvatar room={room} size="sm" />
        <div className="min-w-0 flex-1">
          <div className="flex items-center gap-2 min-w-0">
            <p className="text-sm font-semibold text-cn-p-ink truncate">{room.title}</p>
            <span className="shrink-0 px-1.5 py-0.5 rounded-md bg-cn-p-neutral-bg text-[10px] font-bold uppercase tracking-[0.08em] text-cn-p-muted">
              {scope.label}
            </span>
          </div>
          <p className="text-[11px] font-semibold text-cn-p-muted">
            {room.participant_count} in room
          </p>
        </div>
        {isFaculty && isCourseRoom && (
          <button
            type="button"
            onClick={() => router.push(`${ROUTES.TEACHER_PORTAL}/students`)}
            title="View course roster"
            className="hidden sm:inline-flex items-center gap-1.5 px-3 py-1.5 border border-cn-p-line-2 hover:bg-cn-p-page text-cn-p-ink-2 text-[11px] font-semibold rounded-lg transition shrink-0 cursor-pointer"
          >
            <Users className="w-3.5 h-3.5" />
            Roster
          </button>
        )}
      </div>

      <div className="flex-1 min-h-0 overflow-y-auto px-4 py-4 space-y-3">
        {messagesQuery.isLoading ? (
          <Loader fullScreen={false} tone="portal" label="Loading messages..." />
        ) : messages.length === 0 ? (
          <PortalEmpty
            icon={MessageCircle}
            title="No messages yet"
            text={
              isCourseRoom
                ? "Send the first message below."
                : "Everyone on this pathway is in here. Send the first message below."
            }
          />
        ) : (
          <>
            {messages.map((message) => (
              <RoomMessageBubble key={message.id} room={room} message={message} />
            ))}
            <div ref={bottomRef} />
          </>
        )}
      </div>

      <RoomComposer room={room} />
    </div>
  );
}

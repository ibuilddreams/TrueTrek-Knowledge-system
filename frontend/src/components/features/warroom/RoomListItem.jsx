"use client";

import { useEffect, useRef } from "react";
import { formatDayMonth, formatTime, isSameZonedDay } from "@/lib/datetime";
import RoomAvatar from "./RoomAvatar";

// On the programme's clock, like every other time in the app
// (`lib/datetime.js`). The zone is left off the face of a chat row — it is
// the same three characters on every line of every conversation — and
// "today" means today *there*, so a late-evening message does not read as
// yesterday's to one person and today's to another.
function formatTimestamp(isoString) {
  if (!isoString) return "";
  return isSameZonedDay(isoString, new Date())
    ? formatTime(isoString, { zone: false })
    : formatDayMonth(isoString);
}

export default function RoomListItem({ room, isSelected, onSelect }) {
  const lastMessage = room.last_message;
  const rowRef = useRef(null);

  useEffect(() => {
    if (isSelected) rowRef.current?.scrollIntoView({ block: "nearest" });
  }, [isSelected]);

  return (
    <li ref={rowRef}>
      <button
        type="button"
        onClick={onSelect}
        className={`w-full flex items-center gap-3 px-4 py-3 text-left transition cursor-pointer ${
          isSelected ? "bg-cn-p-soft" : "hover:bg-cn-p-page"
        }`}
      >
        <RoomAvatar room={room} />
        <span className="min-w-0 flex-1">
          <span className="flex items-center justify-between gap-2">
            <span className="text-sm font-semibold text-cn-p-ink truncate">{room.title}</span>
            <span className="text-[11px] text-cn-p-muted shrink-0">
              {formatTimestamp(lastMessage?.created_at)}
            </span>
          </span>
          <span className="flex items-center justify-between gap-2 mt-0.5">
            <span className="text-xs truncate text-cn-p-muted font-light">
              {lastMessage
                ? lastMessage.is_deleted
                  ? "Message deleted"
                  : lastMessage.body || "Sent an attachment"
                : "No messages yet"}
            </span>
            <span className="text-[10px] text-cn-p-muted shrink-0">
              {room.participant_count} in room
            </span>
          </span>
        </span>
      </button>
    </li>
  );
}

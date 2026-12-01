"use client";

import { getInitials } from "@/lib/initials";
import { ROOM_SCOPE, roomScopeInfo } from "@/lib/warRoom";

/**
 * A room's picture, in the list and at the top of the thread.
 *
 * A pathway carries no artwork of its own, so instead of falling through to
 * initials — which would make it look like a course whose thumbnail is
 * missing — it is drawn as its own mark in the accent tint. The two kinds of
 * room are told apart at a glance that way, in both places a room is shown.
 */
export default function RoomAvatar({ room, size = "md" }) {
  const dimensions = size === "sm" ? "w-9 h-9 text-xs" : "w-10 h-10 text-sm";
  const isPathway = room?.scope === ROOM_SCOPE.PATHWAY;
  const { icon: Icon, label } = roomScopeInfo(room?.scope);

  if (isPathway) {
    return (
      <span
        aria-label={label}
        className={`${dimensions} rounded-full bg-cn-p-soft border border-cn-p-accent/25 text-cn-p-accent flex items-center justify-center shrink-0`}
      >
        <Icon className="w-4 h-4" />
      </span>
    );
  }

  return (
    <span
      className={`${dimensions} rounded-full bg-cn-p-neutral-bg border border-cn-p-line-2 text-cn-p-ink-2 flex items-center justify-center shrink-0 font-bold overflow-hidden`}
    >
      {room?.thumbnail ? (
        // eslint-disable-next-line @next/next/no-img-element
        <img src={room.thumbnail} alt="" className="w-full h-full object-cover" />
      ) : (
        getInitials(room?.title)
      )}
    </span>
  );
}

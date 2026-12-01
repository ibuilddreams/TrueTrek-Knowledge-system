"use client";

import { roomKey, roomScopeInfo } from "@/lib/warRoom";
import RoomListItem from "./RoomListItem";

/**
 * One scope's rooms under a sticky heading. The list holds two kinds now —
 * the pathways somebody bought and the individual courses — and they answer
 * different questions ("my whole cohort" vs "this one class"), so they are
 * labelled rather than run together in one undifferentiated column.
 */
export default function RoomListSection({ scope, rooms, selectedKey, onSelectRoom }) {
  const { heading, icon: Icon } = roomScopeInfo(scope);

  return (
    <li>
      <p className="sticky top-0 z-10 flex items-center gap-1.5 bg-cn-p-page/95 backdrop-blur-sm px-4 py-2 text-[11px] font-bold uppercase tracking-[0.1em] text-cn-p-muted border-b border-cn-p-line">
        <Icon className="w-3.5 h-3.5" />
        {heading}
        <span className="ml-auto font-bold">{rooms.length}</span>
      </p>
      <ul className="divide-y divide-cn-p-line">
        {rooms.map((room) => (
          <RoomListItem
            key={roomKey(room)}
            room={room}
            isSelected={roomKey(room) === selectedKey}
            onSelect={() => onSelectRoom(room)}
          />
        ))}
      </ul>
    </li>
  );
}

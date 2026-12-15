"use client";

import { Users } from "lucide-react";
import Loader from "@/components/ui/Loader";
import { PortalEmpty } from "@/components/features/portal/shell/PortalUI";
import { groupRoomsByScope, roomKey } from "@/lib/warRoom";
import RoomListItem from "./RoomListItem";
import RoomListSection from "./RoomListSection";

export default function RoomList({ rooms, isLoading, selectedKey, onSelectRoom }) {
  if (isLoading) {
    return (
      <div className="flex-1 flex items-center justify-center">
        <Loader fullScreen={false} tone="portal" label="Loading rooms..." />
      </div>
    );
  }

  if (rooms.length === 0) {
    return (
      <div className="flex-1 flex items-center justify-center p-4">
        <PortalEmpty
          icon={Users}
          title="No war rooms yet"
          text="You'll see a room here for every pathway you've bought and every course you're enrolled in or teach."
        />
      </div>
    );
  }

  const exampleRooms = rooms.filter((room) => room.is_example);
  const liveRooms = rooms.filter((room) => !room.is_example);

  return (
    <ul className="flex-1 min-h-0 overflow-y-auto">
      {exampleRooms.length > 0 && (
        <li className="border-b border-cn-p-line">
          <p className="px-4 pt-3 pb-1 text-[10px] font-bold uppercase tracking-[0.08em] text-cn-p-muted">
            Reference
          </p>
          <ul>
            {exampleRooms.map((room) => (
              <RoomListItem
                key={roomKey(room)}
                room={room}
                isSelected={selectedKey === roomKey(room)}
                onSelect={() => onSelectRoom(room)}
              />
            ))}
          </ul>
        </li>
      )}
      {groupRoomsByScope(liveRooms).map((group) => (
        <RoomListSection
          key={group.scope}
          scope={group.scope}
          rooms={group.rooms}
          selectedKey={selectedKey}
          onSelectRoom={onSelectRoom}
        />
      ))}
    </ul>
  );
}

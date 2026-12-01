"use client";

import { Users } from "lucide-react";
import Loader from "@/components/ui/Loader";
import { PortalEmpty } from "@/components/features/portal/shell/PortalUI";
import { groupRoomsByScope } from "@/lib/warRoom";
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

  return (
    <ul className="flex-1 min-h-0 overflow-y-auto">
      {groupRoomsByScope(rooms).map((group) => (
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

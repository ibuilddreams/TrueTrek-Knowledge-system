"use client";

import { useEffect, useMemo, useState } from "react";
import { useSearchParams } from "next/navigation";
import { useQuery } from "@tanstack/react-query";
import { AlertCircle, RefreshCw } from "lucide-react";
import { getAllMyWarRoomRooms } from "@/services/warRoomService";
import { getApiErrorMessage } from "@/lib/apiErrors";
import { roomKey } from "@/lib/warRoom";
import {
  WAR_ROOM_EXAMPLE_KEY,
  WAR_ROOM_EXAMPLE_ROOM,
} from "@/data/warRoomExample";
import RoomList from "./RoomList";
import RoomThread from "./RoomThread";
import ExampleRoomThread from "./ExampleRoomThread";
import EmptyRoomState from "./EmptyRoomState";

export default function WarRoomScreen({ showExampleConversation = false }) {
  // The *key* of the open room, not the room object: a course and a pathway
  // can share an id (so `id` is not an identity here), and holding the key
  // means the open room is re-read from each poll rather than frozen at the
  // moment it was picked — its last message and member count stay live.
  // Teacher portal opens on the Oumar & Matt example so a first visit has a
  // reference thread instead of an empty pane.
  const searchParams = useSearchParams();
  const courseId = searchParams.get("course");
  const requestedKey = courseId ? `course-${courseId}` : null;
  const [selectedKey, setSelectedKey] = useState(
    showExampleConversation ? WAR_ROOM_EXAMPLE_KEY : requestedKey,
  );

  useEffect(() => {
    if (requestedKey) setSelectedKey(requestedKey);
  }, [requestedKey]);

  const roomsQuery = useQuery({
    queryKey: ["warroomRooms"],
    queryFn: getAllMyWarRoomRooms,
    refetchInterval: 15000,
  });

  const rooms = useMemo(() => roomsQuery.data || [], [roomsQuery.data]);

  // Example room leads the list when the teacher portal asked for it — real
  // rooms follow unchanged.
  const displayRooms = useMemo(
    () =>
      showExampleConversation ? [WAR_ROOM_EXAMPLE_ROOM, ...rooms] : rooms,
    [rooms, showExampleConversation],
  );

  // Most users only belong to one room — jump straight to the thread instead
  // of forcing a pointless one-item list in front of it. A key that no longer
  // matches a room (a pathway refunded, a course unenrolled) falls back the
  // same way. The example key is kept when it is still in the list.
  const selectedRoom = useMemo(() => {
    const match = displayRooms.find((room) => roomKey(room) === selectedKey);
    if (match) return match;
    if (courseId) {
      const courseRoom = displayRooms.find(
        (room) =>
          (room.scope || "COURSE") === "COURSE" && String(room.id) === String(courseId),
      );
      if (courseRoom) return courseRoom;
    }
    if (showExampleConversation) return WAR_ROOM_EXAMPLE_ROOM;
    // A course page asked for that course's room. Do not open the pathway
    // room that happens to sit first in the list.
    if (requestedKey) return null;
    return rooms[0] || null;
  }, [displayRooms, rooms, selectedKey, showExampleConversation, requestedKey, courseId]);

  const isExampleSelected = Boolean(selectedRoom?.is_example);

  if (roomsQuery.isError) {
    return (
      <div className="bg-white border border-cn-p-line-2 rounded-2xl shadow-sm p-8 text-center max-w-lg mx-auto">
        <div className="w-12 h-12 bg-cn-p-bad-bg border border-cn-p-bad-bg text-cn-p-bad rounded-2xl flex items-center justify-center mx-auto mb-4">
          <AlertCircle className="w-6 h-6" />
        </div>
        <p className="text-sm text-cn-p-ink-2 font-light mb-6">
          {getApiErrorMessage(roomsQuery.error, "Unable to load War Room.")}
        </p>
        <button
          type="button"
          onClick={() => roomsQuery.refetch()}
          className="inline-flex items-center gap-2 px-5 py-3 bg-cn-p-accent hover:bg-cn-p-accent-hover text-white text-sm font-semibold rounded-xl shadow-md transition cursor-pointer"
        >
          <RefreshCw className="w-4 h-4" />
          Retry
        </button>
      </div>
    );
  }

  const showList = displayRooms.length > 1;
  // On a phone the list and the thread share the screen: picking a room hands
  // it over, and Back hands it straight back.
  const isThreadOpenOnMobile = Boolean(selectedKey);

  return (
    <div className="bg-white border border-cn-p-line-2 rounded-2xl shadow-xl overflow-hidden relative flex flex-col sm:flex-row min-h-120 h-[calc(100vh-16rem)]">
      {showList && (
        <div
          className={`${isThreadOpenOnMobile ? "hidden" : "flex"} sm:flex flex-col w-full sm:w-80 flex-1 sm:flex-none min-h-0 border-b sm:border-b-0 sm:border-r border-cn-p-line`}
        >
          <RoomList
            rooms={displayRooms}
            isLoading={roomsQuery.isLoading}
            selectedKey={roomKey(selectedRoom)}
            onSelectRoom={(room) => setSelectedKey(roomKey(room))}
          />
        </div>
      )}

      <div
        className={`${!showList || isThreadOpenOnMobile ? "flex" : "hidden"} sm:flex flex-1 min-w-0 flex-col min-h-0`}
      >
        {roomsQuery.isLoading ? (
          <div className="flex-1 flex items-center justify-center">
            <RefreshCw className="w-5 h-5 text-cn-p-muted animate-spin" />
          </div>
        ) : isExampleSelected ? (
          <ExampleRoomThread
            onBack={showList ? () => setSelectedKey(null) : undefined}
          />
        ) : selectedRoom ? (
          <RoomThread
            room={selectedRoom}
            onBack={showList ? () => setSelectedKey(null) : undefined}
          />
        ) : (
          <EmptyRoomState />
        )}
      </div>
    </div>
  );
}

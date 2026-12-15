"use client";

import { ArrowLeft } from "lucide-react";
import AdvisorAvatar from "@/components/ui/AdvisorAvatar";
import { formatTime as formatZonedTime } from "@/lib/datetime";
import {
  WAR_ROOM_EXAMPLE_MESSAGES,
  WAR_ROOM_EXAMPLE_ROOM,
} from "@/data/warRoomExample";

function formatTime(isoString) {
  return formatZonedTime(isoString, { zone: false });
}

// Read-only reference thread. Same bubble furniture as `RoomMessageBubble`,
// without delete or a composer — it is an example, not a live room.
export default function ExampleRoomThread({ onBack }) {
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
        <div className="flex -space-x-2 shrink-0">
          {WAR_ROOM_EXAMPLE_MESSAGES.filter(
            (message, index, list) =>
              list.findIndex((row) => row.sender.id === message.sender.id) ===
              index,
          ).map((message) => (
            <AdvisorAvatar
              key={message.sender.id}
              name={message.sender.name}
              src={message.sender.photo}
              className="w-9 h-9 rounded-full border-2 border-white object-cover"
              fallbackClassName="bg-cn-p-neutral-bg text-cn-p-accent text-xs"
            />
          ))}
        </div>
        <div className="min-w-0 flex-1">
          <div className="flex items-center gap-2 min-w-0">
            <p className="text-sm font-semibold text-cn-p-ink truncate">
              {WAR_ROOM_EXAMPLE_ROOM.title}
            </p>
            <span className="shrink-0 px-1.5 py-0.5 rounded-md bg-cn-p-soft text-[10px] font-bold uppercase tracking-[0.08em] text-cn-p-accent">
              Example
            </span>
          </div>
          <p className="text-[11px] font-semibold text-cn-p-muted">
            Reference for how a War Room thread looks
          </p>
        </div>
      </div>

      <div className="px-4 py-4 space-y-2.5">
        {WAR_ROOM_EXAMPLE_MESSAGES.map((message) => {
          const isMatt = message.sender.id === "example-matt";
          return (
            <div
              key={message.id}
              className={`flex ${isMatt ? "justify-end" : "justify-start"}`}
            >
              <div className="min-w-0 max-w-[75%]">
                <p className="text-[11px] font-semibold text-cn-p-muted mb-0.5 px-1">
                  {message.sender.name}
                  {message.sender.role ? ` · ${message.sender.role}` : ""}
                </p>
                <div
                  className={`rounded-2xl px-3.5 py-2 text-sm leading-snug ${
                    isMatt
                      ? "bg-cn-p-accent text-white rounded-br-sm"
                      : "bg-cn-p-neutral-bg text-cn-p-ink rounded-bl-sm"
                  }`}
                >
                  <p className="wrap-break-word">{message.body}</p>
                  <p
                    className={`mt-1 text-[10px] ${
                      isMatt ? "text-white/70" : "text-cn-p-muted"
                    }`}
                  >
                    {formatTime(message.created_at)}
                  </p>
                </div>
              </div>
            </div>
          );
        })}
      </div>
    </div>
  );
}

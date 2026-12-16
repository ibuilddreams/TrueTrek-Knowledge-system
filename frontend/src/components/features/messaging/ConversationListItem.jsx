"use client";

import { getInitials } from "@/lib/initials";
import { formatDayMonth, formatTime, isSameZonedDay } from "@/lib/datetime";
import AccountStatusDot from "./AccountStatusDot";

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

export default function ConversationListItem({ conversation, isSelected, onSelect }) {
  const other = conversation.other_participant;
  const lastMessage = conversation.last_message;
  const hasUnread = conversation.unread_count > 0;

  return (
    <li>
      <button
        type="button"
        onClick={onSelect}
        className={`w-full flex items-center gap-3 px-4 py-3 text-left transition cursor-pointer ${
          isSelected ? "bg-cn-p-soft" : "hover:bg-cn-p-page"
        }`}
      >
        <span className="relative shrink-0">
          <span className="flex h-10 w-10 items-center justify-center overflow-hidden rounded-full border border-cn-p-line-2 bg-cn-p-neutral-bg text-sm font-bold text-cn-p-ink-2">
            {other?.avatar ? (
              // eslint-disable-next-line @next/next/no-img-element
              <img src={other.avatar} alt="" className="h-full w-full object-cover" />
            ) : (
              getInitials(other?.name)
            )}
          </span>
          <AccountStatusDot
            isOnline={other?.is_online}
            accountStatus={other?.account_status}
          />
        </span>
        <span className="min-w-0 flex-1">
          <span className="flex items-center justify-between gap-2">
            <span
              className={`text-sm truncate ${
                hasUnread ? "font-bold text-cn-p-ink" : "font-semibold text-cn-p-ink"
              }`}
            >
              {other?.name || "Unknown"}
            </span>
            <span className="text-[11px] text-cn-p-muted shrink-0">
              {formatTimestamp(lastMessage?.created_at || conversation.created_at)}
            </span>
          </span>
          <span className="flex items-center justify-between gap-2 mt-0.5">
            <span
              className={`text-xs truncate ${
                hasUnread ? "text-cn-p-ink font-medium" : "text-cn-p-muted font-light"
              }`}
            >
              {lastMessage?.body || "No messages yet"}
            </span>
            {hasUnread && (
              <span className="min-w-4.5 h-4.5 px-1 rounded-full bg-cn-p-accent text-white text-[10px] font-bold flex items-center justify-center shrink-0">
                {conversation.unread_count}
              </span>
            )}
          </span>
        </span>
      </button>
    </li>
  );
}

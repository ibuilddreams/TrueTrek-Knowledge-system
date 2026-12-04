"use client";

import { getInitials } from "@/lib/initials";
import { formatDayMonth, formatTime, isSameZonedDay } from "@/lib/datetime";

/**
 * One student's thread in the admin's list of an advisor's conversations.
 *
 * Shaped like `messaging`'s own `ConversationListItem` so the two read the
 * same, with one difference that is the point of this screen: the badge
 * counts messages waiting on **the advisor**, not on the reader. An admin is
 * not a participant, so "unread by me" would be every message in the thread.
 */
export default function AdminAdvisorConversationRow({ conversation, isSelected, onSelect }) {
  const student = conversation.student;
  const lastMessage = conversation.last_message;
  const waiting = conversation.awaiting_advisor_count || 0;

  // On the programme's clock, like every other time in the app
  // (`lib/datetime.js`). The zone is left off a chat row — it is the same
  // three characters on every line — and "today" means today *there*.
  const stamp = lastMessage?.created_at || conversation.created_at;
  const label = stamp
    ? isSameZonedDay(stamp, new Date())
      ? formatTime(stamp, { zone: false })
      : formatDayMonth(stamp)
    : "";

  return (
    <li>
      <button
        type="button"
        onClick={onSelect}
        className={`flex w-full cursor-pointer items-center gap-3 px-4 py-3 text-left transition ${
          isSelected ? "bg-cn-p-soft" : "hover:bg-cn-p-page"
        }`}
      >
        <span className="flex h-10 w-10 shrink-0 items-center justify-center overflow-hidden rounded-full border border-cn-p-line-2 bg-cn-p-neutral-bg text-sm font-bold text-cn-p-ink-2">
          {student?.avatar ? (
            // eslint-disable-next-line @next/next/no-img-element
            <img src={student.avatar} alt="" className="h-full w-full object-cover" />
          ) : (
            getInitials(student?.name)
          )}
        </span>
        <span className="min-w-0 flex-1">
          <span className="flex items-center justify-between gap-2">
            <span className="truncate text-sm font-semibold text-cn-p-ink">
              {student?.name || "Unknown"}
            </span>
            <span className="shrink-0 text-[11px] text-cn-p-muted">{label}</span>
          </span>
          <span className="mt-0.5 flex items-center justify-between gap-2">
            <span className="truncate text-xs font-light text-cn-p-muted">
              {lastMessage?.is_deleted
                ? "Message deleted"
                : lastMessage?.body || "No messages yet"}
            </span>
            {waiting > 0 && (
              <span
                title={`${waiting} message${waiting === 1 ? "" : "s"} the advisor has not opened`}
                className="flex h-4.5 min-w-4.5 shrink-0 items-center justify-center rounded-full bg-cn-p-warn px-1 text-[10px] font-bold text-white"
              >
                {waiting}
              </span>
            )}
          </span>
        </span>
      </button>
    </li>
  );
}

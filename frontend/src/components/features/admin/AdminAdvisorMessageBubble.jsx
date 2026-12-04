"use client";

import MessageAttachment from "@/components/features/messaging/MessageAttachment";
import MessageCourseCard from "@/components/features/messaging/MessageCourseCard";
import { formatTime } from "@/lib/datetime";

/**
 * One message in a thread an admin is reading rather than taking part in.
 *
 * Deliberately not `messaging`'s own `MessageBubble`. That one is built for a
 * participant: it reads `useAuth` to decide which side a message sits on, and
 * it owns the react, edit, copy and delete controls. An admin is neither
 * party, so "mine" has no meaning here and every one of those actions would
 * be editing somebody else's conversation.
 *
 * The side is therefore chosen by **who sent it** — the advisor's messages on
 * the right, the student's on the left — and each is labelled by name, since
 * a reader who is in neither seat has nothing else to tell them apart.
 *
 * The attachment and course-card renderers *are* reused: both are pure
 * presentation, and a file or a course card must look the same wherever the
 * message is read.
 */
export default function AdminAdvisorMessageBubble({ message, advisorId, senderName }) {
  const isAdvisor = message.sender_id === advisorId;

  if (message.is_deleted) {
    return (
      <div className={`flex ${isAdvisor ? "justify-end" : "justify-start"}`}>
        <div className="max-w-[75%] rounded-2xl border border-cn-p-line bg-cn-p-page px-3.5 py-2.5 text-sm text-cn-p-muted italic">
          This message was deleted
        </div>
      </div>
    );
  }

  return (
    <div className={`flex ${isAdvisor ? "justify-end" : "justify-start"}`}>
      <div className="min-w-0 max-w-[75%]">
        <p
          className={`mb-1 text-[11px] font-semibold text-cn-p-muted ${
            isAdvisor ? "text-right" : "text-left"
          }`}
        >
          {senderName}
        </p>
        <div
          className={`space-y-1.5 rounded-2xl px-3.5 py-2.5 text-sm leading-relaxed ${
            isAdvisor
              ? "rounded-br-sm bg-cn-p-accent text-white"
              : "rounded-bl-sm bg-cn-p-neutral-bg text-cn-p-ink"
          }`}
        >
          <MessageAttachment message={message} />
          <MessageCourseCard course={message.course} />
          {message.body && (
            <p className="whitespace-pre-wrap wrap-break-word">{message.body}</p>
          )}
          <p
            className={`flex items-center gap-1 text-[10px] ${
              isAdvisor ? "text-white/70" : "text-cn-p-muted"
            }`}
          >
            {message.is_edited && <span>edited ·</span>}
            {formatTime(message.created_at, { zone: false })}
            {/* Whether the advisor has opened it is the one piece of state an
                admin is actually here to see, so it is said rather than
                drawn as a tick nobody can interpret. */}
            {!isAdvisor && !message.is_read && <span>· unread by advisor</span>}
          </p>
        </div>
      </div>
    </div>
  );
}

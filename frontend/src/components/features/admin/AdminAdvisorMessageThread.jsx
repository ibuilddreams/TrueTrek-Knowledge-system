"use client";

import { useQuery } from "@tanstack/react-query";
import { ArrowLeft, MessagesSquare } from "lucide-react";
import { getAdminAdvisorConversationMessages } from "@/services/advisorService";
import { getApiErrorMessage } from "@/lib/apiErrors";
import { formatDateTime } from "@/lib/adminFormatters";
import Loader from "@/components/ui/Loader";
import AdminAdvisorMessageBubble from "@/components/features/admin/AdminAdvisorMessageBubble";
import { PortalEmpty } from "@/components/features/portal/shell/PortalUI";

/**
 * One advisor–student thread, read-only.
 *
 * There is no composer, and that is the design rather than an omission: an
 * admin is not a party to this conversation, and the server would refuse a
 * send from them anyway (`messaging`'s own endpoints are scoped to the
 * caller's threads). Nothing here can edit, delete or react either.
 *
 * The server returns the whole thread oldest-first, so it renders top to
 * bottom with no reversing — see `advisor/meetings.py::conversation_messages`.
 */
export default function AdminAdvisorMessageThread({
  advisorId,
  advisorName,
  conversationId,
  onBack,
}) {
  const threadQuery = useQuery({
    queryKey: ["admin-advisor-conversation", String(advisorId), String(conversationId)],
    queryFn: async () =>
      (await getAdminAdvisorConversationMessages(advisorId, conversationId))?.data || null,
    enabled: Boolean(advisorId && conversationId),
  });

  if (threadQuery.isLoading) {
    return (
      <div className="flex flex-1 items-center justify-center p-10">
        <Loader fullScreen={false} tone="portal" label="Loading conversation..." />
      </div>
    );
  }

  if (threadQuery.isError || !threadQuery.data) {
    return (
      <div className="flex flex-1 items-center justify-center p-6">
        <PortalEmpty
          icon={MessagesSquare}
          title="We couldn't load that conversation"
          text={getApiErrorMessage(threadQuery.error, "Try again in a moment.")}
        />
      </div>
    );
  }

  const { conversation, messages = [] } = threadQuery.data;
  const studentName = conversation?.student?.name || "Student";

  return (
    <>
      <div className="flex items-center gap-3 border-b border-cn-p-line px-4 py-3">
        <button
          type="button"
          onClick={onBack}
          aria-label="Back to conversations"
          className="-ml-1 flex h-8 w-8 shrink-0 cursor-pointer items-center justify-center rounded-full text-cn-p-ink-2 transition hover:bg-cn-p-page sm:hidden"
        >
          <ArrowLeft className="h-4 w-4" />
        </button>
        <div className="min-w-0">
          <p className="truncate text-sm font-bold text-cn-p-ink">{studentName}</p>
          <p className="truncate text-xs text-cn-p-ink-2">
            {conversation?.student?.email}
            {conversation?.last_message_at
              ? ` · last message ${formatDateTime(conversation.last_message_at)}`
              : ""}
          </p>
        </div>
      </div>

      <div className="flex min-h-0 flex-1 flex-col gap-3 overflow-y-auto p-4">
        {messages.length === 0 ? (
          <PortalEmpty
            icon={MessagesSquare}
            title="Nothing said yet"
            text="This thread was opened but carries no messages."
          />
        ) : (
          messages.map((message) => (
            <AdminAdvisorMessageBubble
              key={message.id}
              message={message}
              advisorId={Number(advisorId)}
              senderName={
                message.sender_id === Number(advisorId) ? advisorName : studentName
              }
            />
          ))
        )}
      </div>

      {/* Where the composer sits in the advisor's own view. Saying why it is
          absent is better than a blank strip somebody reads as broken. */}
      <p className="border-t border-cn-p-line px-4 py-3 text-[13px] text-cn-p-ink-2">
        Read-only. Only {advisorName} can reply in this thread.
      </p>
    </>
  );
}

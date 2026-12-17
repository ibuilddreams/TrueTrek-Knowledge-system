"use client";

import { useEffect, useMemo, useRef, useState } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { ArrowLeft, MessageCircle } from "lucide-react";
import Loader from "@/components/ui/Loader";
import { PortalEmpty } from "@/components/features/portal/shell/PortalUI";
import { getInitials } from "@/lib/initials";
import { getConversationMessages, markConversationRead } from "@/services/messagingService";
import AccountStatusDot from "./AccountStatusDot";
import MessageBubble from "./MessageBubble";
import MessageComposer from "./MessageComposer";

export default function MessageThread({ conversation, onBack }) {
  const queryClient = useQueryClient();
  const conversationId = conversation.id;
  const messagesPaneRef = useRef(null);
  const [editingMessage, setEditingMessage] = useState(null);

  const messagesQuery = useQuery({
    queryKey: ["conversations", conversationId, "messages"],
    queryFn: async () => {
      const response = await getConversationMessages(conversationId, { pageSize: 50 });
      return response?.data?.results || [];
    },
    enabled: Boolean(conversationId),
    refetchInterval: 4000,
  });

  const markReadMutation = useMutation({
    mutationFn: () => markConversationRead(conversationId),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["conversations"] });
      queryClient.invalidateQueries({ queryKey: ["messagingUnreadCount"] });
    },
  });

  useEffect(() => {
    if (conversation.unread_count > 0) {
      markReadMutation.mutate();
    }
    // Only re-run when the selected conversation changes, not on every
    // unread_count/mutation-identity change (which would loop).
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [conversationId]);

  // The API returns newest-first pages; the thread displays oldest -> newest.
  const messages = useMemo(() => [...(messagesQuery.data || [])].reverse(), [messagesQuery.data]);

  // Scroll only the thread pane — scrollIntoView on the page was dragging the
  // whole portal and still left the composer below the fold on a tall card.
  useEffect(() => {
    const pane = messagesPaneRef.current;
    if (!pane) return;
    pane.scrollTop = pane.scrollHeight;
  }, [messages.length, conversationId]);

  // Switching conversations should always drop any in-progress edit rather
  // than leaving the composer pointed at a message from the previous thread.
  useEffect(() => {
    setEditingMessage(null);
  }, [conversationId]);

  // If the message currently being edited disappears (e.g. deleted from
  // another session, or dropped by a refetch), close the edit composer
  // instead of letting it keep pointing at a message that no longer exists.
  useEffect(() => {
    if (editingMessage && !messages.some((message) => message.id === editingMessage.id)) {
      setEditingMessage(null);
    }
  }, [messages, editingMessage]);

  const other = conversation.other_participant;

  return (
    <div className="flex-1 flex flex-col min-h-0">
      <div className="px-4 py-3 border-b border-cn-p-line flex items-center gap-3 shrink-0">
        {onBack && (
          <button
            type="button"
            onClick={onBack}
            aria-label="Back to conversations"
            className="sm:hidden w-8 h-8 -ml-1 shrink-0 flex items-center justify-center rounded-full text-cn-p-ink-2 hover:bg-cn-p-page transition cursor-pointer"
          >
            <ArrowLeft className="w-4 h-4" />
          </button>
        )}
        <span className="relative shrink-0">
          <span className="flex h-9 w-9 items-center justify-center overflow-hidden rounded-full border border-cn-p-line-2 bg-cn-p-neutral-bg text-xs font-bold text-cn-p-ink-2">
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
        <div className="min-w-0">
          <p className="text-sm font-semibold text-cn-p-ink truncate">{other?.name || "Unknown"}</p>
          <p className="text-[11px] uppercase tracking-wider text-cn-p-muted">{other?.role}</p>
        </div>
      </div>

      <div
        ref={messagesPaneRef}
        className="min-h-0 flex-1 space-y-3 overflow-y-auto px-4 py-4"
      >
        {messagesQuery.isLoading ? (
          <Loader fullScreen={false} tone="portal" label="Loading messages..." />
        ) : messages.length === 0 ? (
          <PortalEmpty
            icon={MessageCircle}
            title="No messages yet"
            text="Send the first message below."
          />
        ) : (
          messages.map((message) => (
            <MessageBubble
              key={message.id}
              conversationId={conversationId}
              message={message}
              isBeingEdited={editingMessage?.id === message.id}
              onStartEdit={setEditingMessage}
            />
          ))
        )}
      </div>

      <MessageComposer
        conversationId={conversationId}
        editingMessage={editingMessage}
        onFinishEditing={() => setEditingMessage(null)}
      />
    </div>
  );
}

"use client";

import { useEffect, useRef, useState } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { ArrowLeft, ChevronDown, MessagesSquare, Send } from "lucide-react";
import {
  getAdminAdvisorConversationMessages,
  sendAdminAdvisorConversationMessage,
} from "@/services/advisorService";
import { getApiErrorMessage } from "@/lib/apiErrors";
import { formatDateTime } from "@/lib/adminFormatters";
import { toastError } from "@/lib/toast";
import Loader from "@/components/ui/Loader";
import AdminAdvisorMessageBubble from "@/components/features/admin/AdminAdvisorMessageBubble";
import { PortalEmpty } from "@/components/features/portal/shell/PortalUI";

const REPLY_AS_OPTIONS = [
  { value: "admin", label: "Admin" },
  { value: "advisor", label: "Advisor" },
];

/**
 * One advisor–student thread, with a composer for the admin.
 *
 * The admin is not a party to the conversation — the server still stores the
 * advisor as `sender` so both seats keep their left/right layout — but the
 * reply picks `as_role` (Admin / Advisor) so the student can see who spoke.
 */
export default function AdminAdvisorMessageThread({
  advisorId,
  advisorName,
  conversationId,
  onBack,
}) {
  const queryClient = useQueryClient();
  const [body, setBody] = useState("");
  const [asRole, setAsRole] = useState("advisor");
  const [isRoleMenuOpen, setIsRoleMenuOpen] = useState(false);
  const textareaRef = useRef(null);
  const roleMenuRef = useRef(null);

  const threadKey = [
    "admin-advisor-conversation",
    String(advisorId),
    String(conversationId),
  ];

  const threadQuery = useQuery({
    queryKey: threadKey,
    queryFn: async () =>
      (await getAdminAdvisorConversationMessages(advisorId, conversationId))?.data || null,
    enabled: Boolean(advisorId && conversationId),
  });

  useEffect(() => {
    setBody("");
    setAsRole("advisor");
    setIsRoleMenuOpen(false);
  }, [conversationId]);

  useEffect(() => {
    if (!isRoleMenuOpen) return undefined;
    const onPointerDown = (event) => {
      if (roleMenuRef.current && !roleMenuRef.current.contains(event.target)) {
        setIsRoleMenuOpen(false);
      }
    };
    document.addEventListener("mousedown", onPointerDown);
    return () => document.removeEventListener("mousedown", onPointerDown);
  }, [isRoleMenuOpen]);

  const sendMutation = useMutation({
    mutationFn: () =>
      sendAdminAdvisorConversationMessage(advisorId, conversationId, {
        body: body.trim(),
        asRole,
      }),
    onSuccess: () => {
      setBody("");
      queryClient.invalidateQueries({ queryKey: threadKey });
      queryClient.invalidateQueries({
        queryKey: ["admin-advisor-conversations", String(advisorId)],
      });
      requestAnimationFrame(() => textareaRef.current?.focus());
    },
    onError: (error) => {
      toastError(getApiErrorMessage(error, "Unable to send message."));
      requestAnimationFrame(() => textareaRef.current?.focus());
    },
  });

  const canSend = Boolean(body.trim()) && !sendMutation.isPending;
  const selectedRoleLabel =
    REPLY_AS_OPTIONS.find((option) => option.value === asRole)?.label || "Advisor";

  const handleSubmit = (event) => {
    event.preventDefault();
    if (!canSend) return;
    sendMutation.mutate();
  };

  const handleKeyDown = (event) => {
    if (event.key === "Enter" && !event.shiftKey) {
      event.preventDefault();
      handleSubmit(event);
    }
  };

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
                message.sender_id === Number(advisorId)
                  ? message.sent_as === "ADMIN"
                    ? "Admin"
                    : advisorName
                  : studentName
              }
            />
          ))
        )}
      </div>

      <form
        onSubmit={handleSubmit}
        className="shrink-0 space-y-2 border-t border-cn-p-line p-3"
      >
        <div className="flex items-end gap-2">
          <textarea
            ref={textareaRef}
            value={body}
            onChange={(event) => setBody(event.target.value)}
            onKeyDown={handleKeyDown}
            rows={1}
            placeholder="Write a message..."
            readOnly={sendMutation.isPending}
            className="max-h-28 flex-1 resize-none rounded-xl border border-cn-p-line-2 px-3.5 py-2.5 text-sm focus:border-cn-p-accent focus:outline-none focus:ring-2 focus:ring-cn-p-accent/20"
          />

          <div ref={roleMenuRef} className="relative shrink-0">
            <button
              type="button"
              onClick={() => setIsRoleMenuOpen((open) => !open)}
              disabled={sendMutation.isPending}
              aria-haspopup="listbox"
              aria-expanded={isRoleMenuOpen}
              title="Reply as"
              className="flex h-10 items-center gap-1 rounded-xl border border-cn-p-line-2 bg-cn-p-card px-2.5 text-xs font-semibold text-cn-p-ink transition hover:bg-cn-p-page disabled:cursor-not-allowed disabled:opacity-40"
            >
              {selectedRoleLabel}
              <ChevronDown className="h-3.5 w-3.5 text-cn-p-ink-2" />
            </button>
            {isRoleMenuOpen && (
              <ul
                role="listbox"
                className="absolute right-0 bottom-full z-20 mb-1 min-w-[140px] overflow-hidden rounded-xl border border-cn-p-line bg-cn-p-card py-1 shadow-cn-2"
              >
                {REPLY_AS_OPTIONS.map((option) => (
                  <li key={option.value}>
                    <button
                      type="button"
                      role="option"
                      aria-selected={asRole === option.value}
                      onClick={() => {
                        setAsRole(option.value);
                        setIsRoleMenuOpen(false);
                      }}
                      className={`flex w-full px-3 py-2 text-left text-sm transition hover:bg-cn-p-page ${
                        asRole === option.value
                          ? "font-semibold text-cn-p-accent"
                          : "text-cn-p-ink"
                      }`}
                    >
                      {option.label}
                    </button>
                  </li>
                ))}
              </ul>
            )}
          </div>

          <button
            type="submit"
            disabled={!canSend}
            className="flex h-10 w-10 shrink-0 cursor-pointer items-center justify-center rounded-xl bg-cn-p-accent text-white transition hover:bg-cn-p-accent-hover disabled:cursor-not-allowed disabled:opacity-40"
            aria-label="Send message"
          >
            <Send className="h-4 w-4" />
          </button>
        </div>
        <p className="px-0.5 text-[11px] text-cn-p-muted">
          Student will see this reply as{" "}
          <span className="font-semibold text-cn-p-ink-2">{selectedRoleLabel}</span>.
        </p>
      </form>
    </>
  );
}

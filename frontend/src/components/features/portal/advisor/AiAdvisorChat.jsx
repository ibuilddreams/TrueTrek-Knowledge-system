"use client";

import { useEffect, useRef, useState } from "react";
import { useMutation } from "@tanstack/react-query";
import { Bot, Send, ShieldCheck } from "lucide-react";
import { requestAdvisorAdvice } from "@/services/advisorService";
import { buildScenario } from "@/data/advisors";
import { getApiErrorMessage } from "@/lib/apiErrors";
import MarkdownMiniRenderer from "@/components/ui/MarkdownMiniRenderer";
import { PortalButton } from "../shell/PortalUI";

/**
 * A conversation with one of the two AI advisors.
 *
 * The transcript lives in React state and nowhere else. `/api/advisor/chat/`
 * is stateless by design — it takes a persona and a scenario and returns one
 * reply — so history is replayed into each request by `buildScenario`, which
 * trims the oldest turns to fit the server's 4000-character cap.
 *
 * Nothing here is persisted, and the screen says so. A student should know
 * that closing the tab loses the thread, and that this is not the private
 * record their conversation with a human advisor is.
 */
export default function AiAdvisorChat({ advisor }) {
  const [messages, setMessages] = useState([]);
  const [draft, setDraft] = useState("");
  const scrollerRef = useRef(null);

  // Switching advisor starts a new conversation: the reply to turn four
  // would otherwise be answered in a voice that never said turns one to three.
  useEffect(() => {
    setMessages([]);
    setDraft("");
  }, [advisor.id]);

  useEffect(() => {
    const scroller = scrollerRef.current;
    if (scroller) scroller.scrollTop = scroller.scrollHeight;
  }, [messages]);

  const askMutation = useMutation({
    mutationFn: async (question) => {
      const history = [...messages, { role: "user", text: question }];
      const response = await requestAdvisorAdvice({
        scenario: buildScenario(history),
        systemPrompt: advisor.systemPrompt,
        advisorName: advisor.name,
      });
      // `advisor/services.py::get_advisor_reply` returns `{"advice": ...}`.
      return response?.advice ?? "";
    },
    onMutate: (question) => {
      setMessages((current) => [...current, { role: "user", text: question }]);
      setDraft("");
    },
    onSuccess: (reply) => {
      const text = typeof reply === "string" && reply.trim() ? reply : null;
      setMessages((current) => [
        ...current,
        text
          ? { role: "advisor", text }
          : {
              role: "advisor",
              isError: true,
              text: "No answer came back. Try asking again.",
            },
      ]);
    },
    onError: (error) => {
      setMessages((current) => [
        ...current,
        {
          role: "advisor",
          isError: true,
          text: getApiErrorMessage(
            error,
            "That didn't go through. Try again in a moment.",
          ),
        },
      ]);
    },
  });

  const handleSubmit = (event) => {
    event.preventDefault();
    const question = draft.trim();
    if (!question || askMutation.isPending) return;
    askMutation.mutate(question);
  };

  return (
    <div className="flex h-[calc(100vh-24rem)] min-h-[460px] flex-col">
      <div ref={scrollerRef} className="min-h-0 flex-1 space-y-4 overflow-y-auto p-5">
        {messages.length === 0 && (
          /* Centred in the scroller rather than pinned to the top, or an
             empty chat is a short greeting above a tall white void. */
          <div className="flex h-full flex-col items-center justify-center gap-3 py-10 text-center">
            <span className="grid h-12 w-12 place-items-center rounded-cn-p-sm bg-cn-p-soft text-cn-p-soft-ink">
              <Bot className="h-6 w-6" />
            </span>
            <p className="text-sm font-semibold text-cn-p-ink">
              Ask {advisor.name}{" "}
              anything — you&apos;ll get an answer straight away
            </p>
            <p className="max-w-sm text-sm text-cn-p-ink-2">
              Ask about courses, recruiting, study plans or what to do next. For
              anything that needs a person who knows you, book a meeting with a
              human advisor instead.
            </p>
          </div>
        )}

        {messages.map((message, index) => (
          <div
            key={`${message.role}-${index}`}
            className={message.role === "user" ? "flex justify-end" : "flex justify-start"}
          >
            <div
              className={`max-w-[85%] rounded-cn-p px-4 py-3 text-sm ${
                message.role === "user"
                  ? "bg-cn-p-accent text-white"
                  : message.isError
                    ? "bg-cn-p-bad-bg text-cn-p-bad"
                    : "bg-cn-p-page text-cn-p-ink"
              }`}
            >
              {message.role === "user" || message.isError ? (
                <p className="whitespace-pre-wrap">{message.text}</p>
              ) : (
                /* `light` is the paper palette — these bubbles are light. */
                <MarkdownMiniRenderer text={message.text} tone="light" />
              )}
            </div>
          </div>
        ))}

        {askMutation.isPending && (
          <div className="flex justify-start">
            <div className="flex items-center gap-2 rounded-cn-p bg-cn-p-page px-4 py-3 text-sm text-cn-p-ink-2">
              <span className="h-3.5 w-3.5 animate-spin rounded-full border-2 border-cn-p-accent border-t-transparent" />
              {advisor.name}{" "}
              is thinking…
            </div>
          </div>
        )}
      </div>

      {/* Not decoration — this audience includes minors, so the line that has
          to be right is the crisis one. It says plainly that this is an AI
          without labouring the point: the card, the heading and the badge
          already do that, and a banner that keeps insisting on what it is not
          reads as defensive rather than helpful.

          `{" "}` is load-bearing. When an interpolation is followed by text
          that wraps onto another line, JSX drops the space between them and
          this renders as "Atlasis an AI assistant". */}
      <div className="flex items-start gap-2.5 border-t border-cn-p-line bg-cn-p-soft px-5 py-3 text-xs text-cn-p-soft-ink">
        <ShieldCheck className="mt-0.5 h-4 w-4 flex-none" />
        <span>
          {advisor.name}{" "}
          is an AI assistant and this chat isn&apos;t saved. If anything is
          urgent, or you are worried about your safety or someone else&apos;s,
          tell a trusted adult now.
        </span>
      </div>

      <form onSubmit={handleSubmit} className="flex items-end gap-3 border-t border-cn-p-line p-4">
        <label htmlFor="ai-advisor-question" className="sr-only">
          Your question for {advisor.name}
        </label>
        <textarea
          id="ai-advisor-question"
          value={draft}
          onChange={(event) => setDraft(event.target.value)}
          onKeyDown={(event) => {
            if (event.key === "Enter" && !event.shiftKey) handleSubmit(event);
          }}
          rows={2}
          placeholder={`Ask ${advisor.name} anything…`}
          disabled={askMutation.isPending}
          className="min-w-0 flex-1 resize-none rounded-cn-p-sm border border-cn-p-line-2 bg-cn-p-card px-3.5 py-2.5 text-sm text-cn-p-ink transition-[border-color] duration-150 placeholder:text-cn-p-muted hover:border-cn-p-ink-2 focus-visible:outline-2 focus-visible:outline-offset-1 focus-visible:outline-cn-p-accent disabled:opacity-60"
        />
        <PortalButton type="submit" disabled={!draft.trim() || askMutation.isPending}>
          <Send className="h-4 w-4" />
          Send
        </PortalButton>
      </form>
    </div>
  );
}

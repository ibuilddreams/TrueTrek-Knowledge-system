"use client";

import { useMemo, useState } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import {
  AlertCircle,
  ArrowLeft,
  CalendarPlus,
  RefreshCw,
  Send,
  ShieldCheck,
} from "lucide-react";
import { askAdvisor, getConversations } from "@/services/messagingService";
import { getAdvisorMeetings, getAdvisors } from "@/services/advisorService";
import { getApiErrorMessage } from "@/lib/apiErrors";
import { toastError } from "@/lib/toast";
import Loader from "@/components/ui/Loader";
import MessageThread from "@/components/features/messaging/MessageThread";
import PortalCard, { PortalCardHead } from "../shell/PortalCard";
import {
  PortalButton,
  PortalKicker,
  PortalPageHead,
  PortalSectionLabel,
} from "../shell/PortalUI";
import AdvisorPicker from "../advisor/AdvisorPicker";
import AiAdvisorChat from "../advisor/AiAdvisorChat";
import AdvisorMeetingRoom from "../advisor/AdvisorMeetingRoom";
import BookMeetingDialog from "../advisor/BookMeetingDialog";
import MeetingCard from "../advisor/MeetingCard";
import { isOpenMeeting } from "../advisor/advisorMeetingUtils";

/**
 * "Ask an advisor", in three steps: pick who, then ask them, then (for a
 * human) book time with them.
 *
 * The picker is the whole point of the screen. Before it, a student's
 * question went to whichever advisor the server judged least busy, which is
 * fine for load but wrong for a student who wants to talk to a particular
 * person — and impossible to book a meeting against.
 *
 * The two kinds of advisor are not interchangeable and the screen never
 * pretends they are. An AI answers immediately, keeps nothing and is labelled
 * as an AI on every surface it appears. A human keeps a private thread,
 * replies in their own time, and is the only one you can sit in a room with.
 */
export default function AskAdvisorTab() {
  const queryClient = useQueryClient();
  const [selection, setSelection] = useState(null);
  const [isBooking, setIsBooking] = useState(false);
  const [openMeeting, setOpenMeeting] = useState(null);

  const advisorsQuery = useQuery({
    queryKey: ["advisors"],
    queryFn: async () => (await getAdvisors())?.data || [],
  });

  const meetingsQuery = useQuery({
    queryKey: ["advisorMeetings"],
    queryFn: async () => (await getAdvisorMeetings())?.data || [],
    // A confirmation can land while the student is looking at the screen,
    // and "can_join" flips on the clock rather than on an event.
    refetchInterval: 60000,
  });

  /**
   * The picker names what the student wanted, not just who they chose.
   * "Book" opens the calendar straight away rather than dropping them on the
   * advisor's panel to press a second, identical-looking button.
   */
  const handlePick = ({ kind, advisor, intent }) => {
    setSelection({ kind, advisor });
    setIsBooking(intent === "book");
  };

  const meetings = meetingsQuery.data || [];

  /**
   * On a person's panel, "your meetings" means the ones with *them*.
   *
   * Unfiltered, every meeting the student holds appeared under every advisor
   * they opened — so a student whose only booking is with one advisor saw it
   * listed under an advisor who has opened no times at all, directly beneath
   * the line saying so. That reads as a meeting they could not possibly have
   * made, and the booking itself is refused twice over (the button is
   * disabled, and `advisor.meetings.request_meeting` rejects any instant not
   * in `available_slots`, which is empty for an advisor with no windows).
   * The picker keeps the whole list, which is the one place "your meetings"
   * genuinely means all of them.
   */
  const scopedMeetings = useMemo(() => {
    if (selection?.kind !== "human") return meetings;
    return meetings.filter(
      (meeting) => String(meeting.advisor?.id) === String(selection.advisor.id),
    );
  }, [meetings, selection]);

  const upcoming = useMemo(() => scopedMeetings.filter(isOpenMeeting), [scopedMeetings]);
  const past = useMemo(
    () => scopedMeetings.filter((meeting) => !isOpenMeeting(meeting)),
    [scopedMeetings],
  );

  if (openMeeting) {
    return (
      <AdvisorMeetingRoom
        meeting={openMeeting}
        onClose={() => {
          setOpenMeeting(null);
          queryClient.invalidateQueries({ queryKey: ["advisorMeetings"] });
        }}
      />
    );
  }

  return (
    <div className="grid grid-cols-[minmax(0,1fr)] gap-6">
      <PortalPageHead
        title="Ask an advisor"
        subtitle={
          selection
            ? "Ask anything, or book time with a person."
            : "Choose who you want to talk to. An AI answers right away; a person replies in their own time and can meet you."
        }
      />

      {selection ? (
        <>
          <div>
            <PortalButton variant="sec" size="sm" onClick={() => setSelection(null)}>
              <ArrowLeft className="h-4 w-4" />
              Choose a different advisor
            </PortalButton>
          </div>

          {selection.kind === "ai" ? (
            <PortalCard className="min-w-0 overflow-hidden">
              <PortalCardHead title={`${selection.advisor.name} · AI advisor`} />
              <AiAdvisorChat advisor={selection.advisor} />
            </PortalCard>
          ) : (
            <HumanAdvisorPanel
              advisor={selection.advisor}
              onBook={() => setIsBooking(true)}
            />
          )}
        </>
      ) : (
        <AdvisorPicker
          advisors={advisorsQuery.data || []}
          isLoading={advisorsQuery.isLoading}
          onPick={handlePick}
        />
      )}

      {/* Not while an AI chat is open. Meetings are a human-advisor thing —
          you cannot book Nova or Atlas — so a meeting card under an AI
          conversation is about somebody who isn't on this screen, and it
          pushed the composer up the page for no reason. It stays on the
          picker and on a human advisor's panel, which is where it belongs. */}
      {selection?.kind !== "ai" && (upcoming.length > 0 || past.length > 0) && (
        <section className="grid gap-3">
          <PortalSectionLabel>
            {selection?.kind === "human"
              ? `Your meetings with ${selection.advisor.name}`
              : "Your meetings"}
          </PortalSectionLabel>
          <div className="grid gap-4">
            {upcoming.map((meeting) => (
              <MeetingCard key={meeting.id} meeting={meeting} onJoin={setOpenMeeting} />
            ))}
            {past.slice(0, 3).map((meeting) => (
              <MeetingCard key={meeting.id} meeting={meeting} onJoin={setOpenMeeting} />
            ))}
          </div>
        </section>
      )}

      {isBooking && selection?.kind === "human" && (
        <BookMeetingDialog
          advisor={selection.advisor}
          onClose={() => setIsBooking(false)}
        />
      )}
    </div>
  );
}

/**
 * A human advisor: the private thread, and the way to book them.
 *
 * The thread is `messaging`'s, not a second chat system — the same
 * Conversation/Message machinery the rest of the portal uses, filtered to
 * this one advisor. A student may hold one thread per advisor.
 */
function HumanAdvisorPanel({ advisor, onBook }) {
  const queryClient = useQueryClient();
  const [justAsked, setJustAsked] = useState(null);

  const conversationQuery = useQuery({
    queryKey: ["conversations", "advisor", advisor.id],
    queryFn: async () => {
      const response = await getConversations({ conversationType: "advisor", pageSize: 50 });
      const all = response?.data?.results || [];
      // The list carries every advisor thread this student holds; this panel
      // is about one of them. `other_participant` is what the serializer
      // exposes — the raw participant columns never reach the client.
      return all.find((conversation) => conversation.other_participant?.id === advisor.id) || null;
    },
    refetchInterval: 15000,
  });

  const conversation = justAsked || conversationQuery.data || null;

  return (
    <div className="grid items-start gap-6 xl:grid-cols-[minmax(0,2fr)_minmax(0,1fr)]">
      <PortalCard className="min-w-0 overflow-hidden">
        <PortalCardHead title={advisor.name} />
        {conversationQuery.isError ? (
          <div className="flex flex-col items-center gap-3 p-10 text-center">
            <span className="grid h-12 w-12 place-items-center rounded-cn-p-sm bg-cn-p-bad-bg text-cn-p-bad">
              <AlertCircle className="h-6 w-6" />
            </span>
            <p className="text-sm text-cn-p-ink-2">
              {getApiErrorMessage(conversationQuery.error, "Unable to load this conversation.")}
            </p>
            <PortalButton size="sm" onClick={() => conversationQuery.refetch()}>
              <RefreshCw className="h-3.5 w-3.5" />
              Retry
            </PortalButton>
          </div>
        ) : conversationQuery.isLoading ? (
          <div className="p-10">
            <Loader fullScreen={false} tone="portal" label="Loading your conversation..." />
          </div>
        ) : conversation ? (
          <div className="flex h-[calc(100vh-26rem)] min-h-[420px] flex-col">
            <MessageThread conversation={conversation} />
          </div>
        ) : (
          <AskQuestionForm
            advisor={advisor}
            onAsked={(created) => {
              setJustAsked(created);
              queryClient.invalidateQueries({ queryKey: ["conversations", "advisor"] });
            }}
          />
        )}
      </PortalCard>

      <div className="grid gap-4">
        <PortalCard className="flex flex-col gap-3 p-5">
          <PortalKicker>Meet face to face</PortalKicker>
          <p className="text-sm text-cn-p-ink-2">
            Book a video meeting with {advisor.name}. You pick a time from their
            calendar and they confirm it.
          </p>
          <PortalButton onClick={onBook} disabled={!advisor.accepts_meetings}>
            <CalendarPlus className="h-4 w-4" />
            Book a meeting
          </PortalButton>
          {!advisor.accepts_meetings && (
            /* The explicit space below is load-bearing: JSX drops the space
               between an interpolation and text that wraps onto the next line.
               A JSX-style comment cannot sit here — this is a parenthesised
               `&&` expression, not JSX children — so it is a plain one. */
            <p className="text-xs text-cn-p-muted">
              {advisor.name}{" "}
              has not opened any times yet. Your question above still reaches
              them.
            </p>
          )}
        </PortalCard>

        <PortalCard className="flex flex-col gap-3 p-5">
          <PortalKicker>How this works</PortalKicker>
          <p className="text-sm text-cn-p-ink-2">
            Your question goes to {advisor.name}{" "}
            and their reply lands in this conversation. You&apos;ll get a
            notification when it does, and it is private — only the two of you
            can read it.
          </p>
          {/* The one line on this screen that has to be right. An advisor
              reply is not immediate, so anything that cannot wait must not be
              left sitting in a queue. */}
          <div className="mt-1 flex items-start gap-2.5 rounded-cn-p-sm bg-cn-p-soft p-3.5 text-sm text-cn-p-soft-ink">
            <ShieldCheck className="mt-0.5 h-4 w-4 flex-none" />
            <span>
              If something is urgent, or you are worried about your safety or
              someone else&apos;s, tell a trusted adult at your school now
              rather than waiting for a reply here.
            </span>
          </div>
        </PortalCard>
      </div>
    </div>
  );
}

function AskQuestionForm({ advisor, onAsked }) {
  const [body, setBody] = useState("");

  const askMutation = useMutation({
    mutationFn: () => askAdvisor(body.trim(), advisor.id),
    onSuccess: (response) => {
      setBody("");
      onAsked(response?.data);
    },
    onError: (error) => {
      toastError(getApiErrorMessage(error, "Unable to send your question. Please try again."));
    },
  });

  const handleSubmit = (event) => {
    event.preventDefault();
    if (!body.trim() || askMutation.isPending) return;
    askMutation.mutate();
  };

  return (
    <form onSubmit={handleSubmit} className="grid gap-4 p-5">
      <div className="grid gap-1">
        <label htmlFor="advisor-question" className="text-sm font-semibold text-cn-p-ink">
          Your question for {advisor.name}
        </label>
        <p className="text-sm text-cn-p-ink-2">
          Courses, recruiting, NIL, or anything else you are weighing up.
        </p>
      </div>
      <textarea
        id="advisor-question"
        value={body}
        onChange={(event) => setBody(event.target.value)}
        disabled={askMutation.isPending}
        placeholder="Type your question..."
        rows={6}
        className="w-full resize-none rounded-cn-p-sm border border-cn-p-line-2 bg-cn-p-card px-3.5 py-2.5 text-sm text-cn-p-ink transition-[border-color] duration-150 placeholder:text-cn-p-muted hover:border-cn-p-ink-2 focus-visible:outline-2 focus-visible:outline-offset-1 focus-visible:outline-cn-p-accent disabled:opacity-60"
      />
      <PortalButton type="submit" disabled={!body.trim() || askMutation.isPending} className="w-full">
        {askMutation.isPending ? (
          <>
            <span className="h-4 w-4 animate-spin rounded-full border-2 border-white border-t-transparent" />
            Sending...
          </>
        ) : (
          <>
            <Send className="h-[18px] w-[18px]" />
            Send question
          </>
        )}
      </PortalButton>
    </form>
  );
}

"use client";

import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { CalendarClock, Globe, Mail } from "lucide-react";
import {
  getAdvisorInquiries,
  setAdvisorInquiryStatus,
} from "@/services/advisorService";
import { getApiErrorMessage } from "@/lib/apiErrors";
import { formatDateTime } from "@/lib/adminFormatters";
import { toastError } from "@/lib/toast";
import Loader from "@/components/ui/Loader";
import PortalCard from "../shell/PortalCard";
import {
  PortalButton,
  PortalEmpty,
  PortalPill,
} from "../shell/PortalUI";

/**
 * Questions people sent this advisor from the public homepage.
 *
 * Separate from the "Questions" view beside it, and the difference is not
 * cosmetic: that one is a `messaging` thread with a signed-in **student**,
 * answered in the portal. These come from visitors with no account, so there
 * is nothing to reply *into* — the advisor writes back by email to the
 * address the asker gave, and the status row below is the advisor's own
 * bookkeeping rather than anything the server can verify.
 *
 * The card says in as many words that nothing here was answered by AI,
 * because the homepage card it comes from used to do exactly that and the
 * advisor needs to know these are unanswered.
 *
 * A **meeting request** is one of these with a proposed time on it, not a
 * booking: there is no `AdvisorMeeting` behind it and no slot held, because
 * the person asking has no account to put on one. The card says so in the
 * line under the time, so an advisor never assumes a room exists.
 */
export default function WebsiteInquiries() {
  const queryClient = useQueryClient();

  const inquiriesQuery = useQuery({
    queryKey: ["advisorInquiries"],
    queryFn: async () => (await getAdvisorInquiries())?.data || [],
    refetchInterval: 60000,
  });

  const statusMutation = useMutation({
    mutationFn: ({ id, status }) => setAdvisorInquiryStatus(id, status),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["advisorInquiries"] });
      // The bell counts this type too, so an inquiry marked read should not
      // leave a notification standing behind it.
      queryClient.invalidateQueries({ queryKey: ["notifications"] });
    },
    onError: (error) =>
      toastError(getApiErrorMessage(error, "Could not update that question.")),
  });

  if (inquiriesQuery.isLoading) {
    return (
      <PortalCard className="p-10">
        <Loader fullScreen={false} tone="portal" label="Loading your questions..." />
      </PortalCard>
    );
  }

  const inquiries = inquiriesQuery.data || [];

  if (inquiries.length === 0) {
    return (
      <PortalCard>
        <PortalEmpty
          icon={Globe}
          title="Nothing from the website yet"
          text="When somebody sends you a question or asks to meet you from the Cool Nerdz homepage, it arrives here with their email address so you can reply."
        />
      </PortalCard>
    );
  }

  return (
    <div className="grid gap-4">
      {inquiries.map((inquiry) => (
        <InquiryCard
          key={inquiry.id}
          inquiry={inquiry}
          isSaving={
            statusMutation.isPending &&
            statusMutation.variables?.id === inquiry.id
          }
          onStatus={(status) => statusMutation.mutate({ id: inquiry.id, status })}
        />
      ))}
    </div>
  );
}

const STATUS_TONES = {
  NEW: "blue",
  READ: "neutral",
  ANSWERED: "neutral",
};

const STATUS_LABELS = {
  NEW: "New",
  READ: "Read",
  ANSWERED: "Answered",
};

function InquiryCard({ inquiry, isSaving, onStatus }) {
  const isAnswered = inquiry.status === "ANSWERED";
  const isMeeting = inquiry.kind === "MEETING";

  return (
    <PortalCard className="p-5">
      <div className="flex flex-wrap items-start justify-between gap-3">
        <div className="min-w-0">
          <div className="flex flex-wrap items-center gap-2">
            <h3 className="text-[15px] font-bold text-cn-p-ink">
              {inquiry.asker_name}
            </h3>
            <PortalPill tone={STATUS_TONES[inquiry.status] || "neutral"}>
              {STATUS_LABELS[inquiry.status] || inquiry.status}
            </PortalPill>
            {isMeeting && (
              <PortalPill tone="blue">Meeting request</PortalPill>
            )}
            {inquiry.topic && (
              <PortalPill tone="neutral">{inquiry.topic}</PortalPill>
            )}
          </div>
          <p className="mt-1 text-[13px] text-cn-p-ink-2">
            {formatDateTime(inquiry.created_at)} · from the website
          </p>
        </div>

        {/* The reply route. A visitor has no account and no thread, so this
            is the only way to answer them — which is why the address is on
            the card rather than behind a click. */}
        <a
          href={`mailto:${inquiry.asker_email}?subject=${encodeURIComponent(
            isMeeting
              ? `Re: meeting${inquiry.topic ? ` about ${inquiry.topic}` : ""}`
              : `Re: your question${inquiry.topic ? ` about ${inquiry.topic}` : ""}`,
          )}`}
          className="inline-flex h-9 shrink-0 items-center gap-2 rounded-cn-p-sm bg-cn-p-accent px-3.5 text-[13px] font-semibold text-white transition-colors duration-150 hover:bg-cn-p-accent-hover"
        >
          <Mail className="h-4 w-4" />
          {isMeeting ? "Confirm by email" : "Reply by email"}
        </a>
      </div>

      {/* The hour they asked for, written on the programme's clock like every
          other time in this product (`lib/datetime.js` — never
          `toLocaleString`, which would read the advisor's own timezone and
          show them a different hour from the one the visitor picked). */}
      {isMeeting && inquiry.preferred_at && (
        <div className="mt-4 flex flex-wrap items-center gap-2.5 rounded-cn-p-sm bg-cn-p-page px-3.5 py-3">
          <CalendarClock className="h-4 w-4 flex-none text-cn-p-accent" />
          <span className="text-sm font-semibold text-cn-p-ink">
            {formatDateTime(inquiry.preferred_at)}
          </span>
          <span className="text-[13px] text-cn-p-ink-2">
            · their preference, nothing is booked
          </span>
        </div>
      )}

      <p className="mt-4 text-sm leading-relaxed whitespace-pre-line text-cn-p-ink">
        {inquiry.question}
      </p>

      <p className="mt-3 text-[13px] text-cn-p-ink-2">{inquiry.asker_email}</p>

      <div className="mt-4 flex flex-wrap gap-2 border-t border-cn-p-line pt-4">
        {inquiry.status === "NEW" && (
          <PortalButton
            size="sm"
            variant="sec"
            disabled={isSaving}
            onClick={() => onStatus("READ")}
          >
            Mark read
          </PortalButton>
        )}
        <PortalButton
          size="sm"
          variant={isAnswered ? "sec" : "pri"}
          disabled={isSaving || isAnswered}
          onClick={() => onStatus("ANSWERED")}
        >
          {isAnswered
            ? "Answered"
            : isMeeting
              ? "I've confirmed"
              : "I've replied"}
        </PortalButton>
      </div>
    </PortalCard>
  );
}

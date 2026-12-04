"use client";

import { useQuery } from "@tanstack/react-query";
import { CalendarClock, Globe, Mail } from "lucide-react";
import { getAdminAdvisorInquiries } from "@/services/advisorService";
import { getApiErrorMessage } from "@/lib/apiErrors";
import { formatDateTime } from "@/lib/adminFormatters";
import Loader from "@/components/ui/Loader";
import PortalCard from "@/components/features/portal/shell/PortalCard";
import { PortalEmpty, PortalPill } from "@/components/features/portal/shell/PortalUI";

const STATUS_TONES = {
  NEW: "blue",
  READ: "neutral",
  ANSWERED: "ok",
};

const STATUS_LABELS = {
  NEW: "Unread",
  READ: "Read",
  ANSWERED: "Answered",
};

/**
 * What the public homepage sent this advisor, as an admin reads it.
 *
 * The same rows the advisor sees in their own portal (`WebsiteInquiries`),
 * through the same serializer — but this panel offers no buttons, because
 * read and answered are the **advisor's** own bookkeeping and nothing is
 * derived from either. An admin marking somebody else's question answered
 * would be recording a reply they did not send.
 *
 * `status` is also not something the server can verify: the answer leaves the
 * platform by email, so the chip says what the advisor claimed rather than
 * what happened, and the panel says so in as many words.
 *
 * Every time here is on the programme's clock (`lib/datetime.js` through
 * `formatDateTime`), never `toLocaleString` — an admin in Karachi and the
 * advisor in Atlanta have to be reading the same hour as the visitor picked.
 */
export default function AdminAdvisorInquiriesPanel({ advisorId }) {
  const inquiriesQuery = useQuery({
    queryKey: ["admin-advisor-inquiries", String(advisorId)],
    queryFn: async () => (await getAdminAdvisorInquiries(advisorId))?.data || [],
    enabled: Boolean(advisorId),
  });

  if (inquiriesQuery.isLoading) {
    return (
      <PortalCard className="p-10">
        <Loader fullScreen={false} tone="portal" label="Loading questions..." />
      </PortalCard>
    );
  }

  if (inquiriesQuery.isError) {
    return (
      <PortalCard>
        <PortalEmpty
          icon={Globe}
          title="We couldn't load those questions"
          text={getApiErrorMessage(inquiriesQuery.error, "Try again in a moment.")}
        />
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
          text="When somebody sends this advisor a question or asks to meet them from the Cool Nerdz homepage, it arrives here."
        />
      </PortalCard>
    );
  }

  return (
    <div className="grid gap-4">
      <p className="text-[13px] text-cn-p-ink-2">
        Read, answered and unread are the advisor&rsquo;s own bookkeeping. Replies leave
        the platform by email, so nothing here is confirmation that one was sent.
      </p>

      {inquiries.map((inquiry) => (
        <PortalCard key={inquiry.id} className="p-5">
          <div className="flex flex-wrap items-start justify-between gap-3">
            <div className="min-w-0">
              <div className="flex flex-wrap items-center gap-2">
                <h3 className="text-[15px] font-bold text-cn-p-ink">{inquiry.asker_name}</h3>
                <PortalPill tone={STATUS_TONES[inquiry.status] || "neutral"}>
                  {STATUS_LABELS[inquiry.status] || inquiry.status}
                </PortalPill>
                {inquiry.kind === "MEETING" && (
                  <PortalPill tone="blue">Meeting request</PortalPill>
                )}
                {inquiry.topic && <PortalPill tone="neutral">{inquiry.topic}</PortalPill>}
              </div>
              <p className="mt-1 text-[13px] text-cn-p-ink-2">
                {formatDateTime(inquiry.created_at)} · from the website
              </p>
            </div>

            <a
              href={`mailto:${inquiry.asker_email}`}
              className="inline-flex h-9 shrink-0 items-center gap-2 rounded-cn-p-sm border border-cn-p-line-2 bg-cn-p-card px-3.5 text-[13px] font-semibold text-cn-p-ink transition-colors duration-150 hover:border-cn-p-ink"
            >
              <Mail className="h-4 w-4" />
              {inquiry.asker_email}
            </a>
          </div>

          {inquiry.kind === "MEETING" && inquiry.preferred_at && (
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

          {(inquiry.read_at || inquiry.answered_at) && (
            <p className="mt-3 border-t border-cn-p-line pt-3 text-[13px] text-cn-p-ink-2">
              {inquiry.read_at && <>Read {formatDateTime(inquiry.read_at)}</>}
              {inquiry.read_at && inquiry.answered_at && " · "}
              {inquiry.answered_at && (
                <>Marked answered {formatDateTime(inquiry.answered_at)}</>
              )}
            </p>
          )}
        </PortalCard>
      ))}
    </div>
  );
}

"use client";

import { useState } from "react";
import { useQuery } from "@tanstack/react-query";
import { MessagesSquare } from "lucide-react";
import { getAdminAdvisorConversations } from "@/services/advisorService";
import { getApiErrorMessage } from "@/lib/apiErrors";
import Loader from "@/components/ui/Loader";
import AdminAdvisorConversationRow from "@/components/features/admin/AdminAdvisorConversationRow";
import AdminAdvisorMessageThread from "@/components/features/admin/AdminAdvisorMessageThread";
import PortalCard from "@/components/features/portal/shell/PortalCard";
import { PortalEmpty } from "@/components/features/portal/shell/PortalUI";

/**
 * The students who asked this advisor something inside the portal.
 *
 * The two-column list-and-thread shape is the advisor's own "Questions" view
 * (`AdvisorQuestionsTab`), so an admin is looking at the same conversation
 * laid out the same way. The thread itself has a composer: an admin can reply
 * as Admin or as the Advisor so the student can tell who spoke.
 *
 * Separate from the "From the website" tab beside it, and the difference is
 * not cosmetic: those come from visitors with **no account** and are answered
 * by email, while these are threads between two accounts. That is exactly the
 * split the advisor's own portal makes, for the same reason.
 *
 * On a phone the list and the thread take the whole width in turn, which is
 * why the thread carries its own back arrow — the same arrangement
 * `AdvisorQuestionsTab` uses.
 */
export default function AdminAdvisorConversationsPanel({ advisorId, advisorName }) {
  const [selectedId, setSelectedId] = useState(null);

  const conversationsQuery = useQuery({
    queryKey: ["admin-advisor-conversations", String(advisorId)],
    queryFn: async () => (await getAdminAdvisorConversations(advisorId))?.data || [],
    enabled: Boolean(advisorId),
  });

  if (conversationsQuery.isLoading) {
    return (
      <PortalCard className="p-10">
        <Loader fullScreen={false} tone="portal" label="Loading conversations..." />
      </PortalCard>
    );
  }

  if (conversationsQuery.isError) {
    return (
      <PortalCard>
        <PortalEmpty
          icon={MessagesSquare}
          title="We couldn't load those conversations"
          text={getApiErrorMessage(conversationsQuery.error, "Try again in a moment.")}
        />
      </PortalCard>
    );
  }

  const conversations = conversationsQuery.data || [];

  if (conversations.length === 0) {
    return (
      <PortalCard>
        <PortalEmpty
          icon={MessagesSquare}
          title="No student questions yet"
          text={`When a signed-in student asks ${advisorName || "this advisor"} something from their portal, the thread appears here.`}
        />
      </PortalCard>
    );
  }

  return (
    /* Taller than the advisor's own version of this panel allows for: that
       one sits under a page head alone, while this one has a profile card,
       four stat tiles and a tab rail above it. The offset is bigger and the
       height is capped so the panel never runs past the fold and leaves the
       page scrolling as well as the thread. */
    <PortalCard className="relative flex h-[calc(100vh-430px)] max-h-[720px] min-h-[480px] flex-col overflow-hidden sm:flex-row">
      <div
        className={`${selectedId ? "hidden" : "flex"} min-h-0 w-full flex-1 flex-col border-b border-cn-p-line sm:flex sm:w-[300px] sm:flex-none sm:border-b-0 sm:border-r`}
      >
        <ul className="min-h-0 flex-1 divide-y divide-cn-p-line overflow-y-auto">
          {conversations.map((conversation) => (
            <AdminAdvisorConversationRow
              key={conversation.id}
              conversation={conversation}
              isSelected={conversation.id === selectedId}
              onSelect={() => setSelectedId(conversation.id)}
            />
          ))}
        </ul>
      </div>

      <div
        className={`${selectedId ? "flex" : "hidden"} min-h-0 min-w-0 flex-1 flex-col sm:flex`}
      >
        {selectedId ? (
          <AdminAdvisorMessageThread
            advisorId={advisorId}
            advisorName={advisorName}
            conversationId={selectedId}
            onBack={() => setSelectedId(null)}
          />
        ) : (
          <div className="flex flex-1 items-center justify-center">
            <PortalEmpty
              icon={MessagesSquare}
              title="Pick a conversation"
              text="Choose a student on the left to read what they and the advisor said."
            />
          </div>
        )}
      </div>
    </PortalCard>
  );
}

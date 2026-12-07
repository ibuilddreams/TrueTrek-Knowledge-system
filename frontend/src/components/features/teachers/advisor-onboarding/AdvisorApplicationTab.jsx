"use client";

import { useQuery } from "@tanstack/react-query";
import { Handshake, MessageCircleQuestion, RefreshCw } from "lucide-react";
import { getMyAdvisorApplication } from "@/services/advisorOnboardingService";
import { useAdvisorApprovalState } from "@/hooks/useAdvisorApprovalState";
import { getApiErrorMessage } from "@/lib/apiErrors";
import {
  APPLICATION_STATUS,
  EDITABLE_STATUSES,
} from "@/constants/advisorOnboarding";
import Loader from "@/components/ui/Loader";
import PortalCard from "@/components/features/portal/shell/PortalCard";
import { PortalButton } from "@/components/features/portal/shell/PortalUI";
import { portalHref } from "@/components/features/portal/shell/portalNav";
import { AUTH_ROLES } from "@/constants/auth";
import ReviewNotesBanner from "../onboarding/ReviewNotesBanner";
import AdvisorOnboardingWizard from "./AdvisorOnboardingWizard";
import AdvisorApplicationStatusPanel from "./AdvisorApplicationStatusPanel";
import AdvisorApplicationInvite from "./AdvisorApplicationInvite";
import { ADVISOR_APPLICATION_QUERY_KEY } from "./queryKeys";

/**
 * Faculty Portal → Advisor application: how a teacher who is already here asks
 * for a seat on the advisory council, and where they come back to watch it.
 *
 * **This is not `AdvisorOnboardingScreen`, and the difference is the whole
 * point.** That screen *replaces* the portal for somebody who signed up as an
 * advisor and has nothing else here yet — it paints its own page, carries its
 * own header and account menu, and stands in front of everything until the
 * application is submitted. This one is an ordinary tab inside a portal its
 * owner has been using for months: nothing is taken away while they apply,
 * nothing is locked, and if they are turned down they are left exactly where
 * they started (`AdvisorOnboarding.Origin`). The two share the wizard, the
 * status panel and the review-notes banner, because what is *asked* of the
 * two applicants is identical — only the consequences of asking differ.
 *
 * Four states, in the order one teacher meets them:
 *
 * 1. **No application** — `AdvisorApplicationInvite`, which says what the seat
 *    is and what will be asked for before anything is created.
 * 2. **Theirs to edit** (DRAFT, or CHANGES_REQUESTED after a reviewer sent it
 *    back) — the six-step wizard, with the reviewer's notes above it.
 * 3. **With the review team** (SUBMITTED, UNDER_REVIEW) or **refused**
 *    (REJECTED) — the read-only status panel.
 * 4. **Approved** — a short confirmation pointing at the advisor tab that has
 *    just appeared in the rail. Reached only by URL or by a stale tab, since
 *    the rail entry that leads here goes the moment approval lands.
 */
export default function AdvisorApplicationTab() {
  const { canApply, hasApplication, isLoading: isStateLoading } =
    useAdvisorApprovalState();

  const {
    data: application,
    isLoading,
    isError,
    error,
    refetch,
  } = useQuery({
    queryKey: ADVISOR_APPLICATION_QUERY_KEY,
    queryFn: async () => (await getMyAdvisorApplication())?.data,
    // `/me/` 404s for an account with no application, which is the ordinary
    // state of every teacher who has never applied rather than a fault — so
    // it is only asked for once the status query says there is one to fetch,
    // and a 404 is never retried into a spinner that outlives the answer.
    enabled: hasApplication,
    retry: false,
  });

  if (isStateLoading || (hasApplication && isLoading)) {
    return <Loader tone="portal" label="Loading your advisor application..." />;
  }

  // Nothing to show and nothing to start: an account that is already on the
  // council, or one whose own teaching application has not been decided. The
  // rail does not offer this tab in either case, so this is what a URL or a
  // tab left open across an approval lands on.
  if (!hasApplication && !canApply) {
    return <NothingToApplyFor />;
  }

  if (!hasApplication) {
    return <AdvisorApplicationInvite />;
  }

  if (isError || !application) {
    return (
      <PortalCard className="p-8 text-center sm:p-12">
        <p className="mb-5 text-sm font-light text-cn-p-ink-2">
          {getApiErrorMessage(error, "Unable to load your advisor application.")}
        </p>
        <PortalButton variant="sec" onClick={() => refetch()}>
          <RefreshCw aria-hidden="true" className="h-3.5 w-3.5" />
          Try again
        </PortalButton>
      </PortalCard>
    );
  }

  if (application.status === APPLICATION_STATUS.APPROVED) {
    return <AlreadyApproved />;
  }

  if (EDITABLE_STATUSES.includes(application.status)) {
    return (
      <div className="space-y-6">
        {application.status === APPLICATION_STATUS.CHANGES_REQUESTED && (
          <ReviewNotesBanner application={application} />
        )}
        <AdvisorOnboardingWizard
          application={application}
          queryKey={ADVISOR_APPLICATION_QUERY_KEY}
        />
      </div>
    );
  }

  return <AdvisorApplicationStatusPanel application={application} />;
}

/** Approved — said once, with the door it opened. */
function AlreadyApproved() {
  return (
    <PortalCard className="flex flex-col items-center gap-4 p-8 text-center sm:p-12">
      <span className="grid h-14 w-14 flex-none place-items-center rounded-cn-p-sm bg-cn-p-ok-bg text-cn-p-ok">
        <Handshake aria-hidden="true" className="h-6 w-6" />
      </span>
      <div className="flex flex-col gap-2">
        <h2 className="text-xl font-bold tracking-[-0.015em] text-cn-p-ink sm:text-2xl">
          You’re on the advisory council
        </h2>
        <p className="mx-auto max-w-[62ch] text-sm leading-relaxed font-light text-cn-p-ink-2">
          Your application was approved. Students can find you on the advisor
          roster, ask you questions and request meetings — set your availability
          so they have times to book.
        </p>
      </div>
      <PortalButton
        as="link"
        href={portalHref(AUTH_ROLES.FACULTY, "advisor")}
        className="mt-1"
      >
        <MessageCircleQuestion aria-hidden="true" className="h-4 w-4" />
        Open Ask an advisor
      </PortalButton>
    </PortalCard>
  );
}

/**
 * An account with nothing to apply for.
 *
 * Deliberately one screen for the two reasons rather than two: both say "not
 * from here", neither is an error, and an unapproved teacher already has the
 * application banner across the top of this portal telling them what they are
 * waiting on. Saying it a second time here would read as a second queue.
 */
function NothingToApplyFor() {
  return (
    <PortalCard className="flex flex-col items-center gap-4 p-8 text-center sm:p-12">
      <span className="grid h-14 w-14 flex-none place-items-center rounded-cn-p-sm bg-cn-p-soft text-cn-p-soft-ink">
        <Handshake aria-hidden="true" className="h-6 w-6" />
      </span>
      <div className="flex flex-col gap-2">
        <h2 className="text-xl font-bold tracking-[-0.015em] text-cn-p-ink sm:text-2xl">
          There’s no advisor application to open
        </h2>
        <p className="mx-auto max-w-[62ch] text-sm leading-relaxed font-light text-cn-p-ink-2">
          Either you are already on the advisory council, or your teaching
          account is still waiting on an admin. Applications to advise open once
          a teacher is approved.
        </p>
      </div>
      <PortalButton
        as="link"
        variant="sec"
        href={portalHref(AUTH_ROLES.FACULTY, "dashboard")}
        className="mt-1"
      >
        Back to dashboard
      </PortalButton>
    </PortalCard>
  );
}

"use client";

import { useQuery } from "@tanstack/react-query";
import { Handshake, RefreshCw } from "lucide-react";
import { getMyAdvisorApplication } from "@/services/advisorOnboardingService";
import { getApiErrorMessage } from "@/lib/apiErrors";
import { ROUTES } from "@/constants/routes";
import {
  APPLICATION_STATUS,
  EDITABLE_STATUSES,
} from "@/constants/advisorOnboarding";
import Loader from "@/components/ui/Loader";
import MessagesScreen from "@/components/features/messaging/MessagesScreen";
import ProfileForm from "@/components/features/profile/ProfileForm";
import { portalHref } from "@/components/features/portal/shell/portalNav";
import { AUTH_ROLES } from "@/constants/auth";
import OnboardingScreenFrame from "@/components/features/teachers/onboarding/OnboardingScreenFrame";
import OnboardingSideRoom from "@/components/features/teachers/onboarding/OnboardingSideRoom";
import ReviewNotesBanner from "../onboarding/ReviewNotesBanner";
import AdvisorOnboardingWizard from "./AdvisorOnboardingWizard";
import AdvisorApplicationStatusPanel from "./AdvisorApplicationStatusPanel";
import { ADVISOR_APPLICATION_QUERY_KEY } from "./queryKeys";

/**
 * What an advisor applicant sees instead of the Faculty Portal until their
 * application is approved: the wizard while it is theirs to edit, and a
 * read-only panel while it is with the review team or after a decision went
 * against them.
 *
 * The page it is drawn on — the sticky bar with the account menu, and the
 * portal-coloured viewport under it — is `OnboardingScreenFrame`, shared with
 * the other two applications. Every state here goes through it, this
 * application's own failure to load included, because that bar is the only
 * navigation the screen has. The loaders on the way here are `tone="portal"`:
 * the cobalt tone reserves 5rem for a site navbar that portal routes do not
 * render.
 *
 * **It also hosts two side rooms.** Profile & settings and Messages used to be
 * let past the gate into the portal, which handed somebody who had not
 * finished their application the portal's whole frame — a rail, a top bar and
 * an unlocked dashboard tab. The gate catches those two URLs now and passes
 * the slug here as `sideRoom`, so the two stay reachable (the bar is the only
 * navigation this screen has) without leading out of the application.
 */
export default function AdvisorOnboardingScreen({ sideRoom = null }) {
  // The portal's own URLs: the account menu routes to them exactly as it
  // does from inside the portal, and the gate is what decides whether they
  // open here or there.
  const profileHref = portalHref(AUTH_ROLES.FACULTY, "profile");
  const messagesHref = portalHref(AUTH_ROLES.FACULTY, "messages");
  const applicationHref = ROUTES.TEACHER_PORTAL;
  const { data, isLoading, isError, error, refetch } = useQuery({
    queryKey: ADVISOR_APPLICATION_QUERY_KEY,
    queryFn: async () => (await getMyAdvisorApplication())?.data,
  });

  // `roleLabel` is spelled out rather than read off the account: an advisor is
  // a TEACHER account carrying `is_advisor`, and the flag is granted only at
  // approval — so the account's own role reads "Teacher" right through the one
  // screen that is wholly about advising.
  const frame = (children) => (
    <OnboardingScreenFrame
      id="advisor-onboarding-view"
      icon={Handshake}
      title="Advisory council onboarding"
      roleLabel="Advisor"
      profileHref={profileHref}
      messagesHref={messagesHref}
    >
      {children}
    </OnboardingScreenFrame>
  );

  // Ahead of the query's own states deliberately: neither side room is built
  // from the application, so a failed load of it must not be what shuts an
  // applicant out of their own account details or their messages.
  if (sideRoom) {
    return frame(
      <OnboardingSideRoom backHref={applicationHref}>
        {sideRoom === "messages" ? <MessagesScreen /> : <ProfileForm />}
      </OnboardingSideRoom>,
    );
  }

  if (isLoading) {
    return <Loader tone="portal" label="Loading your application..." />;
  }

  if (isError || !data) {
    return frame(
      <div className="mx-auto max-w-xl rounded-cn-p border border-cn-p-line bg-cn-p-card p-8 text-center">
        <p className="mb-5 text-sm font-light text-cn-p-ink-2">
          {getApiErrorMessage(error, "Unable to load your application.")}
        </p>
        <button
          type="button"
          onClick={() => refetch()}
          className="inline-flex items-center gap-2 rounded-cn-p-sm bg-cn-p-accent px-5 py-3 text-sm font-semibold text-white transition hover:bg-cn-p-accent-hover"
        >
          <RefreshCw className="h-3.5 w-3.5" />
          Try again
        </button>
      </div>,
    );
  }

  const isEditable = EDITABLE_STATUSES.includes(data.status);

  return frame(
    isEditable ? (
      <div className="space-y-6">
        {data.status === APPLICATION_STATUS.CHANGES_REQUESTED && (
          <ReviewNotesBanner application={data} />
        )}
        <AdvisorOnboardingWizard application={data} queryKey={ADVISOR_APPLICATION_QUERY_KEY} />
      </div>
    ) : (
      <AdvisorApplicationStatusPanel application={data} />
    ),
  );
}

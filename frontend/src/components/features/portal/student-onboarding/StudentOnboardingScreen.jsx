"use client";

import { useQuery } from "@tanstack/react-query";
import { useRouter } from "next/navigation";
import { GraduationCap, RefreshCw } from "lucide-react";
import { getMyStudentApplication } from "@/services/studentOnboardingService";
import { getApiErrorMessage } from "@/lib/apiErrors";
import { ROUTES } from "@/constants/routes";
import {
  APPLICATION_STATUS,
  EDITABLE_STATUSES,
} from "@/constants/studentOnboarding";
import AccountMenu from "@/components/ui/AccountMenu";
import Loader from "@/components/ui/Loader";
import ReviewNotesBanner from "@/components/features/teachers/onboarding/ReviewNotesBanner";
import StudentOnboardingWizard from "./StudentOnboardingWizard";
import StudentApplicationStatusPanel from "./StudentApplicationStatusPanel";
import { STUDENT_APPLICATION_QUERY_KEY } from "./queryKeys";

/**
 * What a student applicant sees instead of their portal until their
 * application is decided: the wizard while it is theirs to edit, and a
 * read-only panel while it is with the review team or after a decision went
 * against them.
 *
 * It paints `bg-cn-p-page` over the **whole viewport**, exactly as
 * `PortalShell` does, because this screen replaces the portal rather than
 * sitting inside it. Without that the `SiteShell` wrapper underneath shows
 * through — and its porcelain gradient is a different design system, which
 * reads as a stray band of colour wherever this screen is shorter than the
 * window. The loaders on the way here are `tone="portal"` for the same
 * reason: the cobalt tone reserves 5rem for a site navbar that portal routes
 * do not render.
 */
export default function StudentOnboardingScreen() {
  const router = useRouter();
  const { data, isLoading, isError, error, refetch } = useQuery({
    queryKey: STUDENT_APPLICATION_QUERY_KEY,
    queryFn: async () => (await getMyStudentApplication())?.data,
  });

  if (isLoading) {
    return <Loader tone="portal" label="Loading your application..." />;
  }

  if (isError || !data) {
    return (
      <div className="min-h-screen bg-cn-p-page px-4 py-16 font-sans">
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
        </div>
      </div>
    );
  }

  const isEditable = EDITABLE_STATUSES.includes(data.status);

  return (
    <div id="student-onboarding-view" className="min-h-screen bg-cn-p-page font-sans">
      {/* Without this bar the application screen is a room with no door: it
          replaces the portal, so this is the only place an applicant part-way
          through can reach their profile, their messages or sign out. The
          title itself lives on the wizard's rail, where the design puts it. */}
      <header className="border-b border-cn-p-line bg-cn-p-card">
        <div className="mx-auto flex max-w-[1360px] items-center justify-between gap-4 px-4 py-3.5 sm:px-6 min-[60rem]:px-14">
          <div className="flex min-w-0 items-center gap-3">
            <span className="grid h-10 w-10 flex-none place-items-center rounded-cn-p-sm bg-cn-p-soft text-cn-p-soft-ink">
              <GraduationCap className="h-5 w-5" />
            </span>
            <div className="min-w-0">
              <span className="block text-[11px] font-semibold tracking-[0.1em] text-cn-p-ink-2">
                COOL NERDZ
              </span>
              <b className="block truncate text-sm font-semibold text-cn-p-ink">
                Student application
              </b>
            </div>
          </div>

          <div className="relative z-40 flex flex-none items-center gap-3">
            <AccountMenu
              onProfile={() => router.push(ROUTES.PROFILE)}
              onMessages={() => router.push(ROUTES.MESSAGES)}
              size="lg"
            />
          </div>
        </div>
      </header>

      <main className="mx-auto max-w-[1360px] px-4 py-8 sm:px-6 sm:py-10 min-[60rem]:px-14">
        {isEditable ? (
          <div className="space-y-6">
            {data.status === APPLICATION_STATUS.CHANGES_REQUESTED && (
              <ReviewNotesBanner application={data} />
            )}
            <StudentOnboardingWizard
              application={data}
              queryKey={STUDENT_APPLICATION_QUERY_KEY}
            />
          </div>
        ) : (
          <StudentApplicationStatusPanel application={data} />
        )}
      </main>
    </div>
  );
}

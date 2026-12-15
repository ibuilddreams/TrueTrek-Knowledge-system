"use client";

import { useEffect, Suspense } from "react";
import { useRouter, useSearchParams } from "next/navigation";
import {
  Lock,
  TrendingUp,
  Users,
  BookOpenCheck,
  FileWarning,
  LineChart,
  MessageCircleQuestion,
  Scale,
  ShieldAlert,
  UserRound,
  Video,
} from "lucide-react";
import { useAuth } from "@/hooks/useAuth";
import { useTeacherApprovalState } from "@/hooks/useTeacherApprovalState";
import { useAdvisorApprovalState } from "@/hooks/useAdvisorApprovalState";
import { useTeacherEnrolledStudents } from "@/hooks/useTeacherEnrolledStudents";
import { AUTH_ROLES } from "@/constants/auth";
import { ROUTES } from "@/constants/routes";
import { APPLICATION_STATUS } from "@/constants/advisorOnboarding";
import Loader from "@/components/ui/Loader";
import TabTransition from "@/components/ui/TabTransition";
import PortalShell from "@/components/features/portal/shell/PortalShell";
import {
  DEFAULT_PORTAL_SLUG,
  isValidPortalSlug,
  pendingApprovalLockedSlugs,
  portalHref,
} from "@/components/features/portal/shell/portalNav";
import WarRoomScreen from "@/components/features/warroom/WarRoomScreen";
import MessagesScreen from "@/components/features/messaging/MessagesScreen";
import ProfileForm from "@/components/features/profile/ProfileForm";
import TeacherApplicationBanner from "@/components/features/teachers/onboarding/TeacherApplicationBanner";
import AdvisorApplicationBanner from "@/components/features/teachers/advisor-onboarding/AdvisorApplicationBanner";
import LockedUntilApprovedPanel from "@/components/features/teachers/onboarding/LockedUntilApprovedPanel";
import DashboardTab from "./tabs/DashboardTab";
import MyCoursesTab from "./tabs/MyCoursesTab";
import EnrollmentScoresTab from "./tabs/EnrollmentScoresTab";
import ProgressTab from "./tabs/ProgressTab";
import InstructionalManualsTab from "./tabs/InstructionalManualsTab";
import CurriculumDocumentsTab from "./tabs/CurriculumDocumentsTab";
import RequestsTab from "./tabs/RequestsTab";
import StudentConcernsTab from "./tabs/StudentConcernsTab";
import InstructorProfileTab from "./tabs/InstructorProfileTab";
import AdvisorQuestionsTab from "./tabs/AdvisorQuestionsTab";
import AdvisorApplicationTab from "@/components/features/teachers/advisor-onboarding/AdvisorApplicationTab";
import LiveClassesTab from "./tabs/LiveClassesTab";


function TeacherPortalContent({ slug = DEFAULT_PORTAL_SLUG }) {
  const router = useRouter();
  const searchParams = useSearchParams();
  const {
    items: students,
    total: studentsTotal,
    loadEnrolledStudents,
  } = useTeacherEnrolledStudents();

  const { isAuthenticated, role, user, grantAdvisorAccess } = useAuth();
  const isFacultyLoggedIn = isAuthenticated && role === AUTH_ROLES.FACULTY;

  // Somebody who applied and is still with the review team gets the portal,
  // not a holding page — but every screen in it needs a course, a roster or a
  // class that an unapproved account has none of, and the server refuses to
  // create the first of those anyway. So the rail shows them locked and this
  // is what stands in for one reached by URL. An approved teacher or advisor,
  // one an admin created, and a status we could not read all lock nothing.
  //
  // **Either application can be the one that is waiting**, and an account
  // holds at most one of them — the public form offers Teacher and Advisor,
  // and an advisor is a TEACHER-role account, so both arrive here. The two
  // hooks share their queries by key with the gates above, so this costs no
  // extra request.
  const { isAwaitingApproval: isAwaitingTeacherApproval } = useTeacherApprovalState();
  const {
    isAwaitingApproval: isAwaitingAdvisorApproval,
    isAdvisor: isAdvisorOnServer,
    canOpenApplication: canApplyAsAdvisor,
    status: advisorApplicationStatus,
  } = useAdvisorApprovalState();
  const isAwaitingApproval =
    isAwaitingTeacherApproval || isAwaitingAdvisorApproval;

  // An approved advisor application is what grants `is_advisor` on the server
  // (`advisor_onboarding.services.apply_to_profiles`) — but this session's
  // copy of that flag was captured at sign-in, and the rail filters the
  // advisor tab on it. Without this an approved applicant watches the banner
  // clear on the minute's poll while the screen it unlocks stays missing
  // until they sign out and back in.
  //
  // It reads the server's own copy of the flag rather than inferring approval
  // from the application's status, because the two kinds of application grant
  // it at different moments to different people — a teacher who applied from
  // inside this portal is never "required_onboarding" at all — and because
  // the flag is the thing the rail actually filters on. A no-op once the
  // session already carries it.
  useEffect(() => {
    if (isAdvisorOnServer) grantAdvisorAccess();
  }, [isAdvisorOnServer, grantAdvisorAccess]);

  // What the rail and the route validator judge capability-gated slugs
  // against. `isAdvisor` rides in the session cookie and is there on the first
  // render; `canApplyAsAdvisor` is the answer to a query and arrives a moment
  // later, which is why `advisor-application` is also a hidden slug — see
  // `portalNav.js`, where both halves of that are documented.
  const portalUser = {
    name: user?.name,
    isAdvisor: Boolean(user?.isAdvisor),
    canApplyAsAdvisor,
  };

  // `portalUser` is passed so a capability-gated slug reached by URL by a
  // teacher who does not hold it resolves to the dashboard rather than
  // rendering an empty tab.
  const activeTab = isValidPortalSlug(AUTH_ROLES.FACULTY, slug, portalUser)
    ? slug
    : DEFAULT_PORTAL_SLUG;

  const lockedSlugs = isAwaitingApproval
    ? pendingApprovalLockedSlugs(AUTH_ROLES.FACULTY, portalUser)
    : [];
  const isTabLocked = lockedSlugs.includes(activeTab);

  useEffect(() => {
    if (isFacultyLoggedIn) {
      loadEnrolledStudents();
    }
  }, [isFacultyLoggedIn, loadEnrolledStudents]);

  // Back-compatibility with the portal's previous `?tab=` URLs — a bookmark
  // or an old link lands on the matching route rather than the dashboard.
  useEffect(() => {
    const legacyTab = searchParams.get("tab");
    if (!legacyTab) return;
    const params = new URLSearchParams(searchParams.toString());
    params.delete("tab");
    const target = isValidPortalSlug(AUTH_ROLES.FACULTY, legacyTab, portalUser)
      ? legacyTab
      : DEFAULT_PORTAL_SLUG;
    const query = params.toString();
    const target_href = portalHref(AUTH_ROLES.FACULTY, target);
    router.replace(query ? `${target_href}?${query}` : target_href, { scroll: false });
  }, [router, searchParams]);

  if (!isFacultyLoggedIn) {
    return (
      <div className="min-h-[70vh] flex items-center justify-center px-6">
        <div className="w-full max-w-md bg-cn-p-card border border-cn-p-line rounded-2xl p-8 text-center relative overflow-hidden">
          <div className="w-12 h-12 mx-auto mb-4 rounded-xl bg-cn-p-soft border border-cn-p-soft text-cn-p-soft-ink flex items-center justify-center">
            <Lock className="w-6 h-6" />
          </div>
          <h2 className="text-2xl font-bold text-cn-p-ink mb-1.5">
            Faculty access required
          </h2>
          <p className="text-sm text-cn-p-ink-2 font-light mb-6">
            Sign in with a teacher account to open the Faculty Suite.
          </p>
          <button
            type="button"
            onClick={() => router.push(ROUTES.LOGIN)}
            className="w-full py-3.5 bg-cn-p-accent hover:bg-cn-p-accent-hover text-white font-bold text-sm rounded-xl transition"
          >
            Go to sign in
          </button>
        </div>
      </div>
    );
  }

  return (
    <PortalShell
      role={AUTH_ROLES.FACULTY}
      activeSlug={activeTab}
      // The capability flags travel with the name because the sidebar filters
      // its own items on them (`portalNavGroups`) — without `isAdvisor` the
      // advisor entry is hidden from the advisors themselves, and without
      // `canApplyAsAdvisor` nobody is ever offered the application.
      user={portalUser}
      today={new Date()}
      badges={{
        students: studentsTotal || students.length || null,
        // The one state where the application is back with them and they may
        // not have noticed. Null everywhere else, including while it is with
        // the review team, because nothing is waiting on them there.
        advisorApplication:
          advisorApplicationStatus === APPLICATION_STATUS.CHANGES_REQUESTED
            ? 1
            : null,
      }}
      lockedSlugs={lockedSlugs}
      lockedHint="Locked until an admin approves your application"
    >
      {/* Each renders nothing unless this account holds that application and
          is waiting on it, so at most one of the two is ever on screen.
          Somebody who applied and is waiting gets the portal now rather than
          a read-only holding page, so this is what says where the review has
          got to and why the rest of it is still closed. */}
      <TeacherApplicationBanner />
      <AdvisorApplicationBanner />

      <TabTransition activeKey={activeTab}>
        {isTabLocked ? (
          <LockedUntilApprovedPanel slug={activeTab} />
        ) : (
          <>
            {activeTab === "dashboard" && <DashboardTab students={students} />}
            {activeTab === "courses" && <MyCoursesTab />}
            {activeTab === "students" && <EnrollmentScoresTab />}
            {activeTab === "classes" && <LiveClassesTab />}
            {activeTab === "warroom" && (
              <WarRoomScreen showExampleConversation />
            )}
            {activeTab === "messages" && <MessagesScreen />}
            {activeTab === "advisor" && user?.isAdvisor && <AdvisorQuestionsTab />}
            {activeTab === "advisor-application" && <AdvisorApplicationTab />}
            {activeTab === "progress" && <ProgressTab />}
            {activeTab === "manuals" && <InstructionalManualsTab />}
            {activeTab === "documents" && <CurriculumDocumentsTab />}
            {activeTab === "public-profile" && <InstructorProfileTab />}
            {activeTab === "profile" && <ProfileForm />}
            {activeTab === "requests" && <RequestsTab />}
            {activeTab === "concerns" && <StudentConcernsTab />}
          </>
        )}
      </TabTransition>
    </PortalShell>
  );
}

export default function TeacherPortal({ slug }) {
  return (
    <Suspense fallback={<Loader tone="portal" label="Loading teacher portal..." />}>
      <TeacherPortalContent slug={slug} />
    </Suspense>
  );
}

"use client";

import { useCallback, useEffect, useState, Suspense } from "react";
import { useQuery, useQueryClient } from "@tanstack/react-query";
import { usePathname, useRouter, useSearchParams } from "next/navigation";
import { Lock } from "lucide-react";
import { usePortalSession } from "@/hooks/usePortalSession";
import { useStudentProfile } from "@/hooks/useStudentProfile";
import { useNeedsOnboarding } from "@/hooks/useNeedsOnboarding";
import { useStudentApprovalState } from "@/hooks/useStudentApprovalState";
import { useDailyDrillToday } from "@/hooks/student/useDailyDrillToday";
import { AUTH_ROLES } from "@/constants/auth";
import { ROUTES } from "@/constants/routes";
import { getPublicCourseBySlug } from "@/services/coursesService";
import { purchaseCourses } from "@/services/enrollmentsService";
import { getMyMarketing } from "@/services/marketingService";
import { getApiErrorMessage } from "@/lib/apiErrors";
import { toastError, toastSuccess } from "@/lib/toast";
import Loader from "@/components/ui/Loader";
import PortalShell from "./shell/PortalShell";
import { StreakChip } from "./shell/PortalTopbar";
import {
  DEFAULT_PORTAL_SLUG,
  isValidPortalSlug,
  pendingApprovalLockedSlugs,
  portalHref,
} from "./shell/portalNav";
import { PORTAL_LOADING_LABEL } from "./portalConstants";
import PortalToast from "./PortalToast";
import BuyCourseModal from "./BuyCourseModal";
import StudentDashboard from "./dashboard/StudentDashboard";
import CoursesTab from "./tabs/CoursesTab";
import AssignmentsTab from "./tabs/AssignmentsTab";
import QuizzesTab from "./tabs/QuizzesTab";
import CertificatesTab from "./tabs/CertificatesTab";
import DailyActivityTab from "./tabs/DailyActivityTab";
import WargamerTab from "./tabs/WargamerTab";
import LiveClassesTab from "./tabs/LiveClassesTab";
import BrandValidatorTab from "./tabs/BrandValidatorTab";
import WarRoomLiveTab from "./tabs/WarRoomLiveTab";
import RewardsTab from "./tabs/RewardsTab";
import StreakTab from "./tabs/StreakTab";
import AskAdvisorTab from "./tabs/AskAdvisorTab";
import MessagesScreen from "@/components/features/messaging/MessagesScreen";
import ProfileForm from "@/components/features/profile/ProfileForm";
import StudentApplicationBanner from "./student-onboarding/StudentApplicationBanner";
import AwaitingApprovalDashboard from "./student-onboarding/AwaitingApprovalDashboard";
import LockedUntilApprovedPanel from "@/components/features/teachers/onboarding/LockedUntilApprovedPanel";

function StudentPortalContent({ slug = DEFAULT_PORTAL_SLUG }) {
  const router = useRouter();
  const pathname = usePathname();
  const searchParams = useSearchParams();

  const session = usePortalSession();
  const {
    isLoggedIn,
    streakDays,
    setStreakDays,
    setStreakDetail,
    setAggregateScore,
    setPoints,
  } = session;

  const { displayName } = useStudentProfile(isLoggedIn);
  const [lastNotification, setLastNotification] = useState(null);

  // A student with no purchased/assigned pathway yet hasn't finished
  // onboarding — send them back into it instead of showing an empty
  // dashboard, whether they landed here via login or a direct/bookmarked URL.
  const { isChecking: isCheckingOnboarding, needsOnboarding } = useNeedsOnboarding(isLoggedIn);

  // Somebody who applied and is still with the review team gets the portal,
  // not a holding page — but nothing inside it is theirs yet, and the server
  // refuses the one thing that would make it so
  // (`student_onboarding.permissions.IsApprovedStudent` on the course
  // purchase and the pathway checkout). So the rail shows the rest locked and
  // `LockedUntilApprovedPanel` stands in for one reached by URL. An approved
  // student, one an admin created or invited, and a status we could not read
  // all lock nothing.
  //
  // The hook shares its query by key with the gate above and the banner
  // below, so this costs no extra request.
  const {
    isAwaitingApproval,
    isLoading: isCheckingApproval,
  } = useStudentApprovalState();

  // **The questionnaire waits on the application, never the other way round.**
  // It ends in a checkout an unapproved account would be refused at, so
  // bouncing a submitted applicant into it would walk them up to a payment
  // screen and turn them away — and would hide the banner that is the only
  // thing telling them where their review has got to. Approval is what lets
  // this fire, which is also the order the two were designed in: apply, then
  // pick a pathway.
  const shouldPickAPathway =
    needsOnboarding && !isCheckingApproval && !isAwaitingApproval;

  useEffect(() => {
    if (shouldPickAPathway) router.replace(ROUTES.ONBOARDING);
  }, [shouldPickAPathway, router]);

  // Fetched once here (regardless of which screen is open) so the header's
  // streak chip reflects real data as soon as the portal loads.
  const { data: drillData } = useDailyDrillToday({ enabled: isLoggedIn });
  const drillStats = drillData?.stats;

  useEffect(() => {
    if (!drillStats) return;
    setPoints(drillStats.points);
    setStreakDays(drillStats.streak);
    setStreakDetail(drillStats.streak_detail || null);
    setAggregateScore(drillStats.aggregate_score);
    // The setters' identities change with the values they set (see
    // usePortalSession) — depending on the raw stat values here, not the
    // setters, avoids re-firing this effect forever.
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [drillStats?.points, drillStats?.streak, drillStats?.streak_detail, drillStats?.aggregate_score]);

  const activeSlug = isValidPortalSlug(AUTH_ROLES.STUDENT, slug)
    ? slug
    : DEFAULT_PORTAL_SLUG;

  const lockedSlugs = isAwaitingApproval
    ? pendingApprovalLockedSlugs(AUTH_ROLES.STUDENT)
    : [];
  const isTabLocked = lockedSlugs.includes(activeSlug);

  const goToSlug = useCallback(
    (nextSlug) => {
      window.scrollTo({ top: 0, left: 0, behavior: "instant" });
      // Detail views (course/assignment/quiz) live in the query string, so
      // moving to another screen drops them: coming back should start at
      // that screen's list rather than whatever was last opened.
      router.push(portalHref(AUTH_ROLES.STUDENT, nextSlug));
    },
    [router],
  );

  // Back-compatibility with the portal's previous `?tab=` URLs — anything
  // still linking that way (a bookmark, an old email) lands on the matching
  // route instead of silently showing the dashboard.
  useEffect(() => {
    const legacyTab = searchParams.get("tab");
    if (!legacyTab) return;
    const params = new URLSearchParams(searchParams.toString());
    params.delete("tab");
    const target = isValidPortalSlug(AUTH_ROLES.STUDENT, legacyTab)
      ? legacyTab
      : DEFAULT_PORTAL_SLUG;
    const query = params.toString();
    const href = portalHref(AUTH_ROLES.STUDENT, target);
    router.replace(query ? `${href}?${query}` : href, { scroll: false });
  }, [router, searchParams]);

  // `drill`, `quests` and `warroom` were each their own screen before the
  // three were folded into "Daily activity". They stay valid slugs so an old
  // bookmark or link still works, and land on the matching tab rather than
  // on a dead route or a silent dashboard.
  useEffect(() => {
    const MERGED = { drill: "", quests: "/quests", warroom: "/warroom" };
    const tail = MERGED[activeSlug];
    if (tail === undefined) return;
    const query = searchParams.toString();
    const href = `${portalHref(AUTH_ROLES.STUDENT, "daily")}${tail}`;
    router.replace(query ? `${href}?${query}` : href, { scroll: false });
  }, [activeSlug, router, searchParams]);

  useEffect(() => {
    if (!lastNotification) return undefined;
    const timer = setTimeout(() => setLastNotification(null), 5000);
    return () => clearTimeout(timer);
  }, [lastNotification]);

  // "Enroll now" on a store card sends a signed-in student here with
  // `?buy=<slug>`, and the course is fetched by that slug so the modal can
  // name it and price it.
  const queryClient = useQueryClient();
  const buySlug = searchParams.get("buy");
  const [isBuying, setIsBuying] = useState(false);

  const marketingQuery = useQuery({
    queryKey: ["my-marketing"],
    queryFn: async () => (await getMyMarketing())?.data || null,
    enabled: Boolean(buySlug),
  });

  const buyCourseQuery = useQuery({
    queryKey: ["public-course-detail", buySlug],
    queryFn: async () => (await getPublicCourseBySlug(buySlug)).data,
    enabled: Boolean(buySlug),
  });

  const closeBuyModal = useCallback(() => {
    const params = new URLSearchParams(searchParams.toString());
    params.delete("buy");
    const query = params.toString();
    router.replace(query ? `${pathname}?${query}` : pathname, { scroll: false });
  }, [pathname, router, searchParams]);

  const confirmPurchase = useCallback(
    async (course, referralCode) => {
      setIsBuying(true);
      try {
        const response = await purchaseCourses(course.id, referralCode);
        const result = response?.data || {};
        if (result.already_enrolled?.length) {
          toastSuccess(`You already have ${course.title}. It's in My courses.`);
        } else {
          toastSuccess(`${course.title} is yours — it's in My courses.`);
        }
        // The purchase changes what the portal shows, so every list that
        // counts or names enrolled courses has to be re-read.
        await queryClient.invalidateQueries();
        closeBuyModal();
      } catch (error) {
        toastError(
          getApiErrorMessage(error, "That purchase could not be completed."),
        );
      } finally {
        setIsBuying(false);
      }
    },
    [closeBuyModal, queryClient],
  );

  if (!isLoggedIn) {
    return (
      <div className="flex min-h-[70vh] items-center justify-center px-6 py-16">
        <div className="w-full max-w-md rounded-cn-lg border border-cn-p-line bg-white p-8 text-center shadow-cn-3">
          <div className="mx-auto mb-4 grid h-12 w-12 place-items-center rounded-xl bg-cn-p-soft text-cn-p-accent">
            <Lock className="h-6 w-6" />
          </div>
          <h2 className="mb-1.5 text-cn-2xl leading-[1.04] font-extrabold tracking-[-0.02em] text-cn-p-ink">
            Student access required
          </h2>
          <p className="mb-6 text-sm text-cn-p-ink-2">
            Sign in with a student account to open your courses, drills and
            progress.
          </p>
          <button
            type="button"
            onClick={() => router.push(ROUTES.LOGIN)}
            className="inline-flex h-[50px] w-full items-center justify-center rounded-cn-sm bg-cn-p-accent px-6 text-cn-base font-semibold text-white transition-colors duration-150 hover:bg-cn-p-accent-hover"
          >
            Go to sign in
          </button>
        </div>
      </div>
    );
  }

  // `needsOnboarding && isCheckingApproval` is the window where the two
  // checks disagree: the pathway check has come back saying "no pathway yet"
  // while the application check is still in flight. Rendering the portal
  // through it would flash a dashboard at somebody who is about to be
  // redirected into the questionnaire.
  if (
    isCheckingOnboarding ||
    (needsOnboarding && isCheckingApproval) ||
    shouldPickAPathway
  ) {
    return <Loader tone="portal" label={PORTAL_LOADING_LABEL} />;
  }

  return (
    <PortalShell
      role={AUTH_ROLES.STUDENT}
      activeSlug={activeSlug}
      user={{ name: displayName }}
      today={new Date()}
      chip={<StreakChip days={streakDays} onClick={() => goToSlug("streak")} />}
      lockedSlugs={lockedSlugs}
      lockedHint="Locked until an admin approves your application"
    >
      <PortalToast
        notification={lastNotification}
        onDismiss={() => setLastNotification(null)}
      />

      {/* Renders nothing unless this account holds an application and is
          waiting on it. Somebody who applied and is waiting gets the portal
          now rather than a read-only holding page, so this is what says where
          the review has got to and why the rest of it is still closed. */}
      <StudentApplicationBanner />

      {isTabLocked && (
        <LockedUntilApprovedPanel slug={activeSlug} role={AUTH_ROLES.STUDENT} />
      )}

      {!isTabLocked && (
        <>
        {/* The real dashboard is built entirely from courses, assignments and
            streaks an unapproved account has none of, and its headings read as
            things the student is behind on. See `AwaitingApprovalDashboard`. */}
        {activeSlug === "dashboard" &&
          (isAwaitingApproval ? (
            <AwaitingApprovalDashboard />
          ) : (
            <StudentDashboard onNavigate={goToSlug} />
          ))}
        {activeSlug === "courses" && <CoursesTab />}
        {activeSlug === "assignments" && <AssignmentsTab />}
        {activeSlug === "quizzes" && <QuizzesTab />}
        {activeSlug === "certificates" && <CertificatesTab studentName={displayName} />}
        {activeSlug === "live-classes" && <LiveClassesTab />}
        {activeSlug === "daily" && (
          <DailyActivityTab
            onNotify={setLastNotification}
            onOpenRewards={() => goToSlug("rewards")}
          />
        )}
        {activeSlug === "wargamer" && <WargamerTab />}
        {activeSlug === "brand-validator" && <BrandValidatorTab />}
        {activeSlug === "warroom-live" && <WarRoomLiveTab />}
        {activeSlug === "rewards" && <RewardsTab />}
        {activeSlug === "advisor" && <AskAdvisorTab />}
        {activeSlug === "messages" && <MessagesScreen />}
        {activeSlug === "profile" && <ProfileForm />}
        {activeSlug === "streak" && (
          <StreakTab onBack={() => goToSlug(DEFAULT_PORTAL_SLUG)} />
        )}
        </>
      )}

      <BuyCourseModal
        isOpen={Boolean(buySlug) && Boolean(buyCourseQuery.data)}
        course={buyCourseQuery.data}
        isSubmitting={isBuying}
        onClose={closeBuyModal}
        onConfirm={confirmPurchase}
        referralPassAvailable={Boolean(marketingQuery.data?.referral_pass_available)}
        referralPassAmount={marketingQuery.data?.referral_pass_amount || "20"}
      />
    </PortalShell>
  );
}

export default function StudentPortal({ slug }) {
  return (
    <Suspense fallback={<Loader tone="portal" label={PORTAL_LOADING_LABEL} />}>
      <StudentPortalContent slug={slug} />
    </Suspense>
  );
}

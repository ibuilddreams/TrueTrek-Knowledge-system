import {
  Award,
  BookMarked,
  BookOpen,
  Briefcase,
  CalendarCheck,
  Check,
  CreditCard,
  CircleHelp,
  ClipboardList,
  Coins,
  Flag,
  Folder,
  Gift,
  Handshake,
  GraduationCap,
  Headphones,
  Inbox,
  Layers,
  LayoutDashboard,
  List,
  Mail,
  MessageCircle,
  MessageCircleQuestion,
  Package,
  Receipt,
  Route,
  ShieldCheck,
  ShoppingCart,
  Star,
  Tag,
  Target,
  TrendingUp,
  UserRound,
  Users,
  Video,
  Zap,
} from "lucide-react";
import { AUTH_ROLES } from "@/constants/auth";
import { ROUTES } from "@/constants/routes";

/**
 * The signed-in portal's navigation, for all three roles.
 *
 * Every entry is a real route (`/studentportal/courses`), not a tab in a
 * query string — the sidebar is a set of links, the browser's back button
 * works, and a page can be bookmarked or shared. The slug is also the id the
 * portal screens already use to pick a panel, so this file is the only place
 * the two have to agree.
 *
 * Groups and their order follow the design's own sidebar. Two deliberate
 * departures, both noted where they occur: the student has no "Favourites"
 * (the wishlist feature was removed), and the design's single "Daily
 * activity" entry is kept as the three screens this app actually has.
 */

/** The route each role's portal is rooted at. */
export const PORTAL_ROOT = {
  [AUTH_ROLES.STUDENT]: ROUTES.STUDENT_PORTAL,
  [AUTH_ROLES.FACULTY]: ROUTES.TEACHER_PORTAL,
  [AUTH_ROLES.ADMIN]: ROUTES.ADMIN_PORTAL,
};

/**
 * `badge` names a counter the shell resolves at render time (see
 * `PortalShell`'s `badges` prop) rather than a number baked in here, so this
 * stays a static config that any screen can import without pulling data in.
 */
const STUDENT_NAV = [
  {
    heading: "Learn",
    items: [
      { slug: "dashboard", label: "Dashboard", icon: LayoutDashboard, title: "Dashboard" },
      { slug: "courses", label: "My courses", icon: BookOpen, title: "My courses" },
      { slug: "assignments", label: "Assignments", icon: ClipboardList, title: "Assignments", badge: "assignments" },
      { slug: "quizzes", label: "Quizzes", icon: CircleHelp, title: "Quizzes", badge: "quizzes" },
      { slug: "certificates", label: "Certificates", icon: Award, title: "Certificates" },
      { slug: "live-classes", label: "Live classes", icon: Video, title: "Live classes", badge: "live" },
    ],
  },
  {
    // "Daily activity" is one entry holding three tabs — the drill, the
    // quests and the pathway/course chat rooms — exactly as the design's sidebar has
    // it. Each tab is still a real URL (`/studentportal/daily/quests`), so
    // nothing became unlinkable by being folded in here, and the three slugs
    // this replaced still resolve (see HIDDEN_PORTAL_SLUGS).
    heading: "Practice",
    items: [
      { slug: "daily", label: "Daily activity", icon: CalendarCheck, title: "Daily activity" },
      { slug: "wargamer", label: "Tactical wargamer", icon: Target, title: "Tactical wargamer" },
      {
        slug: "brand-validator",
        label: "Brand validator",
        icon: ShieldCheck,
        title: "Brand validator",
        badge: "brandValidator",
      },
      {
        slug: "warroom-live",
        label: "War room live",
        icon: Headphones,
        title: "War room live",
        badge: "warroomLive",
      },
    ],
  },
  {
    heading: "You",
    items: [
      { slug: "rewards", label: "Rewards", icon: Gift, title: "Rewards" },
      // What they have bought and where it has got to. Under "You" rather
      // than "Learn", because a store order is not a course and the question
      // it answers is about an account, not a syllabus.
      {
        slug: "purchases",
        label: "Purchases",
        icon: Receipt,
        title: "Purchases",
      },
      {
        slug: "advisor",
        label: "Ask an advisor",
        icon: MessageCircle,
        title: "Ask an advisor",
        badge: "advisor",
      },
      { slug: "messages", label: "Messages", icon: Mail, title: "Messages", badge: "messages" },
    ],
  },
];

const TEACHER_NAV = [
  {
    heading: "Teach",
    items: [
      { slug: "dashboard", label: "Dashboard", icon: LayoutDashboard, title: "Dashboard" },
      { slug: "manuals", label: "Instructional manuals", icon: List, title: "Instructional manuals" },
      { slug: "courses", label: "My courses", icon: BookOpen, title: "My courses" },
      { slug: "students", label: "Students & scores", icon: Users, title: "Students & scores" },
      { slug: "progress", label: "Progress", icon: TrendingUp, title: "Progress" },
    ],
  },
  {
    heading: "Engage",
    items: [
      {
        slug: "classes",
        label: "Live classes",
        icon: Video,
        title: "Live classes",
        badge: "classes",
      },
      { slug: "warroom", label: "War room", icon: MessageCircle, title: "War room" },
      { slug: "messages", label: "Messages", icon: Mail, title: "Messages", badge: "messages" },
      // Only for a teacher an admin has flagged as an advisor. `requires` is
      // read by `portalNavGroups` / `isValidPortalSlug` below — before this,
      // every teacher saw the entry and a non-advisor who clicked it got an
      // empty frame, because `TeacherPortal` gated the screen but not the link.
      {
        slug: "advisor",
        label: "Ask an advisor",
        icon: MessageCircleQuestion,
        title: "Ask an advisor",
        requires: "advisor",
        badge: "advisor",
      },
      // The other side of that entry: how a teacher who is *not* an advisor
      // asks to become one. The two are mutually exclusive by construction —
      // `canApplyAsAdvisor` goes false the moment an application is approved
      // and `isAdvisor` goes true — so the rail shows exactly one of them,
      // and a teacher with no interest in advising sees neither.
      //
      // The slug is also listed in HIDDEN_PORTAL_SLUGS, which is what keeps
      // it reachable by URL while this capability is still being fetched:
      // unlike `isAdvisor`, which rides in the session cookie, it is the
      // answer to a query, and a route judged before that lands would bounce
      // an applicant off their own application on every cold load.
      {
        slug: "advisor-application",
        label: "Advisor application",
        icon: Handshake,
        title: "Advisor application",
        requires: "advisor-application",
        // Only ever 1, and only when the application is back with them after
        // a reviewer asked for changes — the rail is otherwise the whole of
        // the reminder that an application is live, and a count beside a
        // thing nobody is waiting on reads as a queue.
        badge: "advisorApplication",
      },
      { slug: "concerns", label: "Student concerns", icon: Flag, title: "Student concerns" },
    ],
  },
  {
    heading: "Resources",
    items: [
      { slug: "documents", label: "Curriculum documents", icon: Folder, title: "Curriculum documents" },
      { slug: "requests", label: "Requests", icon: Inbox, title: "Requests" },
      // `public-profile`, not `profile`: the design reserves `profile` for the
      // account settings every role reaches from the account menu, and this is
      // the instructor page students read.
      { slug: "public-profile", label: "Public profile", icon: UserRound, title: "Public profile" },
    ],
  },
];

const ADMIN_NAV = [
  {
    heading: "Overview",
    items: [
      { slug: "dashboard", label: "Dashboard", icon: LayoutDashboard, title: "Dashboard" },
      // Directly under Dashboard — same place teachers keep Instructional
      // manuals — so a new admin sees orientation before the rest of the rail.
      {
        slug: "manuals",
        label: "Instructional manuals",
        icon: List,
        title: "Instructional manuals",
      },
    ],
  },
  {
    heading: "People",
    items: [
      { slug: "students", label: "Students", icon: GraduationCap, title: "Students" },
      // Who is asking to join, beside the roster of who already has. Its own
      // entry rather than a tab inside Students because it is a queue waiting
      // on an admin, which is what the badge says.
      {
        slug: "student-applications",
        label: "Student applications",
        icon: ClipboardList,
        badge: "studentApplications",
        title: "Student applications",
      },
      { slug: "teachers", label: "Teachers", icon: Users, title: "Teachers" },
      // The advisory council. Under People rather than Support because it is
      // a roster of staff, and deliberately **without** a badge: everything it
      // counts — unread website questions, meeting requests — is waiting on
      // the advisor, not on the admin reading this rail, and a number here
      // would read as a queue somebody has to clear.
      {
        slug: "advisors",
        label: "Advisors",
        icon: MessageCircleQuestion,
        title: "Advisors",
      },
      { slug: "teacher-applications", label: "Teacher applications", icon: Briefcase, badge: "teacherApplications", title: "Teacher applications" },
      // The advisory council's own queue, beside the teachers' and directly
      // under Advisors — the roster above it is who is already on the
      // council, this is who is asking to be. Its own entry rather than a tab
      // inside that screen because it is a queue waiting on an admin, which
      // is what the badge says.
      {
        slug: "advisor-applications",
        label: "Advisor applications",
        icon: Handshake,
        badge: "advisorApplications",
        title: "Advisor applications",
      },
      { slug: "invitations", label: "Invitations", icon: Mail, title: "Invitations" },
    ],
  },
  {
    heading: "Learning",
    items: [
      { slug: "courses", label: "Courses", icon: BookOpen, title: "Courses" },
      { slug: "enrollments", label: "Enrollments", icon: Layers, title: "Enrollments" },
      { slug: "progress", label: "Progress", icon: TrendingUp, title: "Progress" },
      { slug: "pathways", label: "Pathways", icon: Route, title: "Pathways" },
      { slug: "tiers", label: "Tiers", icon: Star, title: "Tiers" },
      { slug: "categories", label: "Categories", icon: Folder, title: "Categories" },
      { slug: "tags", label: "Tags", icon: Tag, title: "Tags" },
    ],
  },
  {
    heading: "Engagement",
    items: [
      { slug: "daily-drills", label: "Daily drills", icon: CalendarCheck, title: "Daily drills" },
      { slug: "quests", label: "Daily quests", icon: Check, title: "Daily quests" },
      { slug: "wargamer", label: "Tactical wargamer", icon: Target, title: "Tactical wargamer" },
      // Students whose media kit passed review and who asked us to put them
      // in front of businesses. Under Engagement rather than Support: it is a
      // queue of opportunities, not of problems.
      {
        slug: "brand-kits",
        label: "Sponsor introductions",
        icon: Handshake,
        title: "Sponsor introductions",
        badge: "brandKits",
      },
      {
        slug: "live-sessions",
        label: "War room live",
        icon: Headphones,
        title: "War room live",
        badge: "liveSessions",
      },
      { slug: "questionnaire", label: "Onboarding questions", icon: List, title: "Onboarding questions" },
    ],
  },
  {
    // Money. Its own group, above the Store's: a payment here may be for a
    // course, a pathway, a membership or a mug, so filing it under Store
    // would hide three quarters of it. The Store's Orders screen below is
    // about postage and dispatch; this one is about what was charged.
    heading: "Money",
    items: [
      { slug: "payments", label: "Payments", icon: CreditCard, title: "Payments" },
    ],
  },
  {
    // The public Store's merchandise, and what people have bought from it.
    // Its own group rather than a line under "Learning": nothing here is a
    // course, and the two are managed by different people.
    heading: "Store",
    items: [
      { slug: "products", label: "Products", icon: Package, title: "Store products" },
      { slug: "store-orders", label: "Orders", icon: ShoppingCart, title: "Store orders" },
    ],
  },
  {
    heading: "Rewards",
    items: [
      { slug: "rewards", label: "Rewards catalog", icon: Gift, title: "Rewards catalog" },
      { slug: "redemptions", label: "Redemptions", icon: Coins, title: "Redemptions" },
      { slug: "student-points", label: "Student points", icon: Zap, title: "Student points" },
    ],
  },
  {
    heading: "Support",
    items: [
      // Same DM inbox students and teachers use — students message admins
      // from their Messages tab; without this rail entry the admin had no
      // place to see those threads (only a hidden account-menu link).
      {
        slug: "messages",
        label: "Messages",
        icon: Mail,
        title: "Messages",
        badge: "messages",
      },
      { slug: "teacher-requests", label: "Teacher requests", icon: Inbox, title: "Teacher requests" },
      {
        slug: "student-concerns",
        label: "Student concerns",
        icon: Flag,
        title: "Student concerns",
        badge: "studentConcerns",
      },
      { slug: "testimonials", label: "Testimonials", icon: Star, title: "Testimonials" },
    ],
  },
  {
    // Last, and its own group rather than a line under Support: the queues
    // above wait on somebody, while this is a reference nobody has to clear.
    // (Instructional manuals live under Overview, under Dashboard.)
    heading: "Help",
    items: [
      {
        slug: "documentation",
        label: "Documentation",
        icon: BookMarked,
        title: "Documentation library",
      },
    ],
  },
];

export const PORTAL_NAV_BY_ROLE = {
  [AUTH_ROLES.STUDENT]: STUDENT_NAV,
  [AUTH_ROLES.FACULTY]: TEACHER_NAV,
  [AUTH_ROLES.ADMIN]: ADMIN_NAV,
};

/**
 * Whether this user satisfies an item's `requires`.
 *
 * `user` is optional throughout, and an absent user grants everything. That
 * keeps every existing caller — the student and admin portals, which gate
 * nothing — behaving exactly as before, so only the screens that pass a user
 * are affected.
 *
 * A `user` that *is* passed must carry the capability flags it will be judged
 * on. The portals hand the shell a trimmed display object, so a gated item
 * stays hidden — from the very people entitled to it — if the flag was not
 * included; `TeacherPortal` passes `isAdvisor` for exactly this reason.
 */
function meetsRequirement(requirement, user) {
  if (!requirement) return true;
  if (!user) return true;
  if (requirement === "advisor") return Boolean(user.isAdvisor);
  if (requirement === "advisor-application") {
    return Boolean(user.canApplyAsAdvisor);
  }
  return true;
}

/**
 * A role's sidebar groups, with anything this user may not reach removed.
 *
 * Empty groups are dropped too, so a heading never sits above nothing.
 */
export function portalNavGroups(role, user) {
  return (PORTAL_NAV_BY_ROLE[role] ?? [])
    .map((group) => ({
      ...group,
      items: group.items.filter((item) => meetsRequirement(item.requires, user)),
    }))
    .filter((group) => group.items.length > 0);
}

/** Every slug a role's sidebar can reach, in sidebar order. */
export function portalSlugs(role, user) {
  return portalNavGroups(role, user).flatMap((group) =>
    group.items.map((item) => item.slug),
  );
}

/**
 * Screens reachable by URL but not listed in the sidebar — the student's
 * streak page is opened from the header's streak chip, and the portal must
 * still treat `/studentportal/streak` as a real page rather than redirecting
 * it to the dashboard.
 */
// Reachable, but not listed in the sidebar. `drill`, `quests` and `warroom`
// are here because each used to be its own entry: a bookmark, an old email or
// a link from elsewhere in the app still has to land somewhere sensible, and
// `StudentPortal` redirects each onto its tab under `daily`.
export const HIDDEN_PORTAL_SLUGS = {
  // `profile` is here for every role: the design's sidebars don't list the
  // account settings either — all three reach it from the account menu at the
  // foot of the rail. Admin Messages is listed in ADMIN_NAV (Support) so
  // student DMs are reachable from the rail, not only that menu.
  [AUTH_ROLES.STUDENT]: ["streak", "drill", "quests", "warroom", "profile"],
  // `advisor-application` is here as well as in the nav above, and the pair
  // is deliberate: the nav entry controls whether it is *listed*, this
  // controls whether the URL *resolves*. Its capability is fetched rather
  // than carried in the session, so without this a teacher opening
  // `/teacherportal/advisor-application` — from the rail, a bookmark or a
  // reload — would be bounced to the dashboard in the moment before the
  // answer arrived.
  [AUTH_ROLES.FACULTY]: ["profile", "advisor-application"],
  [AUTH_ROLES.ADMIN]: ["profile"],
};

/**
 * The only portal screens a teacher whose application is still with the
 * review team may open.
 *
 * Submitting opens the portal rather than parking the applicant on a
 * read-only page, but nothing inside it teaches anybody yet: the server
 * refuses course creation from an unapproved account
 * (`teacher_onboarding.permissions.IsApprovedTeacher`), and every other tab
 * here reads or writes a roster, a class, a document or a student's work that
 * such an account has none of. So the rail shows those locked, with the
 * reason, rather than opening screens that can only ever come back empty.
 *
 * Three stay open, and each is why the lock is not a dead end: `dashboard`
 * carries the application's own status banner and is where every portal link
 * falls back to, `messages` is how an applicant reaches the admin reviewing
 * them, and `profile` is their own account details — the same two an
 * applicant can still open *before* submitting, which the application screen
 * hosts itself (`SIDE_ROOM_SLUGS` in `teachers/onboarding/sideRooms.js`).
 * Signing out lives in the account menu below the rail and is never locked.
 *
 * `advisor-application` is the fourth, and it is open for the same reason as
 * the other three rather than as an exception to them: for an advisor
 * applicant it is where their own application lives, which is the opposite of
 * a dead end — it is what the bell's decision notification opens
 * (`notificationRoutes.js`), and it renders the review team's status panel.
 * For a *teacher* applicant, who holds no advisor application, it says so in
 * one sentence. Neither sees it in the rail, so it is reached by that
 * notification or by URL.
 */
export const TEACHER_PENDING_APPROVAL_SLUGS = [
  "dashboard",
  "messages",
  "profile",
  "advisor-application",
];

/**
 * The same, for a student whose application is still with the review team.
 *
 * The three are the same three, and for the same reasons: `dashboard` carries
 * the application's own status banner and is where every portal link falls
 * back to, `messages` is how an applicant reaches the admin reviewing them,
 * and `profile` is their own account details. Everything else in the student
 * rail reads a course, an enrolment, a drill streak or a points balance that
 * an unapproved account has none of — the server refuses the one thing that
 * would create them (`student_onboarding.permissions.IsApprovedStudent` on the
 * course purchase and the pathway checkout) — so the rail shows those locked,
 * with the reason, rather than opening screens that can only ever come back
 * empty.
 */
export const STUDENT_PENDING_APPROVAL_SLUGS = ["dashboard", "messages", "profile"];

/** What each role is allowed to reach while it waits on a decision. */
const PENDING_APPROVAL_SLUGS_BY_ROLE = {
  [AUTH_ROLES.FACULTY]: TEACHER_PENDING_APPROVAL_SLUGS,
  [AUTH_ROLES.STUDENT]: STUDENT_PENDING_APPROVAL_SLUGS,
};

/**
 * Every slug locked for somebody who is waiting on approval.
 *
 * *Derived* from the navigation rather than listed beside it, so a tab added
 * to a role's nav later is locked by default instead of quietly becoming the
 * one hole in the gate — the allow-lists above are the thing somebody has to
 * edit on purpose.
 *
 * Empty for a role with no application of its own (an admin), so the shell's
 * locking stays inert unless a portal actually asks for it.
 */
export function pendingApprovalLockedSlugs(role, user) {
  const allowed = PENDING_APPROVAL_SLUGS_BY_ROLE[role];
  if (!allowed) return [];
  return [...portalSlugs(role, user), ...(HIDDEN_PORTAL_SLUGS[role] ?? [])].filter(
    (slug) => !allowed.includes(slug),
  );
}

/**
 * The top bar's heading for a slug the sidebar doesn't list, since
 * `portalTitle` has no nav entry to read one from.
 */
const PROFILE_TITLE = "Profile & settings";

const HIDDEN_PORTAL_TITLES = {
  [AUTH_ROLES.STUDENT]: { profile: PROFILE_TITLE },
  [AUTH_ROLES.FACULTY]: { profile: PROFILE_TITLE },
  [AUTH_ROLES.ADMIN]: { messages: "Messages", profile: PROFILE_TITLE },
};

/**
 * With a `user`, a slug they may not reach is not valid — so a teacher who
 * is not an advisor typing `/teacherportal/advisor` lands on the dashboard
 * instead of an empty frame.
 */
export function isValidPortalSlug(role, slug, user) {
  return (
    portalSlugs(role, user).includes(slug) ||
    (HIDDEN_PORTAL_SLUGS[role] ?? []).includes(slug)
  );
}

/**
 * The `badges` map key for a sidebar slug, if that row carries one.
 *
 * Used by the nav-alert hook so an unread notification for `class_session`
 * lights the same `badge` the rail already knows how to paint — rather than
 * inventing a second map of slug → indicator.
 */
export function portalBadgeKeyForSlug(role, slug) {
  if (!slug) return null;
  for (const group of PORTAL_NAV_BY_ROLE[role] ?? []) {
    const match = group.items.find((item) => item.slug === slug);
    if (match?.badge) return match.badge;
  }
  return null;
}

/** The heading shown in the top bar for a slug. */
export function portalTitle(role, slug) {
  for (const group of PORTAL_NAV_BY_ROLE[role] ?? []) {
    const match = group.items.find((item) => item.slug === slug);
    if (match) return match.title ?? match.label;
  }
  return HIDDEN_PORTAL_TITLES[role]?.[slug] ?? "Dashboard";
}

/** `/studentportal/courses` — the root alone for the default screen. */
export function portalHref(role, slug) {
  const root = PORTAL_ROOT[role];
  if (!root) return ROUTES.PORTAL;
  return slug && slug !== "dashboard" ? `${root}/${slug}` : root;
}

export const DEFAULT_PORTAL_SLUG = "dashboard";

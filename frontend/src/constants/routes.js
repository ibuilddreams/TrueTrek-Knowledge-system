import { AUTH_ROLES } from "./auth";

/**
 * Central route path constants for App Router navigation.
 */
export const ROUTES = {
  HOME: "/",
  CURRICULUM: "/curriculum",
  // One pricing bundle's own page — /curriculum/bundles/core|pro|flagship —
  // listing every pathway that bundle opens. The curriculum page shows each
  // bundle as a rail of three cards at a time; this is where the rest of them
  // are. A static segment under /curriculum, so it can never be confused with
  // /curriculum/<course-slug>, and `getSectionFromPathname` already lights
  // the Curriculum nav item for it.
  CURRICULUM_BUNDLES: "/curriculum/bundles",
  // A course's own page. It used to live under /store, which is now the
  // merchandise shop — a course detail page there would have read as
  // another thing in the bag.
  COURSES: "/courses",
  PARTNERSHIPS: "/partnerships",
  // "Join our team" — the recruiting page for the two kinds of adult who
  // work here, a teacher and an advisor. Separate from /signup on purpose:
  // that page creates an account, while this one is what somebody reads
  // before deciding they want one.
  JOIN_TEAM: "/join-our-team",
  STORE: "/store",
  INSTRUCTORS: "/instructors",
  ONBOARDING: "/onboarding",
  PATHWAYS: "/pathways",
  // What a course, a pathway and a school licence cost, on one page. The
  // navbar's "Pricing" link and the strips on /curriculum and the audience
  // pages all point here.
  PRICING: "/pricing",
  TIERS: "/tiers",
  // "Build your own pathway" — the student-only builder. A static segment, so
  // it takes precedence over /pathways/[slug] in the App Router.
  PATHWAY_BUILDER: "/pathways/build",
  AUDIENCES: "/audiences",
  // The homepage's "Who We Serve" card grid — where visitors pick an audience.
  // Audience pages link back here rather than to the /audiences index, since
  // the homepage cards are the entry point people actually arrive through.
  HOME_AUDIENCES: "/#audience-role-map-section",
  HOME_ADVISORS: "/#live-advisors-consultation-section",
  ADMIN_PORTAL: "/adminportal",
  TEACHER_PORTAL: "/teacherportal",
  STUDENT_PORTAL: "/studentportal",
  LOGIN: "/login",
  SIGNUP: "/signup",
  FORGOT_PASSWORD: "/forgot-password",
  RESET_PASSWORD: "/reset-password",
  VERIFY_EMAIL: "/verify-email",
  PROFILE: "/profile",
  MESSAGES: "/messages",
  DASHBOARD: "/dashboard",
  PORTAL: "/portal",
  TEACHERS: "/teachers",
  FAQ: "/faq",
  // Footer "TERMS OF COMPLIANCE" / "PRIVACY COVENANTS" — also linked from the
  // signup consent checkbox (G-006).
  TERMS: "/terms",
  PRIVACY: "/privacy",
};

export const ROUTE_KEYS = {
  HOME: "home",
  CURRICULUM: "curriculum",
  PARTNERSHIPS: "partnerships",
  JOIN_TEAM: "joinTeam",
  STORE: "store",
  ONBOARDING: "onboarding",
  PATHWAYS: "pathways",
  PRICING: "pricing",
  STUDENT_PORTAL: "studentportal",
  ADMIN_PORTAL: "adminportal",
  TEACHER_PORTAL: "teacherportal",
  LOGIN: "login",
  SIGNUP: "signup",
  PORTAL: "portal",
  DASHBOARD: "dashboard",
  TEACHERS: "teachers",
  FAQ: "faq",
  AUDIENCES: "audiences",
};

/**
 * The three signed-in portals, by root path.
 *
 * They bring their own frame — a sidebar and a sticky top bar
 * (`features/portal/shell/PortalShell`) — so `SiteShell` renders them with no
 * site navbar, mobile menu or footer over them.
 */
export const PORTAL_ROOT_ROUTES = [
  ROUTES.STUDENT_PORTAL,
  ROUTES.TEACHER_PORTAL,
  ROUTES.ADMIN_PORTAL,
];

/**
 * Whether this path is served inside a portal, and therefore **without** the
 * site navbar above it.
 *
 * Written once and read twice, because the two readers must not disagree:
 * `SiteShell` uses it to decide whether to render the navbar at all, and
 * `useSiteNavbarOffset` uses it to decide how far down a sticky header has to
 * start to clear one. A screen that can be reached from both sides of that
 * line — the student application, which renders at /onboarding *and* inside
 * the student portal — would otherwise either slide under the navbar on one
 * route or float a gap below nothing on the other.
 */
export function isPortalPathname(pathname) {
  return PORTAL_ROOT_ROUTES.some(
    (route) => pathname === route || pathname?.startsWith(`${route}/`),
  );
}

export function getPortalRouteForRole(role) {
  if (role === AUTH_ROLES.ADMIN) return ROUTES.ADMIN_PORTAL;
  if (role === AUTH_ROLES.FACULTY) return ROUTES.TEACHER_PORTAL;
  if (role === AUTH_ROLES.STUDENT) return ROUTES.STUDENT_PORTAL;
  return ROUTES.HOME;
}

/** Map pathname → logical section key used for active nav styling */
export function getSectionFromPathname(pathname) {
  if (!pathname || pathname === "/") return ROUTE_KEYS.HOME;
  if (pathname.startsWith(ROUTES.CURRICULUM)) return ROUTE_KEYS.CURRICULUM;
  // A course page belongs to the curriculum in the nav, wherever it is
  // linked from — the Store no longer carries courses at all.
  if (pathname.startsWith(ROUTES.COURSES)) return ROUTE_KEYS.CURRICULUM;
  if (pathname.startsWith(ROUTES.PARTNERSHIPS)) return ROUTE_KEYS.PARTNERSHIPS;
  // Its own section rather than the dashboard's: this is a public page, and
  // lighting a portal nav item on it would be wrong on both counts.
  if (pathname.startsWith(ROUTES.JOIN_TEAM)) return ROUTE_KEYS.JOIN_TEAM;
  if (pathname.startsWith(ROUTES.STORE)) return ROUTE_KEYS.STORE;
  if (pathname.startsWith(ROUTES.ONBOARDING)) return ROUTE_KEYS.ONBOARDING;
  if (pathname.startsWith(ROUTES.PATHWAYS)) return ROUTE_KEYS.PATHWAYS;
  if (pathname.startsWith(ROUTES.PRICING)) return ROUTE_KEYS.PRICING;
  if (pathname.startsWith(ROUTES.FAQ)) return ROUTE_KEYS.FAQ;
  // Every audience page counts as "Who it's for" in the nav, not just the one
  // the link points at — the same rule the design applies to its `for-*`
  // pages, so switching audience with the chips never unlights the nav item.
  if (pathname.startsWith(ROUTES.AUDIENCES)) return ROUTE_KEYS.AUDIENCES;
  if (
    pathname.startsWith(ROUTES.STUDENT_PORTAL) ||
    pathname.startsWith(ROUTES.PORTAL) ||
    pathname.startsWith(ROUTES.LOGIN) ||
    pathname.startsWith(ROUTES.SIGNUP) ||
    pathname.startsWith(ROUTES.FORGOT_PASSWORD) ||
    pathname.startsWith(ROUTES.RESET_PASSWORD) ||
    pathname.startsWith(ROUTES.VERIFY_EMAIL)
  ) {
    return ROUTE_KEYS.STUDENT_PORTAL;
  }
  if (
    pathname.startsWith(ROUTES.ADMIN_PORTAL) ||
    pathname.startsWith(ROUTES.TEACHER_PORTAL) ||
    pathname.startsWith(ROUTES.DASHBOARD) ||
    pathname.startsWith(ROUTES.TEACHERS) ||
    pathname.startsWith(ROUTES.PROFILE) ||
    pathname.startsWith(ROUTES.MESSAGES)
  ) {
    return ROUTE_KEYS.DASHBOARD;
  }
  return ROUTE_KEYS.HOME;
}

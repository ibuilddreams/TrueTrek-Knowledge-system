import { AUTH_ROLES } from "./auth";

/**
 * Central route path constants for App Router navigation.
 */
export const ROUTES = {
  HOME: "/",
  CURRICULUM: "/curriculum",
  // A course's own page. It used to live under /store, which is now the
  // merchandise shop — a course detail page there would have read as
  // another thing in the bag.
  COURSES: "/courses",
  PARTNERSHIPS: "/partnerships",
  STORE: "/store",
  INSTRUCTORS: "/instructors",
  ONBOARDING: "/onboarding",
  PATHWAYS: "/pathways",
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
};

export const ROUTE_KEYS = {
  HOME: "home",
  CURRICULUM: "curriculum",
  PARTNERSHIPS: "partnerships",
  STORE: "store",
  ONBOARDING: "onboarding",
  PATHWAYS: "pathways",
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
  if (pathname.startsWith(ROUTES.STORE)) return ROUTE_KEYS.STORE;
  if (pathname.startsWith(ROUTES.ONBOARDING)) return ROUTE_KEYS.ONBOARDING;
  if (pathname.startsWith(ROUTES.PATHWAYS)) return ROUTE_KEYS.PATHWAYS;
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

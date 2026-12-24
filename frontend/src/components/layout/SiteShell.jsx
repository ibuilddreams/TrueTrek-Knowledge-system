"use client";

import { useEffect } from "react";
import { usePathname } from "next/navigation";
import { useDispatch, useSelector } from "react-redux";
import Navbar from "./Navbar";
import FeedbackBanner from "@/components/features/feedback/FeedbackBanner";
import MobileMenu from "./MobileMenu";
import Footer from "./Footer";
import { isPortalPathname, ROUTES } from "@/constants/routes";
import { selectLogoutStage, setLogoutStage } from "@/store/slices/ui/uiSlice";
import LogoutOverlay from "@/components/ui/LogoutOverlay";

export default function SiteShell({ children }) {
  const dispatch = useDispatch();
  const pathname = usePathname();
  const logoutStage = useSelector(selectLogoutStage);

  useEffect(() => {
    if (pathname === ROUTES.LOGIN && logoutStage !== "idle") {
      dispatch(setLogoutStage("idle"));
    }
  }, [pathname, logoutStage, dispatch]);

  const hideFooter = pathname?.startsWith(ROUTES.MESSAGES);

  // The signed-in portals bring their own frame — a sidebar and a sticky top
  // bar (`features/portal/shell/PortalShell`). They are rendered bare, with
  // no site navbar, mobile menu or footer over them, or the window would
  // carry two headers and the sidebar would start below the wrong one.
  // Shared with `useSiteNavbarOffset`, so the decision to omit the navbar and
  // the offset a sticky header uses to clear one can never disagree.
  const isPortalRoute = isPortalPathname(pathname);

  // These pages are on the cobalt design system (white paper, one cobalt
  // signal); every other public page still runs the porcelain recipe. The
  // shell owns the choice because the sticky, translucent navbar sits over
  // whatever this wrapper paints — were the two to disagree, the bar would
  // read as a cream band across the top of a white page.
  //
  // /curriculum, /store and /audiences are matched by prefix because their
  // detail pages are converted too; the rest are matched exactly, or an
  // unconverted sub-route would get a white background under porcelain
  // content.
  const COBALT_PAGES = [
    ROUTES.HOME,
    ROUTES.FAQ,
    ROUTES.PATHWAYS,
    ROUTES.TIERS,
    ROUTES.PARTNERSHIPS,
    // The recruiting page, which shares the For schools page's recipe.
    ROUTES.JOIN_TEAM,
    ROUTES.PRICING,
    ROUTES.LOGIN,
    ROUTES.SIGNUP,
    // Same cobalt shell as /login — without these the auth forms sat on the
    // old porcelain cream while the navbar stayed white/cobalt.
    ROUTES.FORGOT_PASSWORD,
    ROUTES.RESET_PASSWORD,
    ROUTES.VERIFY_EMAIL,
    // Signup consent links open these; without cobalt they painted porcelain
    // under a cobalt navbar and looked wrong next to FAQ / signup.
    ROUTES.TERMS,
    ROUTES.PRIVACY,
    // The onboarding wizard is the screen /signup hands a new student to, and
    // it carries the same cobalt rail — were it left off this list the navbar
    // above it would stay porcelain over a white page.
    ROUTES.ONBOARDING,
  ];
  const COBALT_TREES = [
    ROUTES.CURRICULUM,
    // Every instructor's public page, which a course page and the homepage's
    // expert strip both open — both of those are cobalt, so this must be too.
    ROUTES.INSTRUCTORS,
    // Every course's own page, which moved out of /store when the Store
    // became the merchandise shop.
    ROUTES.COURSES,
    ROUTES.STORE,
    ROUTES.AUDIENCES,
    // Covers /pathways and every pathway's own page.
    ROUTES.PATHWAYS,
    // Stripe returns the buyer to /checkout/complete. That screen is already
    // drawn in cobalt; without this the shell painted the old porcelain
    // gradient behind it.
    "/checkout",
  ];
  // Nothing is excepted any more: the custom-bundle builder, the last page
  // under /pathways still on porcelain, moved across on 2026-11-25. The list
  // stays because the next page to be converted will want it again.
  const COBALT_EXCEPTIONS = [];
  const isCobaltPage =
    !COBALT_EXCEPTIONS.some(
      (route) => pathname === route || pathname?.startsWith(`${route}/`),
    ) &&
    (COBALT_PAGES.includes(pathname) ||
      COBALT_TREES.some((route) => pathname?.startsWith(route)));

  // The same choice, written where the browser can read it. A background on
  // <body> propagates to the canvas — the strip an overscroll "rubber band"
  // exposes above the navbar and below the footer — so a fixed colour there
  // bounced cream over whatever the page was actually painting. <html> carries
  // the page's own skin instead, and `globals.css` holds the three colours.
  const pageSkin = isPortalRoute
    ? "portal"
    : isCobaltPage
      ? "cobalt"
      : "porcelain";

  useEffect(() => {
    document.documentElement.dataset.pageSkin = pageSkin;
  }, [pageSkin]);

  if (logoutStage !== "idle") {
    return <LogoutOverlay stage={logoutStage} />;
  }

  return (
    <div
      id="school-master-shell"
      className={`min-h-screen flex flex-col justify-between antialiased ${
        isCobaltPage
          ? "bg-cn-paper text-cn-ink selection:bg-cn-paper-4 selection:text-cn-accent-3"
          : "cn-page-bg text-ink selection:bg-gold/25 selection:text-pine"
      }`}
    >
      {!isPortalRoute && <Navbar />}
      {!isPortalRoute && <MobileMenu />}
      <main id="primary-view-wrapper" className="flex-grow">
        {!isPortalRoute && <FeedbackBanner />}
        {children}
      </main>
      {!hideFooter && !isPortalRoute && <Footer />}
    </div>
  );
}

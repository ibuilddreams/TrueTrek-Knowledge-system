"use client";

import { usePathname } from "next/navigation";
import { isPortalPathname } from "@/constants/routes";

/**
 * How far down the window anything sticky has to start to clear the site
 * navbar — as a CSS length for layout, and as a number for a measurement.
 *
 * `components/layout/Navbar` is `sticky top-0 z-50`, `--cn-nav-h` tall plus
 * its own one-pixel bottom rule — but `SiteShell` renders it only off the
 * portals (`isPortalPathname`). So a header that wants to stick below it has
 * to know which of the two it is being rendered on, and the application
 * screens genuinely are rendered on both: the student's shows at /onboarding
 * with the navbar above it and inside /studentportal with nothing above it.
 *
 * Hard-coding either answer gets one of those wrong — `top-0` slides the
 * header under a translucent navbar on the public route, and a fixed 77px
 * leaves a strip of scrolling content showing through inside the portal.
 *
 * `css` is what layout uses, so the real height is read from the same custom
 * property the navbar is sized by and the two cannot drift. `px` is a
 * tolerance rather than a position — it tells a popover how much of the top of
 * the window is spoken for — so an approximation of the same number is fine
 * there.
 */
export const SITE_NAVBAR_HEIGHT = 77;

export function useSiteNavbarOffset() {
  const hasSiteNavbar = !isPortalPathname(usePathname());
  return {
    hasSiteNavbar,
    css: hasSiteNavbar ? "calc(var(--cn-nav-h) + 1px)" : "0px",
    px: hasSiteNavbar ? SITE_NAVBAR_HEIGHT : 0,
  };
}

export default useSiteNavbarOffset;

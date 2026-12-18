"use client";

import { useEffect, useRef } from "react";
import { useRouter } from "next/navigation";
import AccountMenu from "@/components/ui/AccountMenu";
import { useSiteNavbarOffset } from "@/hooks/useSiteNavbarOffset";

/**
 * How far down the window this bar ends, once it is stuck there — the site
 * navbar above it plus the bar's own height, published as a custom property so
 * anything else that sticks can clear it.
 *
 * `OnboardingSidebar` is the one reader: the wizard's rail sticks too, and
 * without this it would slide under the bar. It is measured rather than
 * written down because the bar's height follows the account button, which is
 * one line taller when the signed-in account has a role to print under its
 * name.
 */
export const ONBOARDING_TOP_PROPERTY = "--cn-onboarding-top";

/**
 * The bar across the top of all three application screens — the student's,
 * the teacher's and the advisor's.
 *
 * **Without it the application is a room with no door.** The screen replaces
 * the portal, so this is the only place an applicant part-way through can
 * reach their profile, their messages or sign out. The title itself lives on
 * the wizard's rail, where the design puts it; this carries the brand, the
 * name of the application and the account menu.
 *
 * Two things about it are load-bearing, and both come from the same bug.
 *
 * **It is sticky.** These wizards are long — the student's is seven steps of
 * fields — so for almost all of the time somebody spends here the top of the
 * page is well out of view. With the bar scrolling away, the only way out of
 * the application was to scroll back to the top first, which is not a thing
 * anybody finds when they are looking for a way out: the screen reads as
 * stuck. The sticky offset comes from `useSiteNavbarOffset` rather than being
 * written here, because the student's application renders both at /onboarding,
 * under the site navbar, and inside /studentportal, under nothing.
 *
 * **Profile and Messages stay inside the application.** They are routed to the
 * portal's own URLs, and the onboarding gate catches them while the
 * application is still the applicant's to edit and renders them here, in a
 * side room with a way back. Letting them through to the portal instead handed
 * a half-finished applicant the whole portal frame — a sidebar, a top bar and
 * an unlocked dashboard tab — which reads as having escaped an application
 * they have not finished.
 *
 * `roleLabel` is what the account button prints under the name. A screen
 * passes it when the account's own role does not describe what the applicant
 * is doing here — the advisory council application is the case, since an
 * advisor is a TEACHER account until approval grants `is_advisor`.
 */
export default function OnboardingTopBar({
  icon: Icon,
  title,
  roleLabel,
  profileHref,
  messagesHref,
}) {
  const router = useRouter();
  const navbarOffset = useSiteNavbarOffset();
  const barRef = useRef(null);

  useEffect(() => {
    const bar = barRef.current;
    if (!bar) return undefined;
    const root = document.documentElement;
    const publish = () => {
      root.style.setProperty(
        ONBOARDING_TOP_PROPERTY,
        `calc(${navbarOffset.css} + ${bar.offsetHeight}px)`,
      );
    };
    publish();
    const observer = new ResizeObserver(publish);
    observer.observe(bar);
    return () => {
      observer.disconnect();
      // Nothing outside an application screen sticks below this bar, and the
      // property outlives the component unless it is cleared.
      root.style.removeProperty(ONBOARDING_TOP_PROPERTY);
    };
  }, [navbarOffset.css]);

  return (
    <header
      ref={barRef}
      style={{ top: navbarOffset.css }}
      className="sticky z-30 border-b border-cn-p-line bg-cn-p-card"
    >
      <div className="mx-auto flex max-w-[1360px] items-center justify-between gap-4 px-4 py-3.5 sm:px-6 min-[60rem]:px-14">
        <div className="flex min-w-0 items-center gap-3">
          <span className="grid h-10 w-10 flex-none place-items-center rounded-cn-p-sm bg-cn-p-soft text-cn-p-soft-ink">
            <Icon className="h-5 w-5" />
          </span>
          <div className="min-w-0">
            <span className="block text-[11px] font-semibold tracking-[0.1em] text-cn-p-ink-2">
              COOL NERDZ
            </span>
            <b className="block truncate text-sm font-semibold text-cn-p-ink">
              {title}
            </b>
          </div>
        </div>

        <div className="relative z-40 flex flex-none items-center gap-3">
          <AccountMenu
            roleLabel={roleLabel}
            onProfile={() => router.push(profileHref)}
            onMessages={() => router.push(messagesHref)}
            topBoundary={navbarOffset.px}
            size="lg"
          />
        </div>
      </div>
    </header>
  );
}

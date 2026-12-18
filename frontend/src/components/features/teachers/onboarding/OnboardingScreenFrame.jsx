"use client";

import OnboardingTopBar from "./OnboardingTopBar";

/**
 * The page all three application screens are drawn on — the student's, the
 * teacher's and the advisor's: `OnboardingTopBar` over one column of content.
 *
 * It paints `bg-cn-p-page` over the **whole viewport**, exactly as
 * `PortalShell` does, because these screens replace the portal rather than
 * sitting inside it. Without that the `SiteShell` wrapper underneath shows
 * through — and its porcelain gradient is a different design system, which
 * reads as a stray band of colour wherever the screen is shorter than the
 * window.
 *
 * Every state goes through it, the application's own failure to load
 * included: the bar is the only way an applicant has to their profile, their
 * messages or the way out, so a screen that drops it leaves somebody stuck on
 * it with no navigation at all.
 */
export default function OnboardingScreenFrame({
  id,
  icon,
  title,
  roleLabel,
  profileHref,
  messagesHref,
  children,
}) {
  return (
    <div id={id} className="min-h-screen bg-cn-p-page font-sans">
      <OnboardingTopBar
        icon={icon}
        title={title}
        roleLabel={roleLabel}
        profileHref={profileHref}
        messagesHref={messagesHref}
      />
      <main className="mx-auto max-w-[1360px] px-4 py-8 sm:px-6 sm:py-10 min-[60rem]:px-14">
        {children}
      </main>
    </div>
  );
}

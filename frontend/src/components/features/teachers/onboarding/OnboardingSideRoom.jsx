"use client";

import Link from "next/link";
import { ArrowLeft } from "lucide-react";

/**
 * Profile & settings, or Messages, opened from an application that is still
 * the applicant's to finish.
 *
 * The two screens are deliberately reachable from the application — one is
 * their own account details, the other is how somebody still drafting reaches
 * the admin who will read it — but they are **side rooms, not an exit**.
 * Routing an applicant into the portal to see them handed them the portal's
 * whole frame, with a rail and an unlocked dashboard, which reads as having
 * got past an application that is not finished. So the onboarding gate catches
 * those two URLs and the application screen renders them here instead, under
 * its own header, with one way back.
 *
 * The children are the portal's own `ProfileForm` and `MessagesScreen`,
 * reused rather than reimplemented: both are plain screens that bring no frame
 * of their own, and the page behind them is the same `bg-cn-p-page` the portal
 * paints.
 */
export default function OnboardingSideRoom({ backHref, children }) {
  return (
    <div className="space-y-6">
      <Link
        href={backHref}
        className="inline-flex items-center gap-2 rounded-cn-p-sm border border-cn-p-line bg-cn-p-card px-4 py-2.5 text-sm font-semibold text-cn-p-ink transition-colors duration-150 hover:bg-cn-p-page focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-cn-p-accent"
      >
        <ArrowLeft className="h-4 w-4 flex-none text-cn-p-ink-2" />
        Back to your application
      </Link>
      {children}
    </div>
  );
}

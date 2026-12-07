"use client";

import { Lock, Mail, UserRound } from "lucide-react";
import { AUTH_ROLES } from "@/constants/auth";
import PortalCard from "@/components/features/portal/shell/PortalCard";
import { PortalButton } from "@/components/features/portal/shell/PortalUI";
import {
  portalHref,
  portalTitle,
} from "@/components/features/portal/shell/portalNav";

/**
 * What somebody waiting on approval sees in place of a tab their application
 * has not yet earned.
 *
 * The rail shows those tabs locked, but a slug is still reachable by URL — a
 * bookmark from a previous account, a link in an email, anything typed — and
 * silently redirecting one to the dashboard would leave somebody wondering
 * whether they had mistyped. So the screen says plainly which tab it is, that
 * nothing is required of them, and what they *can* do meanwhile: the two
 * surfaces that stay open ahead of approval
 * (`TEACHER_PENDING_APPROVAL_SLUGS` / `STUDENT_PENDING_APPROVAL_SLUGS`).
 * Signing out is in the account menu at the foot of the rail.
 *
 * The heading is read from the navigation rather than written here, so a tab
 * renamed in `portalNav.js` cannot end up called two things.
 *
 * **`role` is a prop and defaults to the teacher portal's**, the convention
 * `OnboardingSidebar` and `CredentialUploadForm` set: the student portal locks
 * its own rail the same way and reaches the same two surfaces, so it passes
 * its role rather than carrying a second copy of this panel — and the two
 * links below resolve against the right portal rather than sending a student
 * to `/teacherportal/messages`. A caller that passes nothing renders exactly
 * what it always did.
 */
export default function LockedUntilApprovedPanel({
  slug,
  role = AUTH_ROLES.FACULTY,
}) {
  const label = portalTitle(role, slug);

  return (
    <PortalCard className="flex flex-col items-center gap-4 p-8 text-center sm:p-12">
      <span className="grid h-14 w-14 flex-none place-items-center rounded-cn-p-sm bg-cn-p-soft text-cn-p-soft-ink">
        <Lock aria-hidden="true" className="h-6 w-6" />
      </span>

      <div className="flex flex-col gap-2">
        <h2 className="text-xl font-bold tracking-[-0.015em] text-cn-p-ink sm:text-2xl">
          {label} opens once you are approved
        </h2>
        <p className="mx-auto max-w-[62ch] text-sm leading-relaxed font-light text-cn-p-ink-2">
          An admin is reading your application. Nothing more is needed from you
          — the moment they approve you, this screen and the rest of your
          portal unlock, and we will email you the decision.
        </p>
      </div>

      <div className="mt-1 flex flex-wrap items-center justify-center gap-3">
        <PortalButton
          as="link"
          href={portalHref(role, "messages")}
          variant="pri"
        >
          <Mail aria-hidden="true" className="h-4 w-4" />
          Message the review team
        </PortalButton>
        <PortalButton
          as="link"
          href={portalHref(role, "profile")}
          variant="sec"
        >
          <UserRound aria-hidden="true" className="h-4 w-4" />
          Profile &amp; settings
        </PortalButton>
      </div>
    </PortalCard>
  );
}

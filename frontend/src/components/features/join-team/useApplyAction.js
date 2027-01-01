"use client";

import { useAuth } from "@/hooks/useAuth";
import { AUTH_ROLES } from "@/constants/auth";
import { portalHref } from "@/components/features/portal/shell/portalNav";
import { IS_TEAM_ENQUIRY_FORM_ENABLED, TRACKS } from "@/data/joinTeam";

/**
 * What the "Apply" action on `/join-our-team` should actually do for whoever
 * is reading it.
 *
 * **It exists because `/signup` is a guest-only route.** Every Apply control
 * on this page pointed at `/signup?role=…`, and `useGuestOnlyRoute` replaces
 * that page for anybody already signed in — so a student who pressed "Apply
 * to teach" was silently teleported into their own student portal. Not an
 * error message, not a refusal: a button that looked like the way in and
 * threw them somewhere else. Offering an action that cannot be taken is the
 * bug; hiding it and saying why is the fix.
 *
 * One hook rather than a check at each control, because the page has **three**
 * of them — the two role cards and the form's panel, plus its success state —
 * and three copies of this reasoning would be three chances to leave one of
 * them pointing at a dead end.
 *
 * Four answers, by who is reading:
 *
 * - **A visitor** gets what the page always offered: signup with the role
 *   preselected. Unresolved sessions count as visitors, the convention
 *   `Navbar` already follows for its own Apply link — this is the page's
 *   primary call to action, and holding it back for the length of a session
 *   check would blank it for the readers it is actually for.
 * - **A teacher looking at the advisor card** gets their own portal.
 *   Advising is an *extra capability on an existing account*
 *   (`AdvisorOnboarding.Origin.EXISTING_TEACHER`), never a second signup, and
 *   `/teacherportal/advisor-application` resolves for any faculty account
 *   (`HIDDEN_PORTAL_SLUGS`) and explains whatever that teacher's real
 *   situation is — no application yet, one in progress, one refused, or a
 *   seat already held. That is why this does not try to re-derive
 *   eligibility: the screen it points at owns that answer, and a marketing
 *   page guessing at it would be a second, staler copy of the rule.
 * - **Everybody else signed in** gets no button and a sentence saying why.
 *   A student cannot become a teacher by signing up again — a role is fixed
 *   on the account at creation, and the enquiry form that used to be the
 *   honest route for them is switched off
 *   (`IS_TEAM_ENQUIRY_FORM_ENABLED`).
 *
 * `note` is always returned, including for a visitor, so the line under the
 * button and the button itself can never describe different things.
 */
export function useApplyAction(trackId) {
  const { isAuthenticated, role, user } = useAuth();
  const track = TRACKS.find((item) => item.id === trackId) ?? TRACKS[0];
  const isAdvisorTrack = track.id === "ADVISOR";

  if (!isAuthenticated) {
    return {
      kind: "signup",
      href: track.applyHref,
      label: track.applyLabel,
      note: IS_TEAM_ENQUIRY_FORM_ENABLED
        ? "Applying creates an account and starts the application. The enquiry form does neither."
        : "Applying creates an account and starts the application — a person reads it and you hear either way.",
    };
  }

  if (role === AUTH_ROLES.FACULTY) {
    if (!isAdvisorTrack) {
      return {
        kind: "none",
        note: "You're already on the faculty — this one is for teachers who haven't joined yet. Your own courses live in your portal.",
      };
    }
    if (user?.isAdvisor) {
      return {
        kind: "none",
        note: "You're already on the advisory council. Your booked meetings live in your portal.",
      };
    }
    return {
      kind: "portal",
      href: portalHref(AUTH_ROLES.FACULTY, "advisor-application"),
      label: "Open your advisor application",
      note: "Advising is an extra capability on the account you already have, so it's applied for from your own portal — nothing you teach is paused while it's read.",
    };
  }

  if (role === AUTH_ROLES.ADMIN) {
    return {
      kind: "none",
      note: "You're signed in as an admin. New teachers and advisors are added from your own portal, and applications land in your review queue.",
    };
  }

  return {
    kind: "none",
    note: "You're signed in as a student, and a teaching or advising account is a separate one — we can't convert this one. Send us a note below and we'll set that up with you.",
  };
}

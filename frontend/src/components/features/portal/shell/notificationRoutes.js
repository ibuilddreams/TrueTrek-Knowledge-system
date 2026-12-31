import { AUTH_ROLES } from "@/constants/auth";
import { portalHref } from "./portalNav";

/**
 * Where a notification's subject actually lives, per role.
 *
 * Keyed on `related_object_type`, which every producer sets (see
 * `notifications/services.py` and its callers). **Add a row here when adding
 * a notification producer**, or its notification opens nothing when tapped.
 *
 * It is keyed by role as well as by type because the same event reaches
 * different people at different screens — a War Room Live write-up is a
 * student's "War room live" tab and an admin's catalog of sessions — and
 * because a type one role never receives simply has no row for it.
 */
const DESTINATIONS = {
  [AUTH_ROLES.STUDENT]: {
    class_session: { slug: "live-classes" },
    live_session: { slug: "warroom-live" },
    // A confirmation, a decline or a cancellation of a meeting they booked.
    // Both sides land on their own "Ask an advisor" screen, which is where
    // the meeting cards and the Join button live.
    advisor_meeting: { slug: "advisor" },
    // The team's answer on a sponsor introduction they asked for. The kit and
    // its status strip live on their own Brand validator screen.
    brand_kit: { slug: "brand-validator" },
    // The applicant's own decision. `StudentApplicationBanner` rides above
    // every portal screen and is what explains it, so the dashboard is where
    // it reads best — there is no application screen left to open once a
    // student has submitted.
    student_onboarding: { slug: "dashboard" },
    // Their own "exam rules reminder". It opens Quizzes, which is where the
    // paper it is about lives — there is deliberately no student-facing
    // screen for the proctoring log itself, because a running tally of
    // somebody's own suspected violations is an accusation they can do
    // nothing about, and the conversation it should start is with their
    // teacher rather than with a table.
    exam_integrity: { slug: "quizzes" },
  },
  [AUTH_ROLES.FACULTY]: {
    class_session: { slug: "classes" },
    advisor_meeting: { slug: "advisor" },
    // A question somebody sent them from the public homepage. It lands in the
    // "From the website" view of their own advisor screen.
    advisor_inquiry: { slug: "advisor" },
    // The applicant's own decision. `TeacherApplicationBanner` rides above
    // every portal screen and is what explains it, so the dashboard is where
    // it reads best — there is no application screen left to open once a
    // teacher has submitted.
    teacher_onboarding: { slug: "dashboard" },
    // An advisor applicant's own decision. **Not** the dashboard, unlike the
    // two above, because an advisor application is the one that a teacher
    // already working here can hold: nothing of theirs is locked while it is
    // read, so no banner rides above their portal explaining it, and the
    // dashboard would be a screen that says nothing about the thing they just
    // tapped. The application screen carries the decision, the reviewer's
    // notes and — when changes were asked for — the wizard to answer them.
    // It is in `TEACHER_PENDING_APPROVAL_SLUGS` so this lands for somebody
    // signed up as an advisor too. An advisor is a FACULTY-role account,
    // which is why this row is here rather than under STUDENT.
    advisor_onboarding: { slug: "advisor-application" },
    // A flagged exam on one of their own courses. It opens Students &
    // scores, which is where a teacher reads one student's papers — the
    // sitting's own timeline hangs off the attempt there.
    exam_integrity: { slug: "students" },
  },
  [AUTH_ROLES.ADMIN]: {
    student_concern: { slug: "student-concerns", param: "concern" },
    teacher_onboarding: { slug: "teacher-applications", param: "application" },
    advisor_onboarding: { slug: "advisor-applications", param: "application" },
    student_onboarding: { slug: "student-applications", param: "application" },
    live_session: { slug: "live-sessions" },
    brand_kit: { slug: "brand-kits", param: "kit" },
    // Somebody paid and did not get what they paid for
    // (`payments.services._notify_admins_of_failure`). It opens the
    // Payments table, which carries the reason and the button that hands
    // the purchase over. No `param`: there is no per-payment URL, and the
    // screen's own "Paid but not delivered" filter is what finds it.
    payment: { slug: "payments" },
    // `licensing_briefing` is deliberately absent, and this line is here so
    // the next person does not read that as an oversight. A school's
    // licensing enquiry has no screen in the admin portal to open: it is
    // answered by somebody writing back, and the email that goes out with
    // the notification carries the whole enquiry — name, role, school,
    // address, student body and the estimate they were looking at — so
    // there is nothing an admin would come here to read. The notification
    // exists to say one arrived. Give it a row the day there is a tab.
    //
    // `exam_integrity` is absent because an admin is never one of its
    // recipients: a flagged exam goes to the student and to the teachers of
    // that course (`exam_integrity.services._escalate`), since those are
    // the people who can actually have the conversation. Admins can read
    // every sitting through the review endpoints; they are simply not
    // notified about one, so there is no notification here to route.
    //
    // `team_enquiry` is absent for exactly the same reason: somebody asking
    // about teaching or advising here (`join_team`) is answered by a person
    // writing back, and the email carries the whole enquiry — the track, the
    // speciality, every profile link and what they wrote. The notification
    // exists to say one arrived.
  },
};

/** Types that go to the same place whoever receives them. */
const SHARED_DESTINATIONS = {
  // The feedback form, a public-site route with no ROUTES constant.
  invitation_feedback: "/feedback",
};

/** The portal slug a notification type opens for this role, or null. */
export function notificationDestinationSlug(role, relatedObjectType) {
  if (!relatedObjectType) return null;
  if (SHARED_DESTINATIONS[relatedObjectType]) return null;
  return DESTINATIONS[role]?.[relatedObjectType]?.slug || null;
}

/** The href a notification should open, or null if it points at nothing. */
export function notificationHref(role, notification) {
  const type = notification?.related_object_type;
  if (!type) return null;

  const shared = SHARED_DESTINATIONS[type];
  if (shared) return shared;

  const destination = DESTINATIONS[role]?.[type];
  if (!destination) return null;

  const href = portalHref(role, destination.slug);
  if (!destination.param || !notification.related_object_id) return href;
  return `${href}?${destination.param}=${notification.related_object_id}`;
}

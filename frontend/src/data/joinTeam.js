import { ROUTES } from "@/constants/routes";

/**
 * The copy and the static lists behind `/join-our-team`.
 *
 * Held here rather than in the components for the reason
 * `data/schoolLicensing.js` is: every figure and every claim on a recruiting
 * page is editorial, several sections quote the same one, and a client edit
 * should be one file rather than a hunt through six.
 */

/**
 * What the faculty community is called.
 *
 * The company is **Cool Nerdz**; the people who teach for it are the **Cool
 * Nerd Teachers**, which is the client's own wording for this page. One
 * constant, read by the hero, the form and the page title, so the two names
 * can never drift into three spellings across one screen.
 */
export const FACULTY_BRAND = "Cool Nerd Teachers";

/**
 * Whether the enquiry form at the bottom of `/join-our-team` is shown.
 *
 * **Off at the client's request** (Jan 2027) until Oumar asks for it back.
 * The page's real way in is Apply, which opens the teacher or advisor
 * application; the form was the gentler route for somebody not ready for
 * that, and for now a note arriving in an inbox nobody is working is worse
 * than not offering one.
 *
 * It is a flag rather than a deletion because **nothing behind it is being
 * retired**: the `join_team` Django app, its two public endpoints, its admin
 * list and `JoinForm` itself are all untouched and all still work, so turning
 * the form back on is this one line. Every control that used to scroll to it
 * reads the same flag (the hero's "tell us about you" link and the enquire
 * button on each track card), so the page never offers a way to a section
 * that is not on it.
 */
export const IS_TEAM_ENQUIRY_FORM_ENABLED = false;

/**
 * The two jobs, side by side.
 *
 * They are genuinely different and the page says so before it asks anybody to
 * choose: a **teacher** builds and runs courses for a cohort, while an
 * **advisor** sits one-to-one with a student and answers questions about
 * their money, their contracts, their health or their family. The second is
 * held to a higher bar for that reason, and `requirements` says so rather
 * than letting somebody discover it three steps into an application.
 *
 * `applyHref` carries `?role=`, which `SignupForm` reads to preselect the
 * right option — somebody who has just read a page about advising should not
 * have to find "Advisor" again on the next screen. **It is only ever reached
 * for a signed-out reader**, and nothing should link to it directly:
 * `/signup` is a guest-only route, so `useApplyAction` is what decides what
 * the Apply control does for whoever is actually reading.
 */
export const TRACKS = [
  {
    id: "TEACHER",
    label: "Teacher",
    eyebrow: "Build and run courses",
    title: "Teach a Cool Nerdz course.",
    blurb:
      "You design the curriculum, record the lessons, set the assignments and run live classes for your cohort. Most of our faculty teach alongside another job.",
    requirements: [
      "Somewhere you already teach — a platform profile, a school, a tutoring practice",
      "A degree certificate or a resume",
      "A short video of you reading a code we generate",
      "A signed declaration that the documents and the face are yours",
    ],
    applyHref: `${ROUTES.SIGNUP}?role=TEACHER`,
    applyLabel: "Apply to teach",
    // Written out rather than built from `label`, because the article
    // differs ("a teacher", "an advisor") and a template that ignored
    // that would print one of the two wrong.
    enquireLabel: "Enquire as a teacher",
  },
  {
    id: "ADVISOR",
    label: "Advisor",
    eyebrow: "Sit with one student at a time",
    title: "Join the advisory council.",
    blurb:
      "You take booked video meetings with students and answer the questions a course cannot: a contract in front of them, a decision this week, a situation that is theirs alone.",
    requirements: [
      "Where you practice — a profile we can open, or a registration number and its regulator",
      "A license or a resume. A background check is welcome and never required",
      "A short video of you reading a code we generate",
      "A safeguarding commitment, signed — you will be meeting young people",
    ],
    applyHref: `${ROUTES.SIGNUP}?role=ADVISOR`,
    applyLabel: "Apply to advise",
    enquireLabel: "Enquire as an advisor",
  },
];

/** The track somebody lands on when they have not picked one. */
export const DEFAULT_TRACK_ID = TRACKS[0].id;

/** What the job is actually like. Four claims, each one checkable. */
export const WHAT_YOU_GET = [
  {
    title: "Your own course, not a script",
    body: "You write the modules, the lessons and the assessments. Our team reviews for safeguarding and accuracy, never for house style.",
  },
  {
    title: "A classroom that works",
    body: "Live video, a shared whiteboard, recordings, AI-written class notes emailed to your cohort, and a register — all built in.",
  },
  {
    title: "Students who chose to be here",
    body: "Every learner applied and was read by a person. Attendance is not the problem you will be solving.",
  },
  {
    title: "Teach around the rest of your life",
    body: "Self-paced, teacher-led or read-and-watch — you decide how much of your week a course asks for before you build it.",
  },
];

/**
 * What happens from pressing Apply to teaching a class.
 *
 * It describes the real journey, including the part that is a wait: an
 * application here is read by a person, and a page that implied otherwise
 * would be setting somebody up to wonder whether theirs was lost.
 *
 * It used to open on "Send this form", which was the enquiry form at the
 * bottom of the page. That form is switched off
 * (`IS_TEAM_ENQUIRY_FORM_ENABLED`), so the first step is now the application
 * itself — a page must not walk somebody through a step it no longer offers.
 * Every step below stays true when the form comes back.
 */
export const PROCESS_STEPS = [
  {
    title: "Create your account",
    body: "Sign up as a teacher or an advisor. It takes a minute, and nothing about you is public yet.",
  },
  {
    title: "Fill in your application",
    body: "Where you teach now, a qualification or a resume, a short video of you reading a code we generate, and a signed declaration.",
  },
  {
    title: "An admin reads it",
    body: "A person, not a filter. You hear either way, and if something is missing we ask for it rather than refusing you.",
  },
  {
    title: "Your portal opens",
    body: "Build your first course, schedule live classes, and your instructor profile goes public with them.",
  },
];

export const JOIN_FAQS = [
  {
    q: "Do I need a teaching qualification?",
    a: "No. A degree or a resume satisfies the application, and either is evidence — a degree says somebody taught you, a resume says where you have worked. What we cannot place is an application carrying neither.",
  },
  {
    q: "Can I apply as both a teacher and an advisor?",
    a: "Yes, one after the other. Apply for whichever is the better description of you first; once you are teaching here you can open an advisor application from inside your own portal, and nothing of yours is locked while it is read.",
  },
  {
    q: "What does it pay?",
    a: "That depends on the course, the format and how much of it you build, so it is settled in conversation rather than quoted on a page. Ask when you apply and we will answer it there.",
  },
  {
    q: "Why do you want my LinkedIn?",
    a: "It is the one thing on an application we can open and read without asking you for anything else. It is how an application is read in the time it takes to open a profile, rather than after a round of email.",
  },
  {
    q: "Will I be working with minors?",
    a: "Most likely, yes. Safeguarding is the first thing our own coaching curriculum teaches and the first thing an application asks you to commit to: conversations stay on the platform, never one-to-one in private, and anything that worries you goes to our team the same day.",
  },
  {
    q: "I applied and heard nothing.",
    a: "Sign in and open your own portal: an application carries a banner showing exactly where the review has got to, and you hear either way. Nothing you send is discarded, and every submission is announced to the whole admin team the moment it arrives.",
  },
];

/**
 * Where else somebody publishes.
 *
 * **A fallback, not the authority.** The real list is `join_team/social.py`,
 * served by `GET /join-team/options/`, so the picker, the validation that
 * refuses an unknown platform and the label an admin's email prints cannot
 * drift. This is here only so the form still renders a usable picker if that
 * request fails, and it must be kept in step with that module.
 *
 * LinkedIn is deliberately absent: it has a field of its own above this one,
 * and an enquiry carrying two different LinkedIn addresses would have nothing
 * to say which is the real one.
 */
export const SOCIAL_PLATFORM_FALLBACK = [
  { value: "X", label: "X (Twitter)" },
  { value: "INSTAGRAM", label: "Instagram" },
  { value: "YOUTUBE", label: "YouTube" },
  { value: "TIKTOK", label: "TikTok" },
  { value: "FACEBOOK", label: "Facebook" },
  { value: "GITHUB", label: "GitHub" },
  { value: "SUBSTACK", label: "Substack or a blog" },
  { value: "WEBSITE", label: "Personal website" },
  { value: "OTHER", label: "Somewhere else" },
];

/** Mirrors `join_team.social.MAX_SOCIAL_LINKS`; the server refuses more. */
export const MAX_SOCIAL_LINKS = 6;

/** Mirrors the `years_of_experience` column, a `PositiveSmallIntegerField`. */
export const MAX_YEARS_OF_EXPERIENCE = 70;

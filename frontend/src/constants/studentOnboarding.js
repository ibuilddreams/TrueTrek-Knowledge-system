/**
 * Student onboarding — the vocabulary shared by the applicant's wizard and the
 * admin's review queue.
 *
 * Every value here mirrors `student_onboarding.models` on the backend, exactly
 * as `constants/teacherOnboarding.js` and `constants/advisorOnboarding.js`
 * mirror their own apps. Labels live beside the values rather than being
 * derived from them because the backend's `*_display` strings only reach the
 * UI on rows it has already returned, and a dropdown has to render its options
 * before anything is saved.
 *
 * **The two lists deliberately absent are the pathways and the grades.** Both
 * are derived server-side from live data (`student_onboarding/options.py`) and
 * fetched from `/student-onboarding/options/`: a pathway the client publishes
 * has to become applicable without a frontend release, and a grade a student
 * names has to be the same integer the curriculum filter uses — a second copy
 * here would be the thing that fell behind.
 */

export const APPLICATION_STATUS = {
  DRAFT: "DRAFT",
  SUBMITTED: "SUBMITTED",
  UNDER_REVIEW: "UNDER_REVIEW",
  CHANGES_REQUESTED: "CHANGES_REQUESTED",
  APPROVED: "APPROVED",
  REJECTED: "REJECTED",
};

/** Statuses the applicant may still edit in — matches `EDITABLE_STATUSES`. */
export const EDITABLE_STATUSES = [
  APPLICATION_STATUS.DRAFT,
  APPLICATION_STATUS.CHANGES_REQUESTED,
];

/**
 * The seven steps, and the one line each of them is described by on the rail.
 *
 * **Seven, not the siblings' six**, and the number is a property of what is
 * asked for rather than a house style: a student application asks for one more
 * kind of thing than an advisor's — somebody responsible behind them — and
 * folding the guardian into another step would bury the one requirement that
 * makes this application different.
 *
 * `description` is part of the design's application layout: the rail is a
 * contents page rather than a progress bar, so a step that says only
 * "Documents" leaves the applicant to guess what it will ask them for.
 */
export const ONBOARDING_STEPS = [
  {
    key: "PROFILE",
    label: "About you",
    description: "Your name, birthday and where you are",
  },
  {
    key: "EDUCATION",
    label: "School",
    description: "Where you study and what year you are in",
  },
  {
    key: "GOALS",
    label: "Why you're applying",
    description: "What you want to work on, in your own words",
  },
  {
    key: "GUARDIAN",
    label: "Parent or guardian",
    description: "A grown-up we can reach, if you're under 18",
  },
  {
    key: "DOCUMENTS",
    label: "Documents",
    description: "Proof of enrollment or a report card",
  },
  {
    key: "VERIFICATION",
    label: "Identity & commitment",
    description: "A short video, and how we treat each other here",
  },
  { key: "REVIEW", label: "Review", description: "Check it over, then send it" },
];

/** Mirrors `student_onboarding.models.AGE_OF_MAJORITY`. */
export const AGE_OF_MAJORITY = 18;

/** Mirrors `StudentOnboarding.SchoolType`. */
export const SCHOOL_TYPE_OPTIONS = [
  { value: "PUBLIC", label: "Public school" },
  { value: "PRIVATE", label: "Private school" },
  { value: "CHARTER", label: "Charter or magnet school" },
  { value: "HOMESCHOOL", label: "Homeschooled" },
  { value: "ONLINE", label: "Online school" },
  { value: "COLLEGE", label: "College or university" },
  { value: "VOCATIONAL", label: "Vocational or technical" },
  { value: "NOT_IN_SCHOOL", label: "Not in school right now" },
  { value: "OTHER", label: "Something else" },
];

/**
 * The one answer that changes what the rest of the step asks for — somebody
 * not in school is not asked which one.
 */
export const NOT_IN_SCHOOL = "NOT_IN_SCHOOL";

/** Mirrors `StudentOnboarding.Commitment`. */
export const COMMITMENT_OPTIONS = [
  { value: "LIGHT", label: "An hour or two a week" },
  { value: "REGULAR", label: "A few hours a week" },
  { value: "COMMITTED", label: "Most days" },
  { value: "FLEXIBLE", label: "It changes week to week" },
];

/** Mirrors `StudentGuardian.Relationship`. */
export const RELATIONSHIP_OPTIONS = [
  { value: "PARENT", label: "Parent" },
  { value: "STEP_PARENT", label: "Step-parent" },
  { value: "GUARDIAN", label: "Legal guardian" },
  { value: "GRANDPARENT", label: "Grandparent" },
  { value: "SIBLING", label: "Adult sibling" },
  { value: "CARER", label: "Carer or foster carer" },
  { value: "OTHER", label: "Another responsible adult" },
];

/** Mirrors `StudentDocument.DocumentType`. */
export const DOCUMENT_TYPE_OPTIONS = [
  { value: "ENROLLMENT", label: "Proof of enrollment or school ID" },
  { value: "TRANSCRIPT", label: "Transcript or report card" },
  { value: "RECOMMENDATION", label: "Letter of recommendation" },
  { value: "CERTIFICATE", label: "Certificate or award" },
  { value: "PORTFOLIO", label: "Portfolio or work sample" },
  { value: "OTHER", label: "Other" },
];

/**
 * The two that satisfy the application — `StudentDocument.QUALIFYING_TYPES`.
 *
 * Deliberately neither sibling's pair. A teacher sends a degree or a resume
 * and an advisor a licence or a resume, because each is a claim about a
 * career; a student has none to show. What places a student is evidence they
 * are at the school and in the year they said, and either kind of that is
 * enough — which of them a family can lay hands on this week differs by school
 * and by country. A letter of recommendation is welcome and never required,
 * because demanding one would quietly select for the applicants who already
 * know an adult willing to write it.
 */
export const QUALIFYING_DOCUMENT_TYPES = ["ENROLLMENT", "TRANSCRIPT"];

// Mirrors student_onboarding/validators.py, which re-exports
// teacher_onboarding's. Duplicated on purpose so the file picker can refuse a
// 200MB video before it is uploaded over a phone connection — the server still
// re-checks, and these have to move together.
export const ACCEPTED_DOCUMENT_TYPES = ".pdf,.doc,.docx,.png,.jpg,.jpeg,.webp";
export const ACCEPTED_VIDEO_TYPES = ".mp4,.webm,.mov,.m4v";
export const MAX_DOCUMENT_SIZE_MB = 10;
export const MAX_VIDEO_SIZE_MB = 200;

// Mirrors student_onboarding/services.py.
export const MIN_ABOUT_LENGTH = 60;
export const MIN_PERSONAL_STATEMENT_LENGTH = 100;
export const MAX_ABOUT_LENGTH = 2000;
export const MAX_PERSONAL_STATEMENT_LENGTH = 2000;
export const MAX_GOALS = 8;
export const MAX_DOCUMENTS = 10;
export const MAX_GUARDIANS = 4;

/**
 * What the applicant is asked to say on camera, built around the code the
 * server generated for this application.
 *
 * The sentence lives here rather than on the server because the server's job
 * is to own the code, not the wording — but the reviewer's panel reads the
 * same helper, so what the applicant was told to say and what the reviewer
 * listens for cannot drift apart.
 */
export const verificationScript = (name, code) =>
  `My name is ${name || "[your full name]"}, I'm applying to join Cool Nerdz, ` +
  `and my verification code is ${code || "…"}.`;

/**
 * The identity declaration signed on the verification step. One sentence, in
 * the first person, because it is a statement the applicant is making rather
 * than terms they are accepting — and it is kept with the moment it was made.
 */
export const IDENTITY_DECLARATION =
  "I confirm that the person in this video is me, that I recorded it for this " +
  "application, and that everything I have written and uploaded is true and my own.";

/**
 * The guardian consent line, ticked on the guardian step by an applicant under
 * eighteen.
 *
 * **It says what it really is.** A checkbox in a browser cannot tell who
 * ticked it, so this is the *applicant* saying their guardian agrees — not the
 * guardian signing anything, and the copy on the step says so in words. What
 * makes it worth having is the guardian's own email beside it, on a row the
 * server refuses to let match the applicant's own address: a reviewer can
 * write to a real adult and ask.
 */
export const GUARDIAN_CONSENT_DECLARATION =
  "I have shown this to my parent or guardian, they have read the commitments " +
  "below, and they agree to me joining Cool Nerdz. I understand the team may " +
  "email them to check.";

/**
 * The community commitment — this application's counterpart of the advisor's
 * safeguarding declaration, written from the other side of the same
 * relationship.
 *
 * An advisor promises how they will behave towards a young person; this is
 * what a young person promises in a place full of other people's children.
 * Each line exists because of a specific way that goes wrong, and every one of
 * them is the course catalog's own teaching in the first person:
 *
 * - the first is **CN-109 and CN-210's** notice-get-away-tell, and the reason
 *   it leads: a child's own judgement is never the last line of defence, which
 *   is why it names telling an adult rather than handling it;
 * - the second is **CN-103 and STU-307** together — the distinction between
 *   loyalty and complicity, and the reason "don't be a snitch" is named rather
 *   than left to be inferred, because those are the exact words used to
 *   pressure a young person into covering for somebody;
 * - the third is **COH-103's** rule read from the student's side: what makes
 *   closeness safe is that it is never private, so a conversation that moves
 *   off the platform is the thing to tell an adult about;
 * - the fourth is **CN-205, CN-409 and STU-304** — conflict and bullying are
 *   different things, and nobody is asked to mediate the second;
 * - the fifth is **CN-306, CN-307 and CN-208's** honesty rule, which is now
 *   checkable: the work is theirs and the documents are real;
 * - the last is the financial, legal and medical disclaimer every LS, STU, ENT
 *   and CN money course carries, in the first person — information rather than
 *   regulated advice, routed to a professional in the reader's own country,
 *   with a guardian involved where they are a minor.
 *
 * They are shown in full on the step and again in the reviewer's panel, so an
 * admin approving somebody can see exactly what was agreed to.
 */
export const CONDUCT_COMMITMENTS = [
  "If anything here ever makes me uncomfortable, or I'm worried about my own safety or somebody else's, I'll tell a trusted adult or the Cool Nerdz team. I won't try to sort it out on my own, and I know I never have to be sure before I say something.",
  "Looking out for someone is not the same as covering for them. If a friend here is being hurt, or is at risk of hurting themselves, telling an adult is the loyal thing to do — not a betrayal.",
  "I'll keep conversations with teachers, advisors and other students on the platform. If an adult here asks to talk to me privately somewhere else, or asks me to keep something from my parents, I'll tell a trusted adult.",
  "I'll treat everybody here with respect, including people I disagree with. I won't bully, harass or pile on, and if I see it happening I'll report it rather than join in.",
  "The work I submit will be my own, and everything on this application is true. I know the documents I upload are checked.",
  "Teachers and advisors here give me information and perspective, not regulated advice. For anything to do with money, contracts, the law or my health, I'll bring in my parent or guardian and a qualified professional in my own country before I act on it.",
];

/** The line the applicant ticks under the commitments above. */
export const CONDUCT_DECLARATION =
  "I've read these and I agree to be this kind of person here.";

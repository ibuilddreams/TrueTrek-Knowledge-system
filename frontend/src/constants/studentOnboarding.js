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
    description:
      "A grown-up we can reach, and their ID and face if you're under 18",
  },
  {
    key: "DOCUMENTS",
    label: "Your ID",
    description: "Front and back — only if you're 18 or over",
  },
  {
    key: "VERIFICATION",
    label: "Identity & commitment",
    description: "Face video checked against your ID, and how we treat each other",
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

/**
 * What the documents step offers — `StudentDocument.DocumentType`, cut to the
 * one kind the application actually asks for (Dec 2026).
 *
 * The education types still exist on the model, because applications already
 * hold rows carrying them and a reviewer must not read a blank label over a
 * real upload. They are not offered here, because they are not asked for: the
 * question this application answers is whether the applicant is who they say
 * they are, not whether they are enrolled somewhere — which they have already
 * told us, and which a school record from another country proves to nobody
 * reading it.
 */
export const DOCUMENT_TYPE_OPTIONS = [
  { value: "GOVERNMENT_ID", label: "Government ID or driver's license" },
];

/**
 * What satisfies the one document requirement —
 * `StudentDocument.QUALIFYING_TYPES`.
 *
 * **And only an applicant over `AGE_OF_MAJORITY` is asked for it.** A minor
 * has no government ID, so the identifiable adult behind them carries that
 * half of the evidence instead (`StudentGuardian.id_document`) and the child
 * is asked for no document at all. The two cases are mutually exclusive on
 * the server as well — see `student_onboarding/services.missing_requirements`.
 */
export const QUALIFYING_DOCUMENT_TYPES = ["GOVERNMENT_ID"];

/**
 * Who issued the ID — a dropdown rather than a typed line since Dec 2026.
 *
 * It is a short, knowable list here in a way it is not on the other two
 * applications, which is why only this one gets it. A teacher's "Institution"
 * is any university on earth and an advisor's is any professional register,
 * neither of which can be enumerated; a US government ID or driver's license
 * comes from a state DMV, a territory's, or one of three federal issuers, and
 * `COUNTRY_OPTIONS` above says who this programme is for. Typed free, the
 * same state arrived as "GA", "Georgia", "State of Georgia" and "georgia",
 * which a reviewer reads four different ways and nothing can ever be grouped
 * by.
 *
 * The **value is the label**: what is stored is the prose a reviewer reads on
 * the row, so nothing has to be translated back, and an application saved
 * before this list existed keeps exactly what it was given.
 *
 * The form appends its own **"Somewhere else"** entry below these, and that
 * escape hatch is deliberate: an ID issued abroad, by a tribal nation or by a
 * state agency this list does not name is a real document, and a list with no
 * way out would make an applicant holding one pick a state that did not issue
 * it. Choosing it reveals a text field, and what is saved is what they type
 * there.
 */
export const ID_ISSUER_GROUPS = [
  {
    label: "State or territory",
    options: [
      "Alabama",
      "Alaska",
      "Arizona",
      "Arkansas",
      "California",
      "Colorado",
      "Connecticut",
      "Delaware",
      "District of Columbia",
      "Florida",
      "Georgia",
      "Hawaii",
      "Idaho",
      "Illinois",
      "Indiana",
      "Iowa",
      "Kansas",
      "Kentucky",
      "Louisiana",
      "Maine",
      "Maryland",
      "Massachusetts",
      "Michigan",
      "Minnesota",
      "Mississippi",
      "Missouri",
      "Montana",
      "Nebraska",
      "Nevada",
      "New Hampshire",
      "New Jersey",
      "New Mexico",
      "New York",
      "North Carolina",
      "North Dakota",
      "Ohio",
      "Oklahoma",
      "Oregon",
      "Pennsylvania",
      "Rhode Island",
      "South Carolina",
      "South Dakota",
      "Tennessee",
      "Texas",
      "Utah",
      "Vermont",
      "Virginia",
      "Washington",
      "West Virginia",
      "Wisconsin",
      "Wyoming",
      "American Samoa",
      "Guam",
      "Northern Mariana Islands",
      "Puerto Rico",
      "U.S. Virgin Islands",
    ],
  },
  {
    label: "Issued federally",
    options: [
      "U.S. Department of State (passport)",
      "U.S. Department of Defense (military ID)",
      "U.S. Citizenship and Immigration Services",
    ],
  },
];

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
export const MAX_ABOUT_LENGTH = 2000;
export const MAX_PERSONAL_STATEMENT_LENGTH = 2000;
export const MAX_GOALS = 8;
export const MAX_DOCUMENTS = 10;
export const MAX_GUARDIANS = 4;

/**
 * Phone numbers live in **`lib/phone.js`**, not here, and this note is where
 * somebody would come looking for them.
 *
 * They are the one answer on this application with a shape rather than a
 * list: a US number, ten national digits behind a `+1` the field supplies
 * itself, which is `student_onboarding.services.PHONE_NUMBER_DIGITS` (11)
 * counted from the other end. That module owns the parsing, the grouping and
 * the two questions anything here asks — is this finished, and what is
 * stored — and `PhoneNumberField` is the input built on it.
 */

/**
 * The countries the application may be filled in from, and the states inside
 * the one it offers — both from **`data/usStates.js`**, which is where they
 * now live, because the store checkout asks the same two questions and two
 * lists of the United States would be two lists to keep in step.
 *
 * Re-exported here rather than moved outright so the steps and the summary
 * keep importing their answers from one module. That file also owns the rule
 * these selects follow about an answer that is no longer on the list: it is
 * carried through as its own option rather than leaving a select silently
 * showing nothing over a country or a state the application really holds —
 * the same rule the grade and pathway selects follow.
 *
 * A state is stored as its two-letter code ("GA"); `usStateName` is what
 * turns it back into something a reviewer reads.
 */
export { COUNTRY_OPTIONS, stateOptions, usStateName } from "@/data/usStates";

/**
 * How far ahead "when you expect to finish" may be, from this year.
 *
 * Mirrors `student_onboarding.services.MAX_GRADUATION_YEARS_AHEAD`: a
 * grade-one pupil is a decade off finishing, so "next year" is nowhere near
 * enough headroom.
 */
export const MAX_GRADUATION_YEARS_AHEAD = 15;

/** The years that dropdown offers, this year first. */
export const graduationYearOptions = (from = new Date().getFullYear()) =>
  Array.from({ length: MAX_GRADUATION_YEARS_AHEAD + 1 }, (_, index) => from + index);

/**
 * What an applicant is focused on right now.
 *
 * A list rather than free text since Dec 2026, and it has to span **all six
 * audiences this catalog is written for** — the athlete, the student who
 * plays no sport, the parent's child, the founder, the Cool Nerdz academy's
 * reader and the adult band's. "Something else" is last and is a real answer,
 * because no list of twenty covers the next applicant and forcing one would
 * collect a wrong answer rather than no answer.
 */
export const FOCUS_OPTIONS = [
  "A sport I compete in",
  "Getting recruited",
  "School work and grades",
  "Test prep (SAT, ACT or similar)",
  "College applications",
  "A subject I want to go deeper in",
  "STEM, coding or engineering",
  "Music, art or performing",
  "Writing or media",
  "A business I'm starting",
  "A job or an internship",
  "Building my personal brand",
  "Money and budgeting",
  "Leadership or coaching others",
  "Public speaking and communication",
  "Confidence and mindset",
  "Time management and study habits",
  "Life skills and independence",
  "A career change",
  "Figuring out what's next",
  "Something else",
];

/**
 * The goals an applicant may pick, and the reason this is a list at all.
 *
 * It used to be a free-text tag input, which produced one spelling of the
 * same goal per applicant and nothing a reviewer or the catalog could read
 * across. These are written as the applicant would say them, span the six
 * audiences, and map onto the pathways the catalog actually publishes —
 * `MAX_GOALS` of them, because a list of eight priorities is a list of none.
 */
export const GOAL_OPTIONS = [
  "Get recruited",
  "Get a scholarship",
  "Get into a college I want",
  "Raise my grades",
  "Do better on a big test",
  "Get stronger or fitter",
  "Come back from an injury",
  "Handle pressure better",
  "Stop procrastinating",
  "Build better study habits",
  "Manage my own money",
  "Get my first job",
  "Start a business",
  "Make money from something I'm good at",
  "Build my personal brand",
  "Grow an audience the right way",
  "Understand NIL and contracts",
  "Learn to say no",
  "Be a better teammate",
  "Lead a team or a group",
  "Speak in public without freezing",
  "Make friends and handle conflict",
  "Look after my mental health",
  "Plan what happens after sport or school",
  "Be more independent",
  "Figure out what I actually want",
];

/**
 * Why somebody is applying.
 *
 * A dropdown since Dec 2026, replacing a hundred-character essay. The essay
 * was the right question for an adult professional and the wrong one here:
 * this application is frequently filled in by a nine-year-old, often on a
 * phone, and a minimum word count was turning "why are you here" into a
 * writing test that selected for the applicants who are already good at
 * writing. The reasons below are the real ones, and `about` on step one is
 * still where somebody writes in their own words if they want to.
 */
export const APPLICATION_REASON_OPTIONS = [
  "I want to get better at my sport and what comes with it",
  "I want help getting recruited or into a college",
  "I want to do better at school",
  "I want to learn things school doesn't teach",
  "I want to start or grow a business",
  "I want to learn how to handle money",
  "I want to build my brand the right way",
  "I want to be more confident and handle pressure",
  "I want to work out what to do next",
  "I'm going through a big change and want support",
  "A parent, coach or teacher suggested it",
  "A friend or teammate is here",
];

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
 * The line the **adult themselves** ticks, on their own entry (Dec 2026).
 *
 * Deliberately separate from `GUARDIAN_CONSENT_DECLARATION` above, and the
 * difference is the whole point: that one is the *applicant* saying their
 * guardian agrees, and a checkbox in a browser cannot tell who ticked it.
 * This one is written in the adult's own voice, sits on the adult's own row
 * beside the adult's own photo ID, and is addressed to the person filling the
 * form in — which, for a minor, the step says plainly should be the parent
 * sitting beside them.
 *
 * It is the first person for the same reason the advisor application's
 * safeguarding commitment and this application's conduct commitment are: a
 * statement somebody is making, not terms they are accepting.
 */
export const GUARDIAN_IDENTITY_DECLARATION =
  "I am this applicant's parent or guardian. The ID I am attaching is mine, " +
  "the details above are correct, and I agree to the Cool Nerdz team " +
  "contacting me about this application.";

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

/**
 * Advisor onboarding — the vocabulary shared by the applicant's wizard and the
 * admin's review queue.
 *
 * Every value here mirrors `advisor_onboarding.models` on the backend, exactly
 * as `constants/teacherOnboarding.js` mirrors its own app. Labels live beside
 * the values rather than being derived from them because the backend's
 * `*_display` strings only reach the UI on rows it has already returned, and a
 * dropdown has to render its options before anything is saved.
 *
 * **The one list that is deliberately absent is the advisory specialities.**
 * Those are derived server-side from the live council roster
 * (`advisor_onboarding/categories.py` ← `advisor/council.py`) and fetched from
 * `/advisor-onboarding/categories/`, because a seat the client adds to the
 * council has to become applicable without a frontend release — and a second
 * copy here would be the thing that fell behind it.
 */

export const APPLICATION_STATUS = {
  DRAFT: "DRAFT",
  SUBMITTED: "SUBMITTED",
  UNDER_REVIEW: "UNDER_REVIEW",
  CHANGES_REQUESTED: "CHANGES_REQUESTED",
  APPROVED: "APPROVED",
  REJECTED: "REJECTED",
};

/**
 * How an application came to exist — mirrors `AdvisorOnboarding.Origin`.
 *
 * It is not decoration: `SIGNUP` is an account that exists only because
 * somebody asked to join the council, and holding that application is what
 * keeps them out of the Faculty Portal until it is approved. `EXISTING_TEACHER`
 * is a teacher who is already here asking for an extra capability — their
 * application gates nothing, so the portal, the rail and their courses are
 * untouched while it is read, and the server says so by answering
 * `requires_onboarding: false` for it.
 */
export const APPLICATION_ORIGIN = {
  SIGNUP: "SIGNUP",
  EXISTING_TEACHER: "EXISTING_TEACHER",
};

/** Statuses the applicant may still edit in — matches `EDITABLE_STATUSES`. */
export const EDITABLE_STATUSES = [
  APPLICATION_STATUS.DRAFT,
  APPLICATION_STATUS.CHANGES_REQUESTED,
];

/**
 * The six steps, and the one line each of them is described by on the rail.
 *
 * `description` is part of the design's application layout: the rail is a
 * contents page rather than a progress bar, so a step that says only
 * "Identity" leaves the applicant to guess what it will ask them for.
 */
export const ONBOARDING_STEPS = [
  {
    key: "PROFILE",
    label: "Profile",
    description: "Who you are and what you do now",
  },
  {
    key: "EXPERTISE",
    label: "Speciality",
    description: "The seat you want and what you can answer",
  },
  {
    key: "PRACTICE",
    label: "Where you practice",
    description: "Your firm, practice or company — somewhere checkable",
  },
  {
    key: "CREDENTIALS",
    label: "Documents",
    description: "Your professional licence or your resume",
  },
  {
    key: "VERIFICATION",
    label: "Identity & safeguarding",
    description: "A short video, and how you work with young people",
  },
  { key: "REVIEW", label: "Review", description: "Check it over, then send it" },
];

export const QUALIFICATION_OPTIONS = [
  { value: "HIGH_SCHOOL", label: "High School Diploma" },
  { value: "ASSOCIATE", label: "Associate Degree" },
  { value: "BACHELORS", label: "Bachelor's Degree" },
  { value: "MASTERS", label: "Master's Degree" },
  { value: "DOCTORATE", label: "Doctorate" },
  { value: "PROFESSIONAL", label: "Professional Qualification" },
  { value: "OTHER", label: "Other" },
];

/** Mirrors `AdvisorOnboarding.Availability`. */
export const AVAILABILITY_OPTIONS = [
  { value: "LIGHT", label: "An hour or two a month" },
  { value: "REGULAR", label: "A few hours a month" },
  { value: "COMMITTED", label: "A few hours a week" },
  { value: "FLEXIBLE", label: "As and when I am needed" },
];

/** Mirrors `AdvisorCredential.CredentialType`. */
export const CREDENTIAL_TYPE_OPTIONS = [
  { value: "LICENSE", label: "Professional licence or registration" },
  { value: "RESUME", label: "Resume / CV" },
  { value: "DEGREE", label: "Degree" },
  { value: "CERTIFICATION", label: "Certification" },
  { value: "BACKGROUND_CHECK", label: "Background check" },
  { value: "AWARD", label: "Award" },
  { value: "OTHER", label: "Other" },
];

/**
 * The two that satisfy the application — `AdvisorCredential.QUALIFYING_TYPES`.
 *
 * Deliberately **not** the teacher application's degree-or-resume. What makes
 * somebody worth asking about contracts, tax or an injury is either a
 * regulator vouching for them right now or a career that shows the work; a
 * degree awarded twenty years ago says neither, so it is read and cannot stand
 * alone. A background check is welcome and never required — what one is
 * called, who may run it and whether an advisor needs one at all differ by
 * country, profession and governing body.
 */
export const QUALIFYING_CREDENTIAL_TYPES = ["LICENSE", "RESUME"];

/**
 * The years the documents' "Year awarded" and the practice's "Since"
 * dropdowns offer.
 *
 * Re-exported from the teacher application rather than copied, unlike the
 * upload limits above: the floor is the same 1950 in all three serializers,
 * the rule is arithmetic rather than a list of labels, and the form these
 * feed (`CredentialUploadForm`) is itself shared — so a second copy here
 * would only be a second thing to keep in step. `advisor_onboarding` →
 * `teacher_onboarding` is the one-way edge the backend already runs.
 */
export { MIN_CREDENTIAL_YEAR, credentialYearOptions } from "./teacherOnboarding";

/** Mirrors `AdvisorPractice.PracticeType`. */
export const PRACTICE_TYPE_OPTIONS = [
  { value: "FIRM", label: "Professional firm or practice" },
  { value: "SELF_EMPLOYED", label: "My own practice or consultancy" },
  { value: "COMPANY", label: "A company I work for" },
  { value: "FOUNDER", label: "A business I founded" },
  { value: "NONPROFIT", label: "Nonprofit or charity" },
  { value: "PUBLIC_SECTOR", label: "Public sector or government" },
  { value: "ACADEMIA", label: "University or research" },
  { value: "SPORTS_ORG", label: "Club, team or sports organisation" },
  { value: "OTHER", label: "Somewhere else" },
];

/**
 * What the applicant does at the place they practice — the "Your role there"
 * dropdown.
 *
 * A list rather than free typing so the commonest answer is a tap, and so a
 * reviewer reading a queue meets the same dozen words rather than a dozen
 * spellings of each of them. `AdvisorPractice.role` is still a plain
 * `CharField`, and what is stored is the string picked here, so entries made
 * before this list existed still read back exactly as they were typed —
 * there is deliberately **no** code mirrored on the server, because this is
 * a convenience for the person filling the form rather than a rule about
 * what a role may be.
 *
 * Which is also why `OTHER_PRACTICE_ROLE` is not optional. This council
 * spans law, finance, medicine, coaching, business and academia, and a fixed
 * list that cannot spell a real job refuses a whole profession for the wrong
 * reason — the rule `AdvisorPractice` is built around. Picking it reveals a
 * text field and what is stored is whatever was typed there, never the
 * sentinel.
 *
 * The entries describe the **position** rather than the profession: the kind
 * of place is asked beside this one and the speciality on the step before, so
 * a list of job titles here would be a third way of asking the same thing.
 */
export const PRACTICE_ROLE_OPTIONS = [
  { value: "Founder", label: "Founder" },
  { value: "Owner", label: "Owner" },
  { value: "Partner", label: "Partner" },
  { value: "Principal", label: "Principal" },
  { value: "Executive (CEO, CFO, COO)", label: "Executive (CEO, CFO, COO)" },
  { value: "Director", label: "Director" },
  { value: "Head of department", label: "Head of department" },
  { value: "Manager", label: "Manager" },
  { value: "Consultant", label: "Consultant" },
  { value: "Advisor", label: "Advisor" },
  { value: "Associate", label: "Associate" },
  { value: "Practitioner", label: "Practitioner" },
  { value: "Specialist", label: "Specialist" },
  { value: "Coach", label: "Coach" },
  { value: "Agent", label: "Agent" },
  { value: "Professor or lecturer", label: "Professor or lecturer" },
  { value: "Board member or trustee", label: "Board member or trustee" },
  { value: "Volunteer", label: "Volunteer" },
];

/**
 * The value the role dropdown reveals a text field for. A sentinel rather
 * than a real answer: it is never sent to the server, which receives whatever
 * was typed in its place.
 */
export const OTHER_PRACTICE_ROLE = "__OTHER__";

// Mirrors advisor_onboarding/validators.py, which re-exports
// teacher_onboarding's. Duplicated on purpose so the file picker can refuse a
// 200MB video before it is uploaded over a phone connection — the server still
// re-checks, and these have to move together.
export const ACCEPTED_DOCUMENT_TYPES = ".pdf,.doc,.docx,.png,.jpg,.jpeg,.webp";
export const ACCEPTED_VIDEO_TYPES = ".mp4,.webm,.mov,.m4v";
export const MAX_DOCUMENT_SIZE_MB = 10;
export const MAX_VIDEO_SIZE_MB = 200;

// Mirrors advisor_onboarding/services.py.
export const MIN_BIO_LENGTH = 100;
export const MIN_ADVISORY_STATEMENT_LENGTH = 120;
export const MAX_BIO_LENGTH = 4000;
export const MAX_ADVISORY_STATEMENT_LENGTH = 2000;
export const MAX_EXPERTISE_ITEMS = 12;
export const MAX_CREDENTIALS = 10;
export const MAX_PRACTICES = 8;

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
  `My name is ${name || "[your full name]"}, I am applying to join the Cool Nerds ` +
  `advisory council, and my verification code is ${code || "…"}.`;

/**
 * The identity declaration signed on the verification step. One sentence, in
 * the first person, because it is a statement the applicant is making rather
 * than terms they are accepting — and it is kept with the moment it was made.
 */
export const IDENTITY_DECLARATION =
  "I confirm that the person in this video is me, that I recorded it for this " +
  "application, and that the documents and practice details I have added are my own.";

/**
 * The safeguarding commitment — the requirement a teacher is never asked for,
 * and the reason this is a separate application rather than a checkbox on
 * theirs.
 *
 * A teacher works through recorded material and a classroom roster. An advisor
 * sits alone with one young person on video and answers questions about their
 * money, their contracts, their health or their family. Each line below is a
 * rule that exists because of a specific way that goes wrong, and none of them
 * is boilerplate:
 *
 * - the first keeps the conversation somewhere the platform can see, which is
 *   the single most load-bearing rule in the course catalog's own coaching
 *   material (COH-103): what makes closeness safe is that it is never private;
 * - the second is COH-108 and COH-109's routing rule — recognise and hand
 *   over, never investigate, and never promise secrecy, because a promise kept
 *   is how a disclosure stops;
 * - the third is why an advisory seat is not a sales channel, and it is the
 *   warning sign the catalog's own money courses teach students to look for;
 * - the fourth is the financial and legal disclaimer every LS, STU, ENT and CN
 *   money course carries, in the first person: information rather than
 *   regulated advice, routed to the reader's own country's professional, with
 *   a guardian involved where they are a minor;
 * - the last two are the privacy half of the same duty, including BM-204 and
 *   ENT-411's absolute rule about images.
 *
 * They are shown in full on the step and again in the reviewer's panel, so an
 * admin approving somebody can see exactly what they agreed to.
 */
export const SAFEGUARDING_COMMITMENTS = [
  "I will meet students on this platform and keep our conversations here. I will not move a conversation with a student onto a private channel, and I will not contact a student outside it.",
  "If a student tells me about harm, danger, or anything that makes me worried for their safety, I will tell the Cool Nerds team the same day. I will not investigate it myself, and I will never promise a student that I will keep something like that secret.",
  "I will not use a meeting to sell, recruit, or introduce a student to a product, a service, or a business of mine or anybody else's.",
  "I give information and perspective, not regulated advice. Where a question needs a lawyer, an accountant, a licensed financial professional, or a doctor in the student's own country, I will say so and point them there — and where the student is a minor, I will tell them to bring a parent or guardian in.",
  "I will keep what a student tells me private, except where the second commitment applies.",
  "I will not record a meeting, photograph a student, or share anything that identifies them.",
];

/** The line the applicant ticks under the commitments above. */
export const SAFEGUARDING_DECLARATION =
  "I have read these commitments and I agree to work this way with every student I meet.";

/**
 * Where somebody is, asked the same way on all three applications.
 *
 * Re-exported from `data/usStates.js` rather than listed again, so one
 * spelling of the country and one list of states serve the student, teacher
 * and advisor forms and an admin reads the same values across three queues.
 *
 * **None of this is a timezone**, and on this application that distinction is
 * the one worth keeping: an advisor's availability windows are wall-clock
 * times on the programme's single clock (`lib/datetime.js`, US Eastern), so
 * the country tells a reviewer whereabouts somebody is and decides nothing
 * about how their hours are read. See `advisor.models.AdvisorAvailability`.
 */
export { COUNTRY_OPTIONS, stateOptions, usStateName } from "@/data/usStates";

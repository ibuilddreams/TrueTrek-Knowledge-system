/**
 * Teacher onboarding — the vocabulary shared by the teacher's wizard and the
 * admin's review queue.
 *
 * Every value here mirrors `teacher_onboarding.models` on the backend. Labels
 * live beside the values rather than being derived from them because the
 * backend's own `*_display` strings only reach the UI on rows it has already
 * returned, and a dropdown has to render its options before anything is saved.
 */

export const APPLICATION_STATUS = {
  DRAFT: "DRAFT",
  SUBMITTED: "SUBMITTED",
  UNDER_REVIEW: "UNDER_REVIEW",
  CHANGES_REQUESTED: "CHANGES_REQUESTED",
  APPROVED: "APPROVED",
  REJECTED: "REJECTED",
};

export const APPLICATION_STATUS_LABELS = {
  [APPLICATION_STATUS.DRAFT]: "Draft",
  [APPLICATION_STATUS.SUBMITTED]: "Submitted",
  [APPLICATION_STATUS.UNDER_REVIEW]: "Under Review",
  [APPLICATION_STATUS.CHANGES_REQUESTED]: "Changes Requested",
  [APPLICATION_STATUS.APPROVED]: "Approved",
  [APPLICATION_STATUS.REJECTED]: "Rejected",
};

/** Statuses the teacher may still edit in — matches `EDITABLE_STATUSES`. */
export const EDITABLE_STATUSES = [
  APPLICATION_STATUS.DRAFT,
  APPLICATION_STATUS.CHANGES_REQUESTED,
];

/**
 * The six steps, and the one line each of them is described by on the rail.
 *
 * `description` is part of the design's application layout (`new-design.html`,
 * the `.apsteps` list): the rail is a contents page rather than a progress
 * bar, so a step that says only "Identity" leaves the applicant to guess
 * what it will ask them for.
 */
export const ONBOARDING_STEPS = [
  { key: "PROFILE", label: "Profile", description: "Who you are and how long you have taught" },
  { key: "EXPERTISE", label: "Expertise", description: "Your subjects and how you teach them" },
  { key: "TEACHING", label: "Where you teach", description: "Udemy, a school, anywhere we can see you" },
  { key: "CREDENTIALS", label: "Documents", description: "Your degree certificate or your resume" },
  { key: "VERIFICATION", label: "Identity", description: "A short video and your declaration" },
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

export const CREDENTIAL_TYPE_OPTIONS = [
  { value: "DEGREE", label: "Degree" },
  { value: "RESUME", label: "Resume / CV" },
  { value: "CERTIFICATION", label: "Certification" },
  { value: "LICENSE", label: "Teaching Licence" },
  { value: "AWARD", label: "Award" },
  { value: "OTHER", label: "Other" },
];

/**
 * The two that satisfy the application — `TeacherCredential.QUALIFYING_TYPES`.
 * A certification or an award is worth attaching and is not evidence of the
 * same thing: one says somebody was taught, the other says where they have
 * worked, and an application carrying neither cannot be placed at all.
 */
export const QUALIFYING_CREDENTIAL_TYPES = ["DEGREE", "RESUME"];

/**
 * Where they teach now — `TeachingPlatform.Platform`, split the way the
 * server validates them. An **online** entry must carry a profile link,
 * because opening it is how a reviewer checks the claim against something
 * the applicant does not control; anywhere **offline** rarely has a profile
 * page, so the organisation is what is required there instead.
 */
export const TEACHING_PLATFORM_OPTIONS = [
  { value: "UDEMY", label: "Udemy", online: true },
  { value: "COURSERA", label: "Coursera", online: true },
  { value: "SKILLSHARE", label: "Skillshare", online: true },
  { value: "TEACHABLE", label: "Teachable / Kajabi", online: true },
  { value: "OUTSCHOOL", label: "Outschool", online: true },
  { value: "TUTORING_SITE", label: "Preply / italki / Wyzant", online: true },
  { value: "YOUTUBE", label: "YouTube", online: true },
  { value: "ONLINE_OTHER", label: "Another online platform", online: true },
  { value: "SCHOOL", label: "School", online: false },
  { value: "COLLEGE", label: "College or university", online: false },
  { value: "PRIVATE_TUTORING", label: "Private tutoring", online: false },
  { value: "OTHER", label: "Somewhere else", online: false },
];

/** Mirrors `TeachingPlatform.ONLINE_PLATFORMS`. */
export const ONLINE_TEACHING_PLATFORMS = TEACHING_PLATFORM_OPTIONS.filter(
  (option) => option.online,
).map((option) => option.value);

export const isOnlineTeachingPlatform = (value) =>
  ONLINE_TEACHING_PLATFORMS.includes(value);

// Mirrors teacher_onboarding/validators.py. Duplicated on purpose so the file
// picker can refuse a 200MB video before it is uploaded over a phone
// connection — the server still re-checks, and these two have to move together.
export const ACCEPTED_DOCUMENT_TYPES = ".pdf,.doc,.docx,.png,.jpg,.jpeg,.webp";
export const ACCEPTED_VIDEO_TYPES = ".mp4,.webm,.mov,.m4v";
export const MAX_DOCUMENT_SIZE_MB = 10;
export const MAX_VIDEO_SIZE_MB = 200;

// Mirrors teacher_onboarding/services.py.
export const MIN_BIO_LENGTH = 100;
export const MIN_TEACHING_STATEMENT_LENGTH = 80;
export const MAX_BIO_LENGTH = 4000;
export const MAX_TEACHING_STATEMENT_LENGTH = 2000;
export const MAX_EXPERTISE_ITEMS = 12;
export const MAX_CREDENTIALS = 10;
export const MAX_TEACHING_PLATFORMS = 8;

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
  `My name is ${name || "[your full name]"}, I am applying to teach at Cool Nerds, ` +
  `and my verification code is ${code || "…"}.`;

/**
 * The declaration signed on the identity step. One sentence, in the first
 * person, because it is a statement the applicant is making rather than terms
 * they are accepting — and it is kept with the moment it was made.
 */
export const IDENTITY_DECLARATION =
  "I confirm that the person in this video is me, that I recorded it for this " +
  "application, and that the documents and teaching profiles I have added are my own.";

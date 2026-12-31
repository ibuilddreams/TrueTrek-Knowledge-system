/**
 * The switches on an exam integrity policy, as a teacher reads them.
 *
 * One list, rendered by one panel in both portals — the convention
 * `components/features/final-exam/` sets, and for the same reason: the form
 * has to match one server rule, and two copies of it are how the two drift.
 *
 * Read the screenshot line carefully before editing it. It says *detect*
 * and it means detect: no browser can block a screenshot, and a phone
 * pointed at the screen defeats anything that could. A teacher who believes
 * this switch stops screenshots will set an exam on that belief, so the
 * label must never become "Block screenshots".
 */
export const EXAM_POLICY_FIELDS = [
  {
    name: "require_screen_recording",
    label: "Record the student's screen",
    hint: "They're asked to share their whole screen before the paper opens. Billed as storage, not per minute.",
  },
  {
    name: "block_copy_paste",
    label: "Block copy, paste and right-click",
    hint: "Genuinely enforced by the browser, along with cut and print.",
  },
  {
    name: "detect_screenshots",
    label: "Detect screenshot shortcuts",
    hint: "Screenshots can't be blocked by any website. This notices the shortcuts it can see and logs them.",
  },
  {
    name: "blur_on_focus_loss",
    label: "Hide the paper when they switch away",
    hint: "The single most effective measure here — what a screenshot taken from another window captures is a blank panel.",
  },
  {
    name: "require_student_consent",
    label: "Ask the student to agree first",
    hint: "They read what the exam does and accept before it opens.",
  },
  {
    name: "require_guardian_consent",
    label: "Ask a parent or guardian for under-18s",
    hint: "Emailed to the adult on their application. Adults, and students with no application on file, are unaffected.",
  },
  {
    name: "notify_student",
    label: "Tell the student when they're flagged",
    hint: "In the portal, once the warning threshold is crossed.",
  },
  {
    name: "notify_guardians",
    label: "Email home when they're flagged",
    hint: "A minor's guardians, and the student. An adult student's exam is never reported to a third party.",
  },
  {
    name: "notify_instructors",
    label: "Notify this course's teachers",
    hint: "Everybody teaching the course, once per sitting.",
  },
];

/** What a quiz with no policy row starts from when somebody switches it on. */
export const DEFAULT_EXAM_POLICY = {
  is_enabled: true,
  require_screen_recording: true,
  block_copy_paste: true,
  detect_screenshots: true,
  blur_on_focus_loss: true,
  require_student_consent: true,
  require_guardian_consent: true,
  warning_threshold: 3,
  // 0 means never, and it is the default deliberately: ending somebody's
  // exam automatically is a punishment handed out by a heuristic that
  // cannot tell a cheat from a misfiring laptop.
  auto_submit_threshold: 0,
  notify_student: true,
  notify_guardians: true,
  notify_instructors: true,
};

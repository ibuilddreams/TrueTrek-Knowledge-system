import {
  ClipboardX,
  Eye,
  EyeOff,
  MonitorPlay,
  Printer,
  ScanLine,
} from "lucide-react";

/**
 * What a supervised exam actually does, in the student's own words.
 *
 * **One list, read by the consent panel, the running banner and the
 * guardian's page**, so what somebody agrees to and what they are then told
 * is happening cannot drift apart. The wording is the feature as much as
 * the code is: a student who does not know the paper is recorded has not
 * consented to it.
 *
 * Each rule carries **two voices and that is why they live together**. The
 * student reads second person, because it is about them — "your screen",
 * "when you hand in". The parent reads third person, because it is about
 * their child; given the student's wording verbatim, a parent opening the
 * consent email is told *their own* screen will be recorded, which is both
 * wrong and alarming. Keeping the pair in one object is what stops somebody
 * editing one voice and leaving the other saying something else.
 *
 * Note what the screenshot line says and does not say. It is *detected*,
 * not blocked — no browser can block one, and a phone pointed at the screen
 * defeats anything that could, so the copy says "we'll know" rather than
 * "you can't". Promising the block would be a lie a teacher might set an
 * exam on.
 */
export const EXAM_RULES = [
  {
    key: "require_screen_recording",
    icon: MonitorPlay,
    title: "Your screen is recorded",
    detail:
      "You'll be asked to share your whole screen. The recording covers this exam only and stops when you hand in.",
    guardianTitle: "Their screen is recorded",
    guardianDetail:
      "They're asked to share their whole screen. The recording covers this exam only and stops when they hand in.",
  },
  {
    key: "block_copy_paste",
    icon: ClipboardX,
    title: "Copy and paste are switched off",
    detail: "So are cut, right-click and printing, for as long as the exam is open.",
    guardianTitle: "Copy and paste are switched off",
    guardianDetail: "So are cut, right-click and printing, for as long as the exam is open.",
  },
  {
    key: "detect_screenshots",
    icon: ScanLine,
    title: "Screenshots are noticed",
    detail:
      "We can't stop a screenshot, and we don't pretend to — but we can tell when one is taken, and your teacher sees it.",
    guardianTitle: "Screenshots are noticed",
    guardianDetail:
      "We can't stop a screenshot, and we don't pretend to — but we can tell when one is taken, and their teacher sees it.",
  },
  {
    key: "blur_on_focus_loss",
    icon: EyeOff,
    title: "The paper hides if you switch away",
    detail:
      "Leave this tab or window and the questions are covered until you come back. Leaving is recorded.",
    guardianTitle: "The paper hides if they switch away",
    guardianDetail:
      "If they leave the exam tab or window the questions are covered until they come back. Leaving is recorded.",
  },
];

/** The lines that apply to one policy, in the order above. */
export function rulesFor(policy) {
  if (!policy) return [];
  return EXAM_RULES.filter((rule) => policy[rule.key]);
}

/**
 * What is deliberately *not* collected, said out loud.
 *
 * A consent notice that lists only what is taken reads as a threat and
 * answers the wrong question — the one a thirteen-year-old and their parent
 * are actually asking is whether somebody is watching them in their bedroom.
 */
export const EXAM_NON_COLLECTION = [
  {
    icon: Eye,
    text: "No camera and no microphone — we never see or hear you.",
    guardianText: "No camera and no microphone — we never see or hear them.",
  },
  {
    icon: Printer,
    text: "Nobody watches live. The recording is only opened if a question is raised about this paper.",
    guardianText:
      "Nobody watches live. The recording is only opened if a question is raised about this paper.",
  },
];

/** The title and detail for one audience. Defaults to the student's. */
export function ruleVoice(rule, { forGuardian = false } = {}) {
  if (!forGuardian) return { title: rule.title, detail: rule.detail };
  return {
    title: rule.guardianTitle || rule.title,
    detail: rule.guardianDetail || rule.detail,
  };
}

// The client's three course types, in the one place every surface reads them
// from — the shape `lib/courseLevel.js` set for the difficulty pill.
//
// These mirror `courses.Course.DeliveryMode` on the backend: the values are
// the API's own, and `SELF_PACED` is both the server default and what every
// course in the catalog was before the field existed. The list is held here
// rather than fetched because it is a fixed set of three that only changes
// with a migration — exactly how `DIFFICULTY_OPTIONS` is handled in the course
// form modals — and because the *copy* below (what each type means to a
// student, and the heading over its video) has no server-side counterpart.
//
// What distinguishes the three is only the video each carries, never how
// lessons, assignments or quizzes behave. Every one of the three may carry
// an introductory video; what changes with the type is what that video *is*,
// which is why the copy below is per-mode and the field behind it is one.

import { BookOpenText, Presentation, Sparkles } from "lucide-react";

export const DELIVERY_MODES = {
  SELF_PACED: "SELF_PACED",
  TEACHER_LED: "TEACHER_LED",
  READ_AND_WATCH: "READ_AND_WATCH",
};

/** Every mode, in the order the forms and filter rails list them. */
export const DELIVERY_MODE_OPTIONS = [
  {
    value: DELIVERY_MODES.SELF_PACED,
    label: "Self-paced",
    // The catalog as it already is — AI courses, AI video courses and
    // AI-taught courses all sit here.
    description:
      "Students work through the material on their own, at their own pace.",
    summary: "Work through it at your own pace",
    icon: Sparkles,
  },
  {
    value: DELIVERY_MODES.TEACHER_LED,
    label: "Teacher-led",
    description:
      "Students watch the teacher's video first, then work through the course.",
    summary: "A teacher video to start you off",
    icon: Presentation,
  },
  {
    value: DELIVERY_MODES.READ_AND_WATCH,
    label: "Read & watch",
    description:
      "Students read the course, with a short video explaining what's inside it and inside each module.",
    summary: "Readable lessons with video overviews",
    icon: BookOpenText,
  },
];

const BY_VALUE = new Map(
  DELIVERY_MODE_OPTIONS.map((option) => [option.value, option]),
);

/** "TEACHER_LED" -> "Teacher-led". Null when the mode is missing or unknown. */
export function deliveryModeLabel(mode) {
  return BY_VALUE.get(mode)?.label || null;
}

/** The one-line explanation shown under a course-type picker — written for
 * the admin or teacher choosing the type, so it says "students". */
export function deliveryModeDescription(mode) {
  return BY_VALUE.get(mode)?.description || null;
}

/** The same fact written for the person buying or taking the course, so it
 * says "you". Used on the store page's "This course includes" list. */
export function deliveryModeSummary(mode) {
  return BY_VALUE.get(mode)?.summary || null;
}

/** The lucide icon that stands for a mode, so no two surfaces pick a different one. */
export function deliveryModeIcon(mode) {
  return BY_VALUE.get(mode)?.icon || null;
}

/**
 * Whether this mode's course carries an introductory video at all — which is
 * what decides whether the course form asks for one. All three types do: the
 * video is the thing that tells them apart, not something only two of them
 * have. What it answers "no" to is a mode this file does not know (a missing
 * value on a course saved before the field existed, or a value from a newer
 * server), for which there is no copy to put over the field either.
 */
export function usesIntroVideo(mode) {
  return BY_VALUE.has(mode);
}

/**
 * What that one video *is*, which depends on the mode: the course's own
 * introduction, the teacher's lesson-zero, or the "here's what's inside"
 * explainer. The field is shared, so the wording is what tells an admin — and
 * later a student — which one they are looking at. Null for a mode this file
 * does not know, which is what keeps the form and the student's course page
 * from heading a video with nothing.
 */
export function introVideoCopy(mode) {
  if (mode === DELIVERY_MODES.SELF_PACED) {
    return {
      label: "Intro video",
      heading: "Start here",
      help: "A short introduction students watch before working through the course. Optional.",
      placeholder: "Paste the intro video link or an <iframe> embed code",
    };
  }
  if (mode === DELIVERY_MODES.TEACHER_LED) {
    return {
      label: "Teacher video",
      heading: "Start with your teacher",
      help: "Students watch this before working through the course. Required before a teacher-led course can be published.",
      placeholder: "Paste the teacher's video link or an <iframe> embed code",
    };
  }
  if (mode === DELIVERY_MODES.READ_AND_WATCH) {
    return {
      label: "Course overview video",
      heading: "What's inside this course",
      help: "A short video explaining what the course covers. Optional — you can put the explainers on the modules instead.",
      placeholder: "Paste the overview video link or an <iframe> embed code",
    };
  }
  return null;
}

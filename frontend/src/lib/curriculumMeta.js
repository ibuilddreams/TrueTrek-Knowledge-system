import { FileQuestion, FileText, Image as ImageIcon, Video } from "lucide-react";
import { getVideoEmbedUrl } from "@/lib/videoEmbed";

export const LESSON_TYPE_META = {
  VIDEO: { icon: Video, label: "Video", badge: "bg-sky-50 text-sky-600 border-sky-100", badgeVault: "bg-sky-500/10 text-sky-400 border-sky-500/20" },
  PDF: { icon: FileText, label: "PDF", badge: "bg-rose-50 text-rose-600 border-rose-100", badgeVault: "bg-rose-500/10 text-rose-400 border-rose-500/20" },
  DOCUMENT: { icon: FileText, label: "Document", badge: "bg-blue-50 text-blue-600 border-blue-100", badgeVault: "bg-blue-500/10 text-blue-400 border-blue-500/20" },
  IMAGE: { icon: ImageIcon, label: "Image", badge: "bg-violet-50 text-violet-600 border-violet-100", badgeVault: "bg-violet-500/10 text-violet-400 border-violet-500/20" },
  // Markdown prose, which is what the hand-authored catalog is almost entirely
  // made of (`_course_content`) — without a row of its own it fell through to
  // DEFAULT and every written lesson read "Lesson" under a question mark.
  TEXT: { icon: FileText, label: "Reading", badge: "bg-emerald-50 text-emerald-600 border-emerald-100", badgeVault: "bg-emerald-500/10 text-emerald-400 border-emerald-500/20" },
  DEFAULT: { icon: FileQuestion, label: "Lesson", badge: "bg-stone-50 text-stone-500 border-stone-200", badgeVault: "bg-white/5 text-stone-400 border-stone-700" },
};

export function getLessonTypeMeta(contentType) {
  return LESSON_TYPE_META[contentType] || LESSON_TYPE_META.DEFAULT;
}

const ASSIGNMENT_STATUS_STYLES = {
  SUBMITTED: "bg-amber-50 text-amber-700 border-amber-100",
  LATE: "bg-rose-50 text-rose-600 border-rose-100",
  GRADED: "bg-emerald-50 text-emerald-700 border-emerald-100",
  RETURNED: "bg-sky-50 text-sky-700 border-sky-100",
  RESUBMITTED: "bg-amber-50 text-amber-700 border-amber-100",
};

export function getAssignmentStatusMeta(submission) {
  if (!submission) {
    return {
      label: "Not submitted",
      className: "bg-stone-50 text-stone-500 border-stone-200",
    };
  }
  const styles = ASSIGNMENT_STATUS_STYLES;
  const fallback = "bg-stone-50 text-stone-500 border-stone-200";
  return { label: submission.status, className: styles[submission.status] || fallback };
}

export function getQuizStatusMeta(quiz) {
  const fallback = "bg-stone-50 text-stone-500 border-stone-200";
  const attempt = quiz.latest_attempt;
  if (!attempt) return { label: "Not attempted", className: fallback };
  if (attempt.status === "IN_PROGRESS") {
    return {
      label: "In progress",
      className: "bg-amber-50 text-amber-700 border-amber-100",
    };
  }
  if (attempt.is_passed === true) {
    return {
      label: "Passed",
      className: "bg-emerald-50 text-emerald-700 border-emerald-100",
    };
  }
  if (attempt.is_passed === false) {
    return {
      label: "Failed",
      className: "bg-rose-50 text-rose-600 border-rose-100",
    };
  }
  return { label: "Submitted", className: fallback };
}

/**
 * The signed-in design's own status vocabulary and pill tones (its `TONE`
 * map): an assignment reads Locked / Graded / Returned / Submitted / Overdue
 * / To do, and a quiz Locked / Passed / Not passed / In progress / Not
 * attempted. Separate from the two helpers above, which still serve the
 * screens on the older palette.
 */
/**
 * Whether `assignment` has been graded — which is what counts it towards a
 * course's progress, because a course is finished when its work has been
 * done *and* assessed, and handing a file in is only half of that. An
 * assignment carries no pass mark, so a graded submission counts whatever
 * the mark was. Resubmitting clears the grade and takes it back out, which
 * is why this reads the status rather than the presence of a submission.
 */
export function isAssignmentGraded(assignment) {
  return assignment?.submission?.status === "GRADED";
}

export function getPortalAssignmentStatus(assignment) {
  if (assignment?.is_locked) return { label: "Locked", tone: "neutral" };
  const submission = assignment?.submission;
  if (submission) {
    if (submission.status === "GRADED") return { label: "Graded", tone: "ok" };
    if (submission.status === "RETURNED") return { label: "Returned", tone: "blue" };
    if (submission.status === "LATE") return { label: "Late", tone: "bad" };
    return { label: "Submitted", tone: "blue" };
  }
  if (assignment?.is_overdue) return { label: "Overdue", tone: "bad" };
  return { label: "To do", tone: "neutral" };
}

/**
 * Whether this student has ever passed `quiz` — not whether their *latest*
 * attempt passed. Attempts are unlimited, so somebody who clears a quiz and
 * then retakes it for a better mark has a latest attempt that may be worse
 * and has still cleared it. `has_passed` is the server's own answer (see
 * `quizzes.services.get_student_quizzes`), and is the same rule the stored
 * course progress counts a quiz by, so a screen reading this agrees with the
 * progress ring beside it. The fallback is for the payloads that carry a
 * quiz row without it, such as the course detail's module list.
 */
export function hasEverPassedQuiz(quiz) {
  if (typeof quiz?.has_passed === "boolean") return quiz.has_passed;
  return quiz?.latest_attempt?.is_passed === true;
}

export function getPortalQuizStatus(quiz) {
  if (quiz?.is_locked) return { label: "Locked", tone: "neutral" };
  const attempt = quiz?.latest_attempt;
  // Only before the first sitting: an exam already sat is reported by how it
  // went, not by a gate that closed behind it (a module added to the course
  // afterwards shuts the gate again, and "Locked" over a pass would be
  // nonsense).
  if (!attempt && isFinalExamLocked(quiz)) return { label: "Locked", tone: "neutral" };
  if (!attempt) return { label: "Not attempted", tone: "neutral" };
  if (attempt.status === "IN_PROGRESS") return { label: "In progress", tone: "warn" };
  if (hasEverPassedQuiz(quiz)) return { label: "Passed", tone: "ok" };
  if (attempt.is_passed === false) return { label: "Not passed", tone: "bad" };
  return { label: "Submitted", tone: "blue" };
}

/**
 * How many questions this student's next attempt on `quiz` will actually hold.
 *
 * Deliberately not `quiz.number_of_questions`, which is the count the quiz is
 * *configured* for: a first attempt serves the questions a teacher authored,
 * and a teacher may set the count and write fewer. The server decides which of
 * the two applies (`quizzes/services.get_student_quizzes`) — this only falls
 * back for a payload that predates that field.
 */
export function getQuizQuestionCount(quiz) {
  return quiz?.next_attempt_question_count ?? quiz?.number_of_questions ?? 0;
}

/**
 * Whether this row is its course's final exam.
 *
 * A one-line helper rather than `quiz.is_final_exam` at each call site because
 * the flag reaches the portal through several payloads — the student quiz
 * list, the attempt-start response and the attempt detail — and a screen
 * reading a payload that predates the field should fall back to "ordinary
 * quiz" rather than to `undefined`.
 */
export function isFinalExam(quiz) {
  return quiz?.is_final_exam === true;
}

/**
 * The final exam's gate: whether the course's modules are finished yet, and
 * what is left if not (`progress.services.get_final_exam_gate`). Null for
 * every quiz but the exam, and for a payload that predates the field.
 */
export function getFinalExamGate(quiz) {
  return quiz?.final_exam_gate ?? null;
}

/**
 * Whether the exam is shut because the course is not finished.
 *
 * Deliberately `=== false` rather than falsy: an unknown gate (an older
 * payload, or a row this screen read from a lighter endpoint) must read as
 * open, because the server is what actually refuses a sitting and a screen
 * that guessed "locked" would hide an exam somebody is entitled to.
 */
export function isFinalExamLocked(quiz) {
  return getFinalExamGate(quiz)?.can_start === false;
}

/**
 * Whether this lesson carries written content beside its media.
 *
 * A video lesson is a video *and*, optionally, the lesson written out — notes,
 * a transcript, a worked example — stored in the same `content_data` column a
 * TEXT lesson keeps its body in (`lessons.serializers.clean_written_content`).
 * Asked here rather than at each call site so one rule decides what counts as
 * empty: a rich text editor left alone posts `<p></p>`, and the server strips
 * that to "" on write — this is the guard for rows written before it did, and
 * for a payload that carries the field as null.
 */
export function hasLessonNotes(lesson) {
  const content = lesson?.content_data;
  if (typeof content !== "string") return false;
  return content.replace(/<[^>]*>/g, "").trim().length > 0;
}

/**
 * Whether this lesson's video is one the player can actually measure.
 *
 * An uploaded file, or a link the embed helper does not recognise, plays in
 * our own `<video>` element, which reports where the playhead has been — so
 * the lesson completes itself as it is watched and needs no "Mark as
 * complete" button. A YouTube or Vimeo link plays inside an iframe this app
 * cannot see into: nothing would ever report it watched, so that lesson
 * keeps its button rather than becoming impossible to finish.
 *
 * The server draws the same line in `progress.services.gates_the_next_lesson`
 * when deciding what may hold up the lesson after it.
 */
export function completesByWatching(lesson) {
  if (lesson?.content_type !== "VIDEO") return false;
  if (lesson.file) return true;
  return Boolean(lesson.video_url) && !getVideoEmbedUrl(lesson.video_url);
}

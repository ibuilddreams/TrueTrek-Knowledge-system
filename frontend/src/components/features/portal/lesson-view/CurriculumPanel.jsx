"use client";

import { useCallback, useEffect, useMemo, useRef, useState } from "react";
import {
  BookOpen,
  Check,
  ChevronRight,
  CircleHelp,
  ClipboardList,
  GraduationCap,
  Lock,
} from "lucide-react";
import { AnimatePresence, motion } from "motion/react";
import {
  getPortalAssignmentStatus,
  getPortalQuizStatus,
  getQuizQuestionCount,
  isFinalExam,
} from "@/lib/curriculumMeta";
import { formatDateLong } from "@/lib/datetime";
import {
  CurriculumRow,
  RowTile,
  describeLesson,
  formatLessonMinutes,
} from "../curriculum/CurriculumRow";
import PortalCard, { PortalBar } from "../shell/PortalCard";
import { PortalPill } from "../shell/PortalUI";

/**
 * The lesson screen's course rail — the design's `courseSideNav`, drawn as a
 * player's playlist rather than a list of titles.
 *
 * Four things make it one. Every row leads with a **thumbnail tile**, the way
 * a playlist does: a video reads as a dark frame with a play glyph and a
 * reading as a light one, so the kind of thing a row is is known before the
 * title is read. Each row carries **what it is and how long it takes** under
 * its title (a lesson's type and minutes, a quiz's question count and time
 * limit, an assignment's due date and marks), because a student choosing what
 * to open next is choosing between a two-minute video and a twenty-minute
 * quiz and the title alone says neither. Each module is a **card with its own
 * progress**, so a fifty-lesson course can be read module by module. And the
 * panel **leads with the course's own progress**, which is the question the
 * rail was always being asked.
 *
 * The tiles are drawn rather than fetched. A lesson carries no thumbnail
 * column, and the rail's payload carries no media URL at all — deliberately,
 * since it is the summary that lets a module's rows render without loading
 * the module. Real frames for the videos and drawn tiles for everything else
 * would also be two different-looking rails in one; one consistent set says
 * as much about what a row *is*, which is what the tile is there for.
 *
 * Sections are collapsible but every one of them **starts open**, which keeps
 * the property the flat version had and was built for: a student reading one
 * lesson is looking for the next, and the whole course is in front of them
 * without a click. Collapsing is there for the long courses, and the open
 * item's own section is re-opened whenever it changes, so the rail can never
 * be scrolled to a section that does not contain what is on screen.
 *
 * Everything it draws comes from the course detail's own `modules` payload
 * (titles, content types, durations and completion are already in it), so
 * opening a lesson still costs no request per module.
 */

function joinMeta(parts) {
  return parts.filter(Boolean).join(" · ");
}

/**
 * The square at the head of a module card.
 *
 * It **keeps its number in every state** and lets the colour say the rest —
 * green for a module finished, the solid accent for the one being read, a
 * quiet grey for one still locked. A tick in place of the number would cost
 * the module the one thing the tile is there to say, and the count beside the
 * title already reads "3/3 done".
 */
function ModuleTile({ number, isLocked, isDone, isActiveSection }) {
  const tone = isLocked
    ? "bg-cn-p-neutral-bg text-cn-p-muted"
    : isDone
      ? "bg-cn-p-ok-bg text-cn-p-ok"
      : isActiveSection
        ? "bg-cn-p-accent text-white"
        : "bg-cn-p-soft text-cn-p-soft-ink";

  return (
    <span
      className={`mt-0.5 grid h-7 w-7 flex-none place-items-center rounded-lg text-[11.5px] leading-none font-bold tabular-nums ${tone}`}
    >
      {isLocked ? <Lock aria-hidden="true" className="h-3.5 w-3.5" strokeWidth={2.2} /> : number}
    </span>
  );
}

export default function CurriculumPanel({
  modules,
  assignmentsByModule,
  quizzesByModule,
  courseLevelAssignments,
  courseLevelQuizzes,
  activeItem,
  onSelectItem,
}) {
  const isItemActive = useCallback(
    (type, id) => activeItem?.type === type && activeItem?.id === id,
    [activeItem],
  );

  /**
   * The whole rail as plain data, so the markup below stays one loop and the
   * course-wide items (those attached to no module) are a section like any
   * other rather than a second copy of every row.
   */
  const sections = useMemo(() => {
    const rows = [];

    const assignmentRow = (assignment, isLockedSection, label) => ({
      key: `assignment-${assignment.id}`,
      type: "ASSIGNMENT",
      id: assignment.id,
      title: label,
      meta: joinMeta([
        assignment.due_date ? `Due ${formatDateLong(assignment.due_date)}` : "No due date",
        assignment.total_marks ? `${assignment.total_marks} marks` : null,
      ]),
      status: getPortalAssignmentStatus({
        ...assignment,
        is_locked: assignment.is_locked || isLockedSection,
      }),
      tone: "task",
      icon: ClipboardList,
    });

    const quizRow = (quiz, isLockedSection, label) => {
      const questions = getQuizQuestionCount(quiz);
      return {
        key: `quiz-${quiz.id}`,
        type: "QUIZ",
        id: quiz.id,
        title: label,
        meta: joinMeta([
          questions ? `${questions} question${questions === 1 ? "" : "s"}` : null,
          quiz.time_limit_minutes ? `${quiz.time_limit_minutes} min` : null,
        ]),
        status: getPortalQuizStatus({
          ...quiz,
          is_locked: quiz.is_locked || isLockedSection,
        }),
        tone: "task",
        icon: isFinalExam(quiz) ? GraduationCap : CircleHelp,
      };
    };

    // The final exam is a course-level quiz, but it is not "across the whole
    // course" in the sense that section means — it is the thing you sit at the
    // end, so it gets its own band after the last module rather than being
    // listed above module 1 with the course-wide work.
    const finalExams = courseLevelQuizzes.filter((quiz) => isFinalExam(quiz));
    const otherCourseQuizzes = courseLevelQuizzes.filter((quiz) => !isFinalExam(quiz));

    if (courseLevelAssignments.length > 0 || otherCourseQuizzes.length > 0) {
      rows.push({
        key: "course-wide",
        title: "Across the whole course",
        isLocked: false,
        rows: [
          ...courseLevelAssignments.map((assignment) =>
            assignmentRow(assignment, false, assignment.title),
          ),
          ...otherCourseQuizzes.map((quiz) => quizRow(quiz, false, quiz.title)),
        ],
      });
    }

    modules.forEach((module, index) => {
      const lessons = module.lessons || [];
      const moduleAssignments = assignmentsByModule.get(module.id) || [];
      const moduleQuizzes = quizzesByModule.get(module.id) || [];
      const isLocked = Boolean(module.is_locked);
      const completedLessons = lessons.filter((lesson) => lesson.is_completed).length;

      rows.push({
        key: `module-${module.id}`,
        number: index + 1,
        title: module.title,
        isLocked,
        lockReason: module.lock_info?.reason,
        completedLessons,
        totalLessons: lessons.length,
        percent: lessons.length > 0 ? Math.round((completedLessons / lessons.length) * 100) : 0,
        minutes: lessons.reduce((sum, lesson) => sum + (Number(lesson.duration_minutes) || 0), 0),
        rows: [
          ...lessons.map((lesson) => {
            const kind = describeLesson(lesson);
            // Sequential video playback: a lesson's video holds the next
            // lesson until it has been watched through
            // (`progress.services.lesson_lock_map`). The module's own lock
            // still wins over it.
            const isLessonLocked = Boolean(lesson.is_locked) && !isLocked;
            return {
              key: `lesson-${lesson.id}`,
              type: "LESSON",
              id: lesson.id,
              title: lesson.title,
              meta: isLessonLocked
                ? lesson.lock_info?.blocked_by_lesson_title
                  ? `Opens as “${lesson.lock_info.blocked_by_lesson_title}” finishes`
                  : "Opens as the previous video finishes"
                : kind.meta,
              isCompleted: Boolean(lesson.is_completed),
              isLocked: isLessonLocked,
              tone: kind.tone,
              icon: kind.icon,
            };
          }),
          // The module recap, between the lessons and the work that tests
          // them: every lesson summarised in one place plus the cheat sheet
          // drawn from them (`modules/recap.py`). It is read before the
          // assignment, and it is where the retake gate sends a student who
          // has spent a cycle of quiz attempts. A module with no lessons has
          // nothing to recap, so it gets no row.
          ...(lessons.length > 0
            ? [
                {
                  key: `recap-${module.id}`,
                  type: "RECAP",
                  id: module.id,
                  title: "Module recap",
                  meta: "Summary + cheat sheet",
                  tone: "task",
                  icon: BookOpen,
                },
              ]
            : []),
          ...moduleAssignments.map((assignment) =>
            assignmentRow(
              assignment,
              isLocked,
              moduleAssignments.length === 1 ? "Assignment" : assignment.title,
            ),
          ),
          ...moduleQuizzes.map((quiz) =>
            quizRow(quiz, isLocked, moduleQuizzes.length === 1 ? "Quiz" : quiz.title),
          ),
        ],
      });
    });

    if (finalExams.length > 0) {
      rows.push({
        key: "final-exam",
        title: "Final exam",
        isLocked: false,
        rows: finalExams.map((quiz) => quizRow(quiz, false, quiz.title)),
      });
    }

    return rows;
  }, [
    modules,
    assignmentsByModule,
    quizzesByModule,
    courseLevelAssignments,
    courseLevelQuizzes,
  ]);

  // The course's own progress, counted in lessons — the figure the header
  // leads with, and the same rule the course overview's ring counts by.
  const progress = useMemo(() => {
    let done = 0;
    let total = 0;
    modules.forEach((module) => {
      (module.lessons || []).forEach((lesson) => {
        total += 1;
        if (lesson.is_completed) done += 1;
      });
    });
    return { done, total, percent: total > 0 ? Math.round((done / total) * 100) : 0 };
  }, [modules]);

  // Every section starts open: the flat rail this replaced showed the whole
  // course at once and that is still the default. A section added by a reseed
  // or a newly attached module is open too, because the set holds only what
  // the reader has deliberately closed.
  const [closedKeys, setClosedKeys] = useState(() => new Set());

  const sectionKeyForActive = useMemo(() => {
    if (!activeItem) return null;
    const found = sections.find((section) =>
      section.rows.some((row) => row.type === activeItem.type && row.id === activeItem.id),
    );
    return found?.key ?? null;
  }, [sections, activeItem]);

  // The open item's section is never left closed — a rail that hides what is
  // on screen is worse than one that shows too much.
  useEffect(() => {
    if (!sectionKeyForActive) return;
    setClosedKeys((previous) => {
      if (!previous.has(sectionKeyForActive)) return previous;
      const next = new Set(previous);
      next.delete(sectionKeyForActive);
      return next;
    });
  }, [sectionKeyForActive]);

  const toggleSection = (key) => {
    setClosedKeys((previous) => {
      const next = new Set(previous);
      if (next.has(key)) next.delete(key);
      else next.add(key);
      return next;
    });
  };

  const allClosed = sections.length > 0 && closedKeys.size >= sections.length;

  const toggleAll = () => {
    setClosedKeys(allClosed ? new Set() : new Set(sections.map((section) => section.key)));
  };

  /**
   * Scroll the open row into the rail's own view — and only the rail's.
   * `scrollIntoView` walks every scrollable ancestor, so on a narrow screen
   * (where the rail sits under the lesson rather than beside it) it would
   * drag the page away from the lesson the student just opened. Setting
   * `scrollTop` on the one container cannot.
   *
   * The row's offset is measured with `getBoundingClientRect`, not
   * `offsetTop`: that one is relative to the nearest *positioned* ancestor,
   * which is a box this code does not choose — it was the sticky wrapper
   * around the whole card until this scroller was given `position: relative`
   * (see the note on that element), and reading it meant the header's height
   * landed the row short of where it was asked for. A rect is measured
   * against the viewport whatever is positioned around it.
   */
  const scrollRef = useRef(null);
  const activeRowRef = useRef(null);

  useEffect(() => {
    const container = scrollRef.current;
    const row = activeRowRef.current;
    if (!container || !row) return;
    // One frame late, so a section opening for this very item has been laid
    // out and the row has the height the arithmetic below assumes.
    const frame = requestAnimationFrame(() => {
      const box = container.getBoundingClientRect();
      const rect = row.getBoundingClientRect();
      if (rect.top >= box.top && rect.bottom <= box.bottom) return;
      const offset = rect.top - box.top + container.scrollTop;
      container.scrollTop = Math.max(
        0,
        offset - container.clientHeight / 2 + rect.height / 2,
      );
    });
    return () => cancelAnimationFrame(frame);
  }, [activeItem?.type, activeItem?.id, sections]);

  return (
    /* The height cap, and so the rail's own scrollbar, belong to the wide
       layout only — the one where the rail is pinned beside the lesson. Below
       that breakpoint it sits *under* the lesson in a page that already
       scrolls, and a second scroll area inside one is how a phone reader ends
       up dragging a 200px window through fifty rows. */
    <PortalCard className="flex flex-col overflow-hidden p-0 min-[72.0625rem]:max-h-[calc(100vh-120px)]">
      <div className="flex-none border-b border-cn-p-line px-4 py-3.5">
        <div className="flex items-center justify-between gap-3">
          <h2 className="text-[13px] font-bold tracking-[0.06em] text-cn-p-ink uppercase">
            Course content
          </h2>
          {sections.length > 1 && (
            <button
              type="button"
              onClick={toggleAll}
              className="flex-none text-[12px] font-semibold text-cn-p-accent hover:underline"
            >
              {allClosed ? "Expand all" : "Collapse all"}
            </button>
          )}
        </div>

        {progress.total > 0 && (
          <div className="mt-2.5">
            <div className="flex items-baseline justify-between gap-3">
              <span className="text-[12.5px] text-cn-p-ink-2">
                {progress.done} of {progress.total} lesson
                {progress.total === 1 ? "" : "s"} complete
              </span>
              <span className="text-[12.5px] font-bold tabular-nums text-cn-p-accent">
                {progress.percent}%
              </span>
            </div>
            <PortalBar value={progress.percent} className="mt-1.5" />
          </div>
        )}
      </div>

      {/* One continuous list rather than a stack of module cards: a playlist
          is a single surface with section bands in it, and a card per module
          put a box around each one and a gutter between them, which reads as
          nine separate panels instead of one course.

          A **block** container, deliberately — not a column flex one. A flex
          child shrinks to fit a box with a definite height instead of
          overflowing it, which crushed every module to a third of its height
          and left the rail with nothing to scroll. */}
      {/* `relative` is load-bearing, not decoration. An absolutely positioned
          descendant is clipped by an ancestor's `overflow` only when that
          ancestor is also its containing block, and neither this box nor the
          card around it was positioned — so the nearest positioned ancestor
          was the *sticky wrapper outside the card*. The `sr-only` "Module N:"
          span on every section heading (Tailwind's `sr-only` is
          `position: absolute`) therefore escaped both this scroller and the
          card's `overflow-hidden` and sat at its static position hundreds of
          pixels down the unscrolled rail, adding that whole distance to the
          *document's* scrollable height: a course with eight modules gave the
          page ~1100px of empty scroll below its own content, and because the
          sidebar and top bar are sticky inside a grid area only as tall as the
          real content, scrolling into that emptiness dragged the whole frame
          off screen. Positioning this box makes it the containing block, so
          anything absolute inside the rail is clipped by the rail. */}
      <div
        ref={scrollRef}
        className="cn-p-scroll relative flex-1 overflow-y-auto overscroll-contain"
      >
        {sections.map((section, sectionIndex) => {
          const isOpen = !closedKeys.has(section.key);
          const isActiveSection = section.key === sectionKeyForActive;
          const duration = formatLessonMinutes(section.minutes);
          const hasCounts = typeof section.totalLessons === "number" && section.totalLessons > 0;
          const isDone = hasCounts && section.completedLessons === section.totalLessons;
          const isPartlyDone = hasCounts && section.completedLessons > 0 && !isDone;

          return (
            <div key={section.key}>
              {/* The band that heads a section: full-bleed and tinted, so the
                  list divides into modules without a box around each one. The
                  module being read is tinted with the accent instead, which is
                  what the card's border used to say. */}
              <button
                type="button"
                onClick={() => toggleSection(section.key)}
                aria-expanded={isOpen}
                className={`flex w-full items-start gap-2.5 px-3.5 py-3 text-left transition-colors duration-150 ${
                  // The band's rule separates it from what follows, so the
                  // last band of a collapsed list has nothing to separate
                  // itself from and would draw a line across the card's
                  // rounded bottom edge.
                  isOpen || sectionIndex < sections.length - 1
                    ? "border-b border-cn-p-line"
                    : ""
                } ${
                  isActiveSection
                    ? "bg-cn-p-soft"
                    : "bg-cn-p-page hover:bg-cn-p-neutral-bg"
                }`}
              >
                {typeof section.number === "number" && (
                  <ModuleTile
                    number={section.number}
                    isLocked={section.isLocked}
                    isDone={isDone}
                    isActiveSection={isActiveSection}
                  />
                )}
                <span className="flex min-w-0 flex-1 flex-col gap-1">
                  <span className="line-clamp-2 text-[13px] leading-[1.35] font-bold text-cn-p-ink">
                    {typeof section.number === "number" && (
                      <span className="sr-only">Module {section.number}: </span>
                    )}
                    {section.title}
                  </span>
                  {(hasCounts || duration) && (
                    <span className="flex items-center gap-2 text-[11px] text-cn-p-muted">
                      {hasCounts && (
                        <span
                          className={`flex items-center gap-1 tabular-nums ${
                            isDone ? "font-semibold text-cn-p-ok" : ""
                          }`}
                        >
                          {isDone && (
                            <Check aria-hidden="true" className="h-3 w-3" strokeWidth={3} />
                          )}
                          {section.completedLessons}/{section.totalLessons} done
                        </span>
                      )}
                      {hasCounts && duration && (
                        <span aria-hidden="true" className="h-1 w-1 rounded-full bg-cn-p-line-2" />
                      )}
                      {duration && <span>{duration}</span>}
                    </span>
                  )}
                  {/* A rail only while a module is *part* done. Untouched and
                      finished both say everything in the line above, and eight
                      empty bars down a rail is noise rather than progress. */}
                  {isPartlyDone && (
                    <PortalBar value={section.percent} size="xs" className="mt-0.5" />
                  )}
                </span>
                <ChevronRight
                  aria-hidden="true"
                  className={`mt-1 h-4 w-4 flex-none text-cn-p-muted transition-transform duration-200 ${
                    isOpen ? "rotate-90" : ""
                  }`}
                />
              </button>

              <AnimatePresence initial={false}>
                {isOpen && (
                  <motion.div
                    initial={{ height: 0, opacity: 0 }}
                    animate={{ height: "auto", opacity: 1 }}
                    exit={{ height: 0, opacity: 0 }}
                    transition={{ duration: 0.2, ease: "easeOut" }}
                    className="overflow-hidden"
                  >
                    <div
                      className={`flex flex-col gap-1.5 p-2.5 ${
                        sectionIndex < sections.length - 1
                          ? "border-b border-cn-p-line"
                          : ""
                      }`}
                    >
                      {section.rows.map((row) => {
                        const isActive = isItemActive(row.type, row.id);
                        const isCompleted = Boolean(row.isCompleted);
                        const isRowLocked = section.isLocked || Boolean(row.isLocked);
                        return (
                          <CurriculumRow
                            key={row.key}
                            rowRef={isActive ? activeRowRef : undefined}
                            isActive={isActive}
                            isCompleted={isCompleted}
                            isDisabled={isRowLocked}
                            onClick={
                              isRowLocked
                                ? undefined
                                : () => onSelectItem(row.type, row.id)
                            }
                            tile={
                              <RowTile
                                tone={row.tone}
                                icon={row.icon}
                                isCompleted={isCompleted}
                                isActive={isActive}
                                isLocked={isRowLocked}
                              />
                            }
                            title={row.title}
                            meta={row.meta || null}
                            pill={
                              row.status ? (
                                <PortalPill
                                  tone={row.status.tone}
                                  className="h-5 px-2 text-[10.5px]"
                                >
                                  {row.status.label}
                                </PortalPill>
                              ) : null
                            }
                          />
                        );
                      })}

                      {section.isLocked && (
                        <p className="flex items-start gap-1.5 rounded-cn-p-sm bg-cn-p-neutral-bg px-2.5 py-2 text-[11px] text-cn-p-ink-2">
                          <Lock aria-hidden="true" className="mt-0.5 h-3 w-3 flex-none" />
                          <span>{section.lockReason || "This module is locked."}</span>
                        </p>
                      )}
                    </div>
                  </motion.div>
                )}
              </AnimatePresence>
            </div>
          );
        })}
      </div>
    </PortalCard>
  );
}

"use client";

import { useMemo, useState } from "react";
import { ChevronDown, X } from "lucide-react";
import { groupCoursesByTier, numberCoursesAcrossGroups } from "@/lib/pathwayTiers";
import CourseSuggestionCarousel from "@/components/ui/CourseSuggestionCarousel";
import PathwayCourseOutline from "./PathwayCourseOutline";

// The courses a bundle holds, in the order they are meant to be taken, drawn
// under the bands it is built from (Pathway > Tier > Course).
//
// **A rail per band, not a list down the page.** This was the design's
// `.cdmods` — one bordered block, a row per course, each opening in place —
// which is the right shape for a course's six modules and the wrong one for a
// bundle of fifty courses: the block ran for thousands of pixels, so the
// bands had to start closed to keep the page usable, and a reader who opened
// one lost the price card and everything below it off the bottom of the
// screen. Each band is now a horizontal rail of course cards. A band shows
// three or four at a glance and the rest are an arrow or a swipe away, which
// means the bands no longer have to hide their contents to earn their place —
// they are all open, and the whole structure of a fifty-course bundle reads
// in one screen.
//
// `ui/CourseSuggestionCarousel` is the rail, reused rather than rebuilt: it
// owns this app's scroll-snap track, its hidden scrollbar and the arrow
// buttons, which it renders **only when the track actually overflows**, so a
// band of two courses shows no arrow to press rather than a dead one.
//
// **One outline at a time, and it opens under the rail rather than inside
// it.** A card that grew to hold its own syllabus would make its whole rail
// that tall and leave the cards beside it as columns of white space, and the
// outline is a list — the one thing on this page that genuinely reads top to
// bottom. Holding a single open course also keeps the page from firing fifty
// `PathwayCourseOutline` queries at once, which is what "Expand all" used to
// invite.
//
// A pathway with no bands renders as a single unheaded rail, so this is
// additive for every pathway whose courses are still unfiled.
//
// The server sends `courses` already sorted band-first
// (`pathways.services.PATHWAY_COURSE_ORDERING`), which is the order drawn here.
const H2 = "text-cn-2xl font-extrabold tracking-[-0.02em] text-cn-ink";

// One card in a band's rail. It is sized by the caller, like every other
// child of the carousel, and stretches to the tallest card in its row so a
// band of long and short titles still steps evenly.
function CourseCard({ entry, position, isOpen, onToggle }) {
  const course = entry.course || {};
  return (
    <li className="grid min-w-0 shrink-0 basis-[78%] snap-start sm:basis-[calc(50%-10px)] lg:basis-[calc(33.333%-13.34px)]">
      <button
        type="button"
        onClick={onToggle}
        aria-expanded={isOpen}
        className={`flex h-full w-full flex-col gap-2 rounded-cn-lg border bg-white p-4 text-left transition-[border-color,box-shadow,transform] duration-200 ease-cn-out hover:-translate-y-0.5 hover:shadow-cn-2 focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-cn-accent ${
          isOpen
            ? "border-cn-accent shadow-cn-2"
            : "border-cn-rule shadow-cn-1 hover:border-cn-rule-strong"
        }`}
      >
        <span className="flex items-center justify-between gap-3">
          <span className="text-cn-xs font-semibold text-cn-muted tabular-nums">
            {String(position).padStart(2, "0")}
          </span>
          <ChevronDown
            aria-hidden="true"
            className={`h-[18px] w-[18px] flex-none transition-transform duration-150 ${
              isOpen ? "rotate-180 text-cn-accent" : "text-cn-muted"
            }`}
          />
        </span>

        {/* Clamped rather than truncated to one line: catalog titles run to
            "CN-315: Leading Younger Students Safely and Well", and a course
            whose name is cut off on the card is the one thing a syllabus must
            not do. Three lines fits every title in the catalog. */}
        <span className="line-clamp-3 text-cn-sm leading-[1.35] font-semibold text-cn-ink">
          {course.title || "Course"}
        </span>

        {course.code && (
          <span className="mt-auto text-cn-xs text-cn-muted">{course.code}</span>
        )}
      </button>
    </li>
  );
}

// A band's rail, plus the outline of whichever of its courses is open.
function CourseRail({
  group,
  openCourseId,
  onToggleCourse,
  ariaLabel,
  emptyLabel,
}) {
  const openEntry = group.courses.find(
    ({ entry }) => entry.id === openCourseId,
  );
  const openCourse = openEntry?.entry.course || {};

  if (group.courses.length === 0) {
    return (
      <p className="rounded-cn-lg border border-cn-rule bg-white p-6 text-cn-sm text-cn-muted">
        {emptyLabel}
      </p>
    );
  }

  return (
    // `min-w-0` because this sits inside the page's 8/4 grid, and a grid
    // item's automatic minimum size is its content's min-content width —
    // measured through a track of `shrink-0` cards, that is a card rather
    // than the column, so without it the whole page scrolls sideways.
    <div className="min-w-0 space-y-4">
      <CourseSuggestionCarousel ariaLabel={ariaLabel} itemNoun="courses" tone="cobalt">
        {group.courses.map(({ entry, position }) => (
          <CourseCard
            key={entry.id}
            entry={entry}
            position={position}
            isOpen={entry.id === openCourseId}
            onToggle={() => onToggleCourse(entry.id)}
          />
        ))}
      </CourseSuggestionCarousel>

      {openEntry && (
        <div className="overflow-hidden rounded-cn-lg border border-cn-accent bg-white shadow-cn-1">
          <div className="flex items-start justify-between gap-4 border-b border-cn-rule bg-cn-paper-2 px-6 py-4">
            <span className="grid min-w-0 gap-0.5">
              <span className="text-cn-xs font-semibold text-cn-muted tabular-nums">
                {String(openEntry.position).padStart(2, "0")}
                {openCourse.code ? ` · ${openCourse.code}` : ""}
              </span>
              <span className="font-semibold text-cn-ink">
                {openCourse.title || "Course"}
              </span>
            </span>
            <button
              type="button"
              onClick={() => onToggleCourse(openEntry.entry.id)}
              aria-label={`Close the outline for ${openCourse.title || "this course"}`}
              className="-m-1 flex-none rounded-cn-sm p-1 text-cn-muted transition-colors duration-150 hover:bg-white hover:text-cn-ink focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-cn-accent"
            >
              <X aria-hidden="true" className="h-[18px] w-[18px]" />
            </button>
          </div>

          <PathwayCourseOutline slug={openCourse.slug} isOpen />
        </div>
      )}
    </div>
  );
}

export default function PathwayCourseList({ courses, tiers }) {
  const groups = useMemo(
    () => numberCoursesAcrossGroups(groupCoursesByTier(courses, tiers)),
    [courses, tiers],
  );
  // One open course for the whole bundle, not one per band: two outlines open
  // at once in two rails is two long lists a reader has to scroll between,
  // and each one costs its own request.
  const [openCourseId, setOpenCourseId] = useState(null);

  // Every band carrying a name. With tiers present that is all of them — the
  // trailing group of unfiled courses is named "More courses" — so this is
  // the same set the accordion drew before.
  const labeledGroups = useMemo(
    () => groups.filter((group) => group.label),
    [groups],
  );
  const hasTier = labeledGroups.length > 0;
  // Counted off the real bands only. `labeledGroups` also holds the trailing
  // "More courses" group, which is where unfiled courses go and is not a tier
  // anybody authored — counting it would tell a reader the bundle has one
  // more band than its curriculum sheet does.
  const tierCount = labeledGroups.filter((group) => !group.isUntiered).length;
  const courseCount = groups.reduce(
    (total, group) => total + group.courses.length,
    0,
  );

  function toggleCourse(id) {
    setOpenCourseId((previous) => (previous === id ? null : id));
  }

  if (courseCount === 0) {
    return (
      <div className="grid gap-4">
        <h2 className={H2}>Courses in this pathway</h2>
        <p className="rounded-cn-lg border border-cn-rule p-10 text-cn-ink-2">
          No courses have been added to this pathway yet.
        </p>
      </div>
    );
  }

  return (
    <section
      aria-labelledby="pathway-courses-heading"
      className="grid min-w-0 gap-5"
    >
      <div className="grid gap-1">
        <h2 id="pathway-courses-heading" className={H2}>
          Courses in this pathway
        </h2>
        <p className="text-cn-sm text-cn-muted">
          {courseCount} course{courseCount === 1 ? "" : "s"}
          {tierCount > 0
            ? ` across ${tierCount} tier${tierCount === 1 ? "" : "s"}`
            : ""}
          . Scroll each row, and open a course for its full outline.
        </p>
      </div>

      {hasTier ? (
        <div className="grid gap-8">
          {labeledGroups.map((group) => (
            <div key={group.key} className="grid min-w-0 gap-3">
              <div className="flex flex-wrap items-baseline gap-x-3 gap-y-1 border-t border-cn-rule pt-4">
                <h3 className="text-cn-lg font-bold tracking-[-0.015em] text-cn-ink">
                  {group.label}
                </h3>
                <span className="text-cn-xs font-semibold text-cn-muted tabular-nums">
                  {group.courses.length} course
                  {group.courses.length === 1 ? "" : "s"}
                </span>
                {group.focusArea && (
                  <span className="w-full text-cn-sm text-cn-ink-2">
                    {group.focusArea}
                  </span>
                )}
              </div>

              <CourseRail
                group={group}
                openCourseId={openCourseId}
                onToggleCourse={toggleCourse}
                ariaLabel={`${group.label} courses`}
                emptyLabel="Courses for this tier are still being published."
              />
            </div>
          ))}
        </div>
      ) : (
        <CourseRail
          group={groups[0]}
          openCourseId={openCourseId}
          onToggleCourse={toggleCourse}
          ariaLabel="Courses in this pathway"
          emptyLabel="No courses have been added to this pathway yet."
        />
      )}
    </section>
  );
}

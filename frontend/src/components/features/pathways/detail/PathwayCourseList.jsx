"use client";

import { useMemo, useState } from "react";
import { ChevronDown } from "lucide-react";
import { groupCoursesByTier, numberCoursesAcrossGroups } from "@/lib/pathwayTiers";
import PathwayCourseOutline from "./PathwayCourseOutline";

// The design's `.cdmods`: one bordered block, a row per item, each opening in
// place. On a course page those rows are modules; here they are the courses
// the bundle holds, in the order they are meant to be taken.
//
// Those courses are drawn under the bands the pathway is built from
// (Pathway > Tier > Course). Only the tier rows show at first — opening a
// tier reveals its courses (same expand pattern as a course opening its
// outline), so a fifty-course bundle does not dump every title on the page.
//
// A pathway with no bands renders exactly as it did before they existed — one
// unheaded block of course rows — so this is additive for every pathway whose
// courses are still unfiled.
//
// The server sends `courses` already sorted band-first
// (`pathways.services.PATHWAY_COURSE_ORDERING`), which is the order drawn here.
export default function PathwayCourseList({ courses, tiers }) {
  const groups = useMemo(
    () => numberCoursesAcrossGroups(groupCoursesByTier(courses, tiers)),
    [courses, tiers]
  );
  const [openTierKeys, setOpenTierKeys] = useState(() => new Set());
  const [openCourseIds, setOpenCourseIds] = useState(() => new Set());

  const labeledTier = useMemo(
    () => groups.filter((group) => group.label),
    [groups]
  );
  const hasTier = labeledTier.length > 0;

  const allCourseIds = useMemo(
    () => groups.flatMap((group) => group.courses.map(({ entry }) => entry.id)),
    [groups]
  );
  const allTierKeys = useMemo(
    () => labeledTier.map((group) => group.key),
    [labeledTier]
  );

  const allTiersOpen =
    allTierKeys.length > 0 && openTierKeys.size === allTierKeys.length;
  const allCoursesOpen =
    allCourseIds.length > 0 && openCourseIds.size === allCourseIds.length;

  function toggleTier(key) {
    setOpenTierKeys((previous) => {
      const next = new Set(previous);
      if (next.has(key)) next.delete(key);
      else next.add(key);
      return next;
    });
  }

  function toggleCourse(id) {
    setOpenCourseIds((previous) => {
      const next = new Set(previous);
      if (next.has(id)) next.delete(id);
      else next.add(id);
      return next;
    });
  }

  if (allCourseIds.length === 0) {
    return (
      <div className="grid gap-4">
        <h2 className="text-cn-2xl font-extrabold tracking-[-0.02em] text-cn-ink">
          Courses in this pathway
        </h2>
        <p className="rounded-cn-lg border border-cn-rule p-10 text-cn-ink-2">
          No courses have been added to this pathway yet.
        </p>
      </div>
    );
  }

  return (
    <section aria-labelledby="pathway-courses-heading" className="grid gap-4">
      <div className="flex flex-wrap items-end justify-between gap-4">
        <h2
          id="pathway-courses-heading"
          className="text-cn-2xl font-extrabold tracking-[-0.02em] text-cn-ink"
        >
          Courses in this pathway
        </h2>
        {hasTier
          ? allTierKeys.length > 1 && (
              <button
                type="button"
                onClick={() =>
                  setOpenTierKeys(
                    allTiersOpen ? new Set() : new Set(allTierKeys),
                  )
                }
                className="shrink-0 text-cn-sm font-semibold text-cn-accent hover:underline"
              >
                {allTiersOpen ? "Collapse all" : "Expand all"}
              </button>
            )
          : allCourseIds.length > 1 && (
              <button
                type="button"
                onClick={() =>
                  setOpenCourseIds(
                    allCoursesOpen ? new Set() : new Set(allCourseIds),
                  )
                }
                className="shrink-0 text-cn-sm font-semibold text-cn-accent hover:underline"
              >
                {allCoursesOpen ? "Collapse all" : "Expand all"}
              </button>
            )}
      </div>

      {hasTier ? (
        <div className="overflow-hidden rounded-cn-lg border border-cn-rule">
          {labeledTier.map((group) => {
            const isTierOpen = openTierKeys.has(group.key);
            return (
              <div
                key={group.key}
                className="border-t border-cn-rule first:border-t-0"
              >
                <button
                  type="button"
                  onClick={() => toggleTier(group.key)}
                  aria-expanded={isTierOpen}
                  className="grid w-full grid-cols-[minmax(0,1fr)_auto] items-center gap-4 bg-cn-paper-2 px-6 py-4 text-left"
                >
                  <span className="grid min-w-0 gap-0.5">
                    <span className="flex flex-wrap items-baseline gap-x-3 gap-y-1">
                      <span className="font-semibold text-cn-ink">
                        {group.label}
                      </span>
                      <span className="text-cn-xs font-semibold text-cn-muted">
                        {group.courses.length} course
                        {group.courses.length === 1 ? "" : "s"}
                      </span>
                    </span>
                    {group.focusArea && (
                      <span className="text-cn-sm text-cn-ink-2">
                        {group.focusArea}
                      </span>
                    )}
                  </span>
                  <ChevronDown
                    aria-hidden="true"
                    className={`h-[18px] w-[18px] flex-none text-cn-muted transition-transform duration-150 ${
                      isTierOpen ? "rotate-180" : ""
                    }`}
                  />
                </button>

                {isTierOpen &&
                  (group.courses.length === 0 ? (
                    <p className="border-t border-cn-rule px-6 py-5 text-cn-sm text-cn-muted">
                      Courses for this tier are still being published.
                    </p>
                  ) : (
                    <div className="border-t border-cn-rule">
                      {group.courses.map(({ entry, position }) => {
                        const course = entry.course || {};
                        const isOpen = openCourseIds.has(entry.id);
                        return (
                          <div
                            key={entry.id}
                            className="border-t border-cn-rule first:border-t-0"
                          >
                            <button
                              type="button"
                              onClick={() => toggleCourse(entry.id)}
                              aria-expanded={isOpen}
                              className="grid w-full grid-cols-[auto_minmax(0,1fr)_auto] items-center gap-4 bg-white px-6 py-4 text-left"
                            >
                              <span className="text-cn-xs font-semibold text-cn-muted tabular-nums">
                                {String(position).padStart(2, "0")}
                              </span>
                              <span className="grid min-w-0 gap-0.5">
                                <span className="truncate font-semibold text-cn-ink">
                                  {course.title || "Course"}
                                </span>
                                {course.code && (
                                  <span className="text-cn-xs text-cn-muted">
                                    {course.code}
                                  </span>
                                )}
                              </span>
                              <ChevronDown
                                aria-hidden="true"
                                className={`h-[18px] w-[18px] flex-none text-cn-muted transition-transform duration-150 ${
                                  isOpen ? "rotate-180" : ""
                                }`}
                              />
                            </button>

                            {isOpen && (
                              <PathwayCourseOutline
                                slug={course.slug}
                                isOpen={isOpen}
                              />
                            )}
                          </div>
                        );
                      })}
                    </div>
                  ))}
              </div>
            );
          })}
        </div>
      ) : (
        <div className="overflow-hidden rounded-cn-lg border border-cn-rule">
          {groups[0]?.courses.map(({ entry, position }) => {
            const course = entry.course || {};
            const isOpen = openCourseIds.has(entry.id);
            return (
              <div
                key={entry.id}
                className="border-t border-cn-rule first:border-t-0"
              >
                <button
                  type="button"
                  onClick={() => toggleCourse(entry.id)}
                  aria-expanded={isOpen}
                  className="grid w-full grid-cols-[auto_minmax(0,1fr)_auto] items-center gap-4 bg-cn-paper-2 px-6 py-4 text-left"
                >
                  <span className="text-cn-xs font-semibold text-cn-muted tabular-nums">
                    {String(position).padStart(2, "0")}
                  </span>
                  <span className="grid min-w-0 gap-0.5">
                    <span className="truncate font-semibold text-cn-ink">
                      {course.title || "Course"}
                    </span>
                    {course.code && (
                      <span className="text-cn-xs text-cn-muted">
                        {course.code}
                      </span>
                    )}
                  </span>
                  <ChevronDown
                    aria-hidden="true"
                    className={`h-[18px] w-[18px] flex-none text-cn-muted transition-transform duration-150 ${
                      isOpen ? "rotate-180" : ""
                    }`}
                  />
                </button>

                {isOpen && (
                  <PathwayCourseOutline slug={course.slug} isOpen={isOpen} />
                )}
              </div>
            );
          })}
        </div>
      )}
    </section>
  );
}

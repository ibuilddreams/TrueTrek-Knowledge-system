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
// (Pathway > Tier > Course): a fifty-course bundle read as one list of fifty
// tells a buyer nothing about how it is meant to be worked through, while the
// same fifty under "Tier 1: Foundations (11 courses)" and three more does.
// The numbering stays running across the whole bundle rather than restarting
// in each band, because the number is the course's place in the pathway.
//
// A pathway with no bands renders exactly as it did before they existed — one
// unheaded block — so this is additive for every pathway whose courses are
// still unfiled.
//
// The server sends `courses` already sorted band-first
// (`pathways.services.PATHWAY_COURSE_ORDERING`), which is the order drawn here.
export default function PathwayCourseList({ courses, tiers }) {
  const groups = useMemo(
    () => numberCoursesAcrossGroups(groupCoursesByTier(courses, tiers)),
    [courses, tiers]
  );
  const [openIds, setOpenIds] = useState(() => new Set());

  const allIds = useMemo(
    () => groups.flatMap((group) => group.courses.map(({ entry }) => entry.id)),
    [groups]
  );
  const allOpen = allIds.length > 0 && openIds.size === allIds.length;

  function toggle(id) {
    setOpenIds((previous) => {
      const next = new Set(previous);
      if (next.has(id)) next.delete(id);
      else next.add(id);
      return next;
    });
  }

  if (allIds.length === 0) {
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
        {allIds.length > 1 && (
          <button
            type="button"
            onClick={() => setOpenIds(allOpen ? new Set() : new Set(allIds))}
            className="shrink-0 text-cn-sm font-semibold text-cn-accent hover:underline"
          >
            {allOpen ? "Collapse all" : "Expand all"}
          </button>
        )}
      </div>

      <div className="grid gap-6">
        {groups.map((group) => (
          <div key={group.key} className="grid gap-3">
            {group.label && (
              <div className="grid gap-1">
                <div className="flex flex-wrap items-baseline gap-x-3 gap-y-1">
                  <h3 className="text-cn-lg font-bold tracking-[-0.015em] text-cn-ink">
                    {group.label}
                  </h3>
                  <span className="text-cn-xs font-semibold text-cn-muted">
                    {group.courses.length} course
                    {group.courses.length === 1 ? "" : "s"}
                  </span>
                </div>
                {group.focusArea && (
                  <p className="text-cn-sm text-cn-ink-2">{group.focusArea}</p>
                )}
              </div>
            )}

            {group.courses.length === 0 ? (
              <p className="rounded-cn-lg border border-dashed border-cn-rule px-6 py-5 text-cn-sm text-cn-muted">
                Courses for this tier are still being published.
              </p>
            ) : (
              <div className="overflow-hidden rounded-cn-lg border border-cn-rule">
                {group.courses.map(({ entry, position }) => {
                  const course = entry.course || {};
                  const isOpen = openIds.has(entry.id);
                  return (
                    <div key={entry.id} className="border-t border-cn-rule first:border-t-0">
                      <button
                        type="button"
                        onClick={() => toggle(entry.id)}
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
                            <span className="text-cn-xs text-cn-muted">{course.code}</span>
                          )}
                        </span>
                        <ChevronDown
                          aria-hidden="true"
                          className={`h-[18px] w-[18px] flex-none text-cn-muted transition-transform duration-150 ${
                            isOpen ? "rotate-180" : ""
                          }`}
                        />
                      </button>

                      {isOpen && <PathwayCourseOutline slug={course.slug} isOpen={isOpen} />}
                    </div>
                  );
                })}
              </div>
            )}
          </div>
        ))}
      </div>
    </section>
  );
}

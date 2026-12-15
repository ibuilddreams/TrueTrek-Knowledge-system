"use client";

import { useState } from "react";
import { useEnrollAction } from "@/hooks/useEnrollAction";
import CourseCatalogCard from "@/components/features/courses/CourseCatalogCard";
import CourseSectionHeading from "@/components/features/courses/detail/CourseSectionHeading";

// "My courses (N)": the instructor's published courses, six at a time.
//
// It draws the catalog's own card (`CourseCatalogCard`) rather than a card of
// its own, so a course looks the same here as it does on /curriculum and in
// "More like this" on the course page — and "Enroll now" goes through
// `useEnrollAction`, the one implementation of that button, instead of this
// screen's old hand-rolled push into the portal.
const PAGE_SIZE = 6;

export default function InstructorCourses({ courses }) {
  const { enroll, enrollModal } = useEnrollAction();
  const [visibleCount, setVisibleCount] = useState(PAGE_SIZE);

  if (!courses?.length) return null;

  const remaining = courses.length - visibleCount;

  return (
    <section aria-labelledby="instructor-courses-heading">
      <CourseSectionHeading id="instructor-courses-heading" tone="cobalt">
        {`My courses (${courses.length})`}
      </CourseSectionHeading>

      <div className="grid grid-cols-1 gap-4 xl:grid-cols-2">
        {courses.slice(0, visibleCount).map((course, index) => (
          <CourseCatalogCard
            key={course.id}
            course={course}
            onRequestEnroll={enroll}
            revealDelay={index % 2}
          />
        ))}
      </div>

      {remaining > 0 && (
        <div className="mt-8 flex justify-center">
          <button
            type="button"
            onClick={() => setVisibleCount((count) => count + PAGE_SIZE)}
            className="inline-flex h-11 items-center justify-center rounded-cn-sm border border-cn-rule-strong bg-white px-6 text-cn-sm font-semibold text-cn-ink shadow-cn-1 transition-colors duration-150 ease-cn-out hover:border-cn-ink"
          >
            Show more courses ({remaining} remaining)
          </button>
        </div>
      )}

      {enrollModal}
    </section>
  );
}

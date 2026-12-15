"use client";

import { useRef } from "react";
import Link from "next/link";
import { useQuery } from "@tanstack/react-query";
import { ArrowLeft } from "lucide-react";
import { ROUTES } from "@/constants/routes";
import { getInstructor } from "@/services/instructorsService";
import { getApiErrorMessage } from "@/lib/apiErrors";
import useScrollReveal from "@/hooks/useScrollReveal";
import Loader from "@/components/ui/Loader";
import InstructorAbout from "./InstructorAbout";
import InstructorCourses from "./InstructorCourses";
import InstructorFeedbackSection from "./InstructorFeedbackSection";
import InstructorHero from "./InstructorHero";
import InstructorSkills from "./InstructorSkills";

// Public instructor page (/instructors/<id>), opened from a course page and
// from the homepage's expert strip. It is on the cobalt design system, like
// both of the pages that lead here — `SiteShell` paints the route to match.
export default function InstructorProfilePage({ instructorId }) {
  const pageRef = useRef(null);

  const query = useQuery({
    queryKey: ["instructor", String(instructorId)],
    queryFn: async () => (await getInstructor(instructorId)).data,
    retry: (count, error) => error?.status !== 404 && count < 2,
  });
  const instructor = query.data;

  // The course cards below carry the design's entry reveal, so this page has
  // to run the observer that un-hides them.
  useScrollReveal(pageRef, [instructor?.id]);

  if (query.isLoading) {
    return (
      <div className="bg-cn-paper pb-24 text-cn-ink">
        <div
          className="cn-container flex min-h-[60vh] items-center justify-center"
          aria-busy="true"
        >
          <Loader fullScreen={false} tone="cobalt" label="Loading instructor..." />
        </div>
      </div>
    );
  }

  if (query.isError || !instructor) {
    const isNotFound = query.error?.status === 404;
    return (
      <div className="bg-cn-paper py-16 text-cn-ink">
        <div className="cn-container">
          <Link
            href={ROUTES.CURRICULUM}
            className="inline-flex items-center gap-2 text-cn-sm font-semibold text-cn-accent no-underline hover:underline"
          >
            <ArrowLeft className="h-4 w-4" />
            Back to the curriculum
          </Link>
          <div
            role="alert"
            className="mt-6 rounded-cn-lg border border-cn-rule bg-white p-10 shadow-cn-1"
          >
            <h1 className="text-cn-2xl leading-[1.04] font-extrabold tracking-[-0.02em] text-cn-ink">
              {isNotFound ? "Instructor not found" : "Unable to load this instructor"}
            </h1>
            <p className="mt-3 max-w-[60ch] text-cn-ink-2">
              {isNotFound
                ? "This instructor page isn't available. Browse the curriculum to find courses."
                : getApiErrorMessage(query.error, "Please try again.")}
            </p>
            {!isNotFound && (
              <button
                type="button"
                onClick={() => query.refetch()}
                className="mt-5 text-cn-sm font-semibold text-cn-accent underline"
              >
                Retry
              </button>
            )}
          </div>
        </div>
      </div>
    );
  }

  return (
    <div
      id="instructor-profile"
      ref={pageRef}
      className="overflow-x-clip bg-cn-paper pb-24 text-cn-ink"
    >
      <InstructorHero instructor={instructor} />

      <div className="cn-container">
        {/* Without a skills card there is nothing to overlap the band, so the
            body supplies the space the card would otherwise have taken. */}
        <div className={instructor.skills?.length ? "" : "pt-16"}>
          <InstructorSkills skills={instructor.skills} />
        </div>

        {/* `grid-cols-1` rather than a bare `grid`: an implicit grid column is
            `auto`, which sizes to its content's max-content width — the course
            cards then push this track to ~1970px and overflow the container.
            Naming the column makes it `minmax(0, 1fr)` and the cards wrap. */}
        <div className="mt-16 grid grid-cols-1 gap-16">
          <InstructorAbout instructor={instructor} />
          <InstructorCourses courses={instructor.courses} />
          <InstructorFeedbackSection instructor={instructor} />
        </div>
      </div>
    </div>
  );
}

"use client";

import { useInfiniteQuery } from "@tanstack/react-query";
import { Star } from "lucide-react";
import { getInstructorFeedback } from "@/services/instructorsService";
import { pluralize } from "@/lib/courseOutline";
import CourseSuggestionCarousel from "@/components/ui/CourseSuggestionCarousel";
import CourseSectionHeading from "@/components/features/courses/detail/CourseSectionHeading";
import InstructorFeedbackCard from "./InstructorFeedbackCard";
import InstructorFeedbackForm from "./InstructorFeedbackForm";

const PAGE_SIZE = 12;

// "What people say": rating summary, a swipeable carousel of feedback (more
// loads on demand) and the student feedback form.
export default function InstructorFeedbackSection({ instructor }) {
  const { stats } = instructor;

  const query = useInfiniteQuery({
    queryKey: ["instructor-feedback", instructor.id],
    queryFn: async ({ pageParam }) =>
      (await getInstructorFeedback(instructor.id, { page: pageParam, pageSize: PAGE_SIZE }))?.data,
    initialPageParam: 1,
    getNextPageParam: (lastPage, pages) => (lastPage?.next ? pages.length + 1 : undefined),
  });

  const feedback = (query.data?.pages || []).flatMap((page) => page?.results || []);

  return (
    <section aria-labelledby="instructor-feedback-heading" className="space-y-6">
      <div className="flex flex-wrap items-end justify-between gap-3">
        <CourseSectionHeading id="instructor-feedback-heading" tone="cobalt">
          What people say
        </CourseSectionHeading>
        {stats.rating != null && (
          <p className="mb-6 inline-flex items-center gap-2 text-cn-sm text-cn-ink">
            {/* Gold, not cobalt: this is a rating readout sitting directly
                above cards whose `StarRating` draws gold stars, and two
                colours of star on one screen read as two different things.
                The stat rows elsewhere on this page are a different case —
                there the star is one icon among three and takes the row's
                colour. */}
            <Star className="h-4 w-4 fill-gold text-gold" aria-hidden="true" />
            <span className="font-semibold">{stats.rating.toFixed(1)}</span>
            <span className="text-cn-muted">· {pluralize(stats.reviews, "review")}</span>
          </p>
        )}
      </div>

      {query.isLoading ? (
        <p className="text-cn-sm text-cn-muted" aria-busy="true">
          Loading feedback…
        </p>
      ) : query.isError ? (
        <p className="text-cn-sm text-cn-muted">
          Couldn&apos;t load feedback.{" "}
          <button
            type="button"
            onClick={() => query.refetch()}
            className="font-semibold text-cn-accent underline"
          >
            Retry
          </button>
        </p>
      ) : feedback.length === 0 ? (
        <p className="rounded-cn-lg border border-dashed border-cn-rule-strong bg-cn-paper-2 px-6 py-5 text-cn-sm text-cn-muted">
          No feedback yet. Be the first to share your experience.
        </p>
      ) : (
        <>
          <CourseSuggestionCarousel ariaLabel="Student feedback" tone="cobalt">
            {feedback.map((item) => (
              <InstructorFeedbackCard
                key={item.id}
                feedback={item}
                tone="cobalt"
                className="w-[85%] shrink-0 snap-start sm:w-[calc(50%-10px)] lg:w-[calc(33.333%-14px)]"
              />
            ))}
          </CourseSuggestionCarousel>
          {query.hasNextPage && (
            <div className="flex justify-center">
              <button
                type="button"
                onClick={() => query.fetchNextPage()}
                disabled={query.isFetchingNextPage}
                className="inline-flex h-11 items-center justify-center rounded-cn-sm border border-cn-rule-strong bg-white px-6 text-cn-sm font-semibold text-cn-ink shadow-cn-1 transition-colors duration-150 ease-cn-out hover:border-cn-ink disabled:opacity-60"
              >
                {query.isFetchingNextPage ? "Loading..." : "Load more feedback"}
              </button>
            </div>
          )}
        </>
      )}

      <InstructorFeedbackForm instructor={instructor} />
    </section>
  );
}

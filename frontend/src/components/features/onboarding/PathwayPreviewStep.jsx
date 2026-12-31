"use client";

import { useQueries } from "@tanstack/react-query";
import { AlertCircle, ArrowLeft, ArrowRight, BookOpen } from "lucide-react";
import { getPublicPathwayById } from "@/services/pathwaysService";
import { formatCoursePrice } from "@/lib/store";
import {
  MembershipOfferNote,
  PathwayListPrice,
} from "@/components/features/pathways/PathwayMembershipOffer";
import Loader from "@/components/ui/Loader";
import { CN_BTN_PRIMARY, CN_BTN_SECONDARY } from "@/components/ui/cobaltStyles";

export default function PathwayPreviewStep({ selectedPathwayIds, onBack, onContinue }) {
  const pathwayQueries = useQueries({
    queries: selectedPathwayIds.map((id) => ({
      queryKey: ["onboarding-pathway-preview", id],
      queryFn: async () => {
        const response = await getPublicPathwayById(id);
        return response?.data;
      },
    })),
  });

  const isLoading = pathwayQueries.some((query) => query.isLoading);
  const isError = pathwayQueries.some((query) => query.isError);
  const pathways = pathwayQueries.map((query) => query.data).filter(Boolean);

  if (isLoading) {
    return (
      <div className="flex min-h-[320px] items-center justify-center" aria-busy="true">
        <Loader fullScreen={false} tone="cobalt" label="Loading pathway details..." />
      </div>
    );
  }

  return (
    <>
      <div>
        <h2 className="text-cn-2xl leading-[1.04] font-extrabold tracking-[-0.035em] text-cn-ink">
          Here&apos;s what you&apos;re getting.
        </h2>
        <p className="mt-2 text-cn-ink-2">
          Every course in your {pathways.length === 1 ? "pathway" : "pathways"},
          before you check out.
        </p>
      </div>

      {isError && (
        <p
          role="alert"
          className="flex items-start gap-2.5 rounded-cn-sm bg-cn-warn-bg px-4 py-3 text-cn-sm text-cn-warn"
        >
          <AlertCircle className="mt-0.5 h-4 w-4 shrink-0" />
          <span>
            Some pathway details couldn&apos;t be loaded. You can still continue.
          </span>
        </p>
      )}

      <div className="grid gap-4">
        {pathways.map((pathway) => {
          // Already sorted band-first by the server
          // (`pathways.services.PATHWAY_COURSE_ORDERING`).
          const sortedCourses = pathway.courses || [];

          return (
            <div
              key={pathway.id}
              className="grid gap-3 rounded-cn-lg border border-cn-rule bg-cn-paper-2 p-5"
            >
              <div className="flex items-baseline justify-between gap-3">
                <h3 className="text-cn-lg font-bold tracking-[-0.015em] text-cn-ink">
                  {pathway.name}
                </h3>
                {/* `as="text"`: the membership line is a link to /pricing
                    everywhere else, and a link out of the wizard one step
                    before checkout would lose somebody mid-signup. They are
                    told the offer exists; finding it can wait. */}
                <span className="shrink-0 text-right">
                  <PathwayListPrice pathway={pathway} size="sm" className="block" />
                  <span className="block text-cn-lg font-extrabold tracking-[-0.02em] text-cn-ink tabular-nums">
                    {formatCoursePrice(pathway.base_price)}
                  </span>
                </span>
              </div>

              <MembershipOfferNote as="text" compact className="-mt-1.5" />

              <p className="text-cn-sm text-cn-ink-2">
                {pathway.description || pathway.summary}
              </p>

              {/* A rail rather than a column. These bundles run to fifty
                  courses each, and a row apiece turned the last step before
                  checkout into a page of scrolling with the Continue button
                  somewhere off the bottom of it. This step sits in the
                  wizard's own panel, which has no room for the arrow buttons
                  the page rails carry, so what says there is more to the
                  right is the next card cut by the track's edge — a
                  scrollbar cannot be relied on to say it, since macOS paints
                  one only while a scroll is happening. */}
              {sortedCourses.length === 0 ? (
                <p className="text-cn-sm text-cn-muted">No courses attached yet.</p>
              ) : (
                <ul
                  aria-label={`Courses in ${pathway.name}`}
                  className="-mx-1 flex snap-x snap-mandatory gap-2.5 overflow-x-auto scroll-px-1 px-1 pb-2"
                >
                  {sortedCourses.map(({ course }) => {
                    // Every pathway course is titled "MT-101: Identity Beyond
                    // the Jersey" — code first — so printing the code again
                    // under it is the same string twice on one card. The CN
                    // academy courses are titled without one, and those keep
                    // the badge.
                    const code = course.code || "";
                    const titleCarriesCode = code && course.title?.startsWith(code);

                    return (
                      <li
                        key={course.id}
                        className="flex w-[180px] shrink-0 snap-start flex-col gap-2 rounded-cn-sm border border-cn-rule bg-white p-3 text-cn-sm"
                      >
                        <BookOpen className="h-4 w-4 shrink-0 text-cn-accent" />
                        <span className="line-clamp-3 leading-snug font-medium text-cn-ink">
                          {course.title}
                        </span>
                        {code && !titleCarriesCode && (
                          <span className="mt-auto text-cn-xs text-cn-muted">
                            {code}
                          </span>
                        )}
                      </li>
                    );
                  })}
                </ul>
              )}
            </div>
          );
        })}
      </div>

      <div className="flex items-center gap-3">
        <button type="button" onClick={onBack} className={CN_BTN_SECONDARY}>
          <ArrowLeft className="h-[18px] w-[18px]" />
          Back
        </button>
        <button
          type="button"
          onClick={onContinue}
          className={`${CN_BTN_PRIMARY} flex-1`}
        >
          Continue to checkout
          <ArrowRight className="h-[18px] w-[18px]" />
        </button>
      </div>
    </>
  );
}

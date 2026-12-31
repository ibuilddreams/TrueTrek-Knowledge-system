"use client";

import { useQuery } from "@tanstack/react-query";
import { AlertCircle, BookOpen, Layers, Route, ShoppingCart } from "lucide-react";
import { getPublicPathwayById } from "@/services/pathwaysService";
import { getApiErrorMessage } from "@/lib/apiErrors";
import { formatCoursePrice } from "@/lib/store";
import Modal from "@/components/ui/Modal";
import Loader from "@/components/ui/Loader";

// Read-only look inside a pathway before buying it: what it is, everything it
// includes, what it costs, and a single "Purchase" call to action.
export default function PathwayPreviewModal({ pathway, isOpen, onClose, onPurchase }) {
  const pathwayId = pathway?.id;

  const { data, isLoading, isError, error, refetch } = useQuery({
    queryKey: ["public-pathway-detail", pathwayId],
    queryFn: async () => {
      const response = await getPublicPathwayById(pathwayId);
      return response?.data || null;
    },
    enabled: isOpen && Boolean(pathwayId),
  });

  // Left in the order the server sent: `courses` arrives sorted band-first
  // (`pathways.services.PATHWAY_COURSE_ORDERING`), and re-sorting on `order`
  // alone would quietly disagree with it.
  const courses = (data?.courses || []).filter((entry) => entry.course);
  const description = data?.description || data?.summary || pathway?.summary;

  const bundlePrice = Number(data?.base_price ?? pathway?.base_price) || 0;
  const coursesValue = courses.reduce(
    (sum, entry) => sum + (Number(entry.course.amount) || 0),
    0,
  );
  const savings = coursesValue - bundlePrice;
  const showSavings = bundlePrice > 0 && savings > 0;
  const savingsPercent = showSavings ? Math.round((savings / coursesValue) * 100) : 0;

  return (
    <Modal
      isOpen={isOpen}
      onClose={onClose}
      icon={Route}
      title={pathway?.name}
      subtitle="Pathway preview"
      maxWidth="max-w-2xl"
    >
      {isLoading && (
        <div className="flex items-center justify-center py-12">
          <Loader fullScreen={false} tone="portal" label="Loading pathway..." />
        </div>
      )}

      {isError && (
        <div className="text-center py-8">
          <div className="w-12 h-12 bg-cn-p-bad-bg border border-cn-p-bad-bg text-cn-p-bad rounded-2xl flex items-center justify-center mx-auto mb-4">
            <AlertCircle className="w-6 h-6" />
          </div>
          <p className="text-sm text-cn-p-ink-2 mb-4">
            {getApiErrorMessage(error, "Unable to load this pathway right now.")}
          </p>
          <button
            type="button"
            onClick={() => refetch()}
            className="px-4 py-2.5 bg-cn-p-accent hover:bg-cn-p-accent-hover text-white text-xs font-semibold rounded-lg shadow-sm transition cursor-pointer"
          >
            Try again
          </button>
        </div>
      )}

      {!isLoading && !isError && data && (
        <div className="space-y-5">
          {description && (
            <p className="text-sm font-light leading-relaxed text-cn-p-ink-2 whitespace-pre-line">
              {description}
            </p>
          )}

          <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4 rounded-xl border border-cn-p-line bg-cn-p-soft p-4">
            <div>
              <p className="text-[11px] font-semibold text-cn-p-ink-2">
                Pathway price
              </p>
              <div className="flex items-baseline flex-wrap gap-x-2.5 gap-y-0.5">
                <span className="text-2xl font-extrabold tracking-[-0.02em] text-cn-p-ink tabular-nums">
                  {formatCoursePrice(bundlePrice)}
                </span>
                {showSavings && (
                  <span className="text-xs font-light text-cn-p-ink-2">
                    <span className="line-through">{formatCoursePrice(coursesValue)}</span>
                    <span className="ml-1.5 font-semibold text-cn-p-ok">
                      Save {savingsPercent}%
                    </span>
                  </span>
                )}
              </div>
              <p className="mt-0.5 flex items-center gap-1.5 text-xs font-light text-cn-p-ink-2">
                <Layers className="w-3.5 h-3.5" />
                {courses.length} course{courses.length === 1 ? "" : "s"} included
              </p>
            </div>
            <button
              type="button"
              onClick={() => onPurchase(pathway)}
              disabled={courses.length === 0}
              className="inline-flex items-center justify-center gap-2 px-6 py-3 rounded-xl bg-cn-p-accent hover:bg-cn-p-accent-hover text-white text-xs font-semibold shadow-sm transition disabled:opacity-60 disabled:cursor-not-allowed cursor-pointer"
            >
              <ShoppingCart className="w-4 h-4" />
              Purchase pathway
            </button>
          </div>

          <div>
            <div className="mb-3 flex items-baseline justify-between gap-3">
              <p className="text-[11px] font-semibold text-cn-p-ink-2">
                What&apos;s inside
              </p>
              {courses.length > 1 && (
                <p className="text-[11px] font-light text-cn-p-ink-2">
                  Scroll for more
                </p>
              )}
            </div>
            {courses.length === 0 ? (
              <p className="text-sm font-light text-cn-p-ink-2 py-6 text-center rounded-xl border border-dashed border-cn-p-line">
                No courses have been added to this pathway yet.
              </p>
            ) : (
              // A rail rather than a column. A fifty-course bundle listed one
              // row per course made this dialog a scroll of its own, with the
              // price and the Purchase button above it off the top long
              // before the list ended. There is no room inside a dialog for
              // the arrow buttons the page rails carry, so what says there is
              // more to the right is the next card cut by the track's edge,
              // helped by the "Scroll for more" label on the heading — a
              // scrollbar cannot be relied on to do it, since macOS paints
              // one only while a scroll is happening. The negative inset lets
              // a card's border sit flush with the dialog's own padding while
              // the track still scrolls to its ends.
              <ul
                aria-label={`Courses in ${pathway?.name || "this pathway"}`}
                className="-mx-1 flex snap-x snap-mandatory gap-3 overflow-x-auto scroll-px-1 px-1 pb-2"
              >
                {courses.map((entry, index) => {
                  const course = entry.course;
                  return (
                    <li
                      key={entry.id}
                      className="flex w-[172px] shrink-0 snap-start flex-col gap-2.5 rounded-xl border border-cn-p-line bg-cn-p-page p-3"
                    >
                      <div className="flex items-baseline justify-between gap-2">
                        <span className="text-[11px] font-semibold tabular-nums text-cn-p-ink-2">
                          {String(index + 1).padStart(2, "0")}
                        </span>
                        <span className="text-xs font-semibold tabular-nums text-cn-p-ink-2">
                          {formatCoursePrice(course.amount)}
                        </span>
                      </div>

                      <div className="flex h-20 w-full items-center justify-center overflow-hidden rounded-lg border border-cn-p-line bg-cn-p-card">
                        {course.image ? (
                          // eslint-disable-next-line @next/next/no-img-element
                          <img
                            src={course.image}
                            alt=""
                            className="h-full w-full object-cover"
                            referrerPolicy="no-referrer"
                          />
                        ) : (
                          <BookOpen className="h-4 w-4 text-cn-p-ink-2" />
                        )}
                      </div>

                      <p className="line-clamp-3 text-sm leading-snug font-semibold text-cn-p-ink">
                        {course.title}
                      </p>

                      {course.code && (
                        <p className="mt-auto text-[11px] font-semibold tracking-wide text-cn-p-ink-2 uppercase">
                          {course.code}
                        </p>
                      )}
                    </li>
                  );
                })}
              </ul>
            )}
          </div>

          <p className="text-xs font-light text-cn-p-ink-2">
            Purchasing enrolls you in every course above, ready to start right away in
            My courses.
          </p>
        </div>
      )}
    </Modal>
  );
}

"use client";

// The shape of an `ExpertCard` while the profiles are still loading: the same
// portrait box, name and headline lines, and footer rule, so the grid holds
// its height instead of jumping when the real cards land.
export default function ExpertCardSkeleton() {
  return (
    <div
      aria-hidden="true"
      className="flex flex-col overflow-hidden rounded-cn-lg border border-cn-rule bg-white shadow-cn-1"
    >
      <div className="aspect-[4/5] w-full animate-pulse bg-cn-paper-2" />
      <div className="flex flex-1 flex-col p-5">
        <div className="h-4 w-2/3 animate-pulse rounded bg-cn-paper-2" />
        <div className="mt-3 h-3 w-full animate-pulse rounded bg-cn-paper-2" />
        <div className="mt-2 h-3 w-4/5 animate-pulse rounded bg-cn-paper-2" />
        <div className="mt-auto pt-5">
          <div className="border-t border-cn-rule pt-4">
            <div className="h-3 w-1/2 animate-pulse rounded bg-cn-paper-2" />
          </div>
        </div>
      </div>
    </div>
  );
}

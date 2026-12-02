"use client";

import {
  AlertTriangle,
  CircleSlash,
  ListChecks,
  Quote,
  ThumbsUp,
} from "lucide-react";
import BrandIdentityPanel from "./BrandIdentityPanel";
import BrandKitGapsPanel from "./BrandKitGapsPanel";
import BrandKitPreview from "./BrandKitPreview";
import BrandKitReviewStrip from "./BrandKitReviewStrip";
import ReviewFindingList from "./ReviewFindingList";
import SponsorMatchPanel from "./SponsorMatchPanel";
import TeamIntroPanel from "./TeamIntroPanel";

/**
 * A finished brand kit and everything that hangs off it.
 *
 * The order is the order the student works through it: what it scored, what
 * the sponsor said, what to go and fix, the page itself, then — only once the
 * score clears the bar — who to send it to and whether we should introduce
 * them. The findings are rendered by the same `ReviewFindingList` the uploader
 * uses, because it is literally the same review.
 */
export default function BrandKitResult({
  kit,
  onRebuild,
  onValidate,
  isValidating,
  onStartMatching,
  isStartingMatches,
  onShare,
  isSharing,
}) {
  const review = kit.review;
  const isScored = review?.status === "COMPLETED" && review.is_media_kit !== false;
  const missing = review?.missing_elements || [];

  return (
    <div className="space-y-5">
      <BrandKitReviewStrip
        kit={kit}
        onValidate={onValidate}
        isValidating={isValidating}
        onRebuild={onRebuild}
      />

      {isScored && review.sponsor_verdict && (
        <div className="relative overflow-hidden rounded-2xl border border-cn-p-line bg-cn-p-page p-6">
          <div className="flex gap-4">
            <Quote className="h-6 w-6 shrink-0 text-cn-p-warn" />
            <div className="min-w-0">
              <p className="mb-2 text-[10px] font-semibold text-cn-p-ink-2">
                What the sponsor said
              </p>
              <p className="text-sm leading-relaxed font-light text-cn-p-ink italic">
                {review.sponsor_verdict}
              </p>
            </div>
          </div>
        </div>
      )}

      <BrandKitGapsPanel gaps={kit.gaps_to_fill || []} />

      {isScored && (
        <>
          <ReviewFindingList
            title="Fix these first"
            icon={ListChecks}
            findings={review.recommendations || []}
            tone="neutral"
            numbered
            emptyLabel="No recommendations were returned for this kit."
          />

          <div className="grid grid-cols-1 gap-5 lg:grid-cols-2">
            <ReviewFindingList
              title="What's working"
              icon={ThumbsUp}
              findings={review.strengths || []}
              tone="positive"
              emptyLabel="No strengths were identified — start with the fixes above."
            />
            <ReviewFindingList
              title="What's holding you back"
              icon={AlertTriangle}
              findings={review.weaknesses || []}
              tone="negative"
              emptyLabel="No weaknesses were flagged."
            />
          </div>

          {missing.length > 0 && (
            <div className="rounded-2xl border border-cn-p-line bg-cn-p-card p-5 shadow-sm">
              <div className="mb-4 flex items-center gap-3">
                <div className="flex h-9 w-9 shrink-0 items-center justify-center rounded-xl border border-transparent bg-cn-p-bad-bg text-cn-p-bad">
                  <CircleSlash className="h-4 w-4" />
                </div>
                <h3 className="text-sm font-bold text-cn-p-ink">Missing from your kit</h3>
                <span className="ml-auto text-[11px] tabular-nums text-cn-p-ink-2">
                  {missing.length}
                </span>
              </div>
              <ul className="flex flex-wrap gap-2">
                {missing.map((element) => (
                  <li
                    key={element}
                    className="inline-flex items-center rounded-lg border border-cn-p-bad-bg bg-cn-p-bad-bg px-3 py-1.5 text-[11px] text-cn-p-bad"
                  >
                    {element}
                  </li>
                ))}
              </ul>
            </div>
          )}
        </>
      )}

      <BrandKitPreview kit={kit} />

      <BrandIdentityPanel voice={kit.brand_voice} palette={kit.color_palette || []} />

      <SponsorMatchPanel
        kit={kit}
        onStartMatching={onStartMatching}
        isStarting={isStartingMatches}
      />

      <TeamIntroPanel kit={kit} onShare={onShare} isSharing={isSharing} />
    </div>
  );
}

"use client";

import { useState } from "react";
import { AlertCircle, Download, Loader2, ShieldCheck } from "lucide-react";
import { downloadBrandKitDocument } from "@/services/brandValidatorService";
import { formatDateTime } from "@/lib/adminFormatters";
import { getApiErrorMessage } from "@/lib/apiErrors";
import { toastError } from "@/lib/toast";
import PortalCard from "../shell/PortalCard";
import { PortalButton } from "../shell/PortalUI";
import BrandScoreGauge from "./BrandScoreGauge";

/**
 * The kit's header: its score, its PDF, and what the review is doing.
 *
 * The review is the *same* Brand Validator a student gets for a kit they
 * uploaded themselves — this is the one screen where it arrives without being
 * asked for, so the strip has to say plainly which of four states it is in:
 * still running, finished with a score, finished badly, or never started
 * (and why). A review that failed is a button to press rather than something
 * to wait for, and saying the wrong one leaves a student watching a screen
 * that never changes.
 */
export default function BrandKitReviewStrip({ kit, onValidate, isValidating, onRebuild }) {
  const [isDownloading, setIsDownloading] = useState(false);

  const review = kit.review;
  const isReviewing = review && ["PENDING", "PROCESSING"].includes(review.status);
  const isScored = review?.status === "COMPLETED" && review.is_media_kit !== false;
  const hasFailed = review?.status === "FAILED";
  const canStartReview = !isReviewing && !isScored;

  /**
   * The PDF comes back as a blob rather than a link, because the document is
   * served behind an owner check and a plain `<a href>` carries no token —
   * the same download path `ClassSessionCard` uses for class notes.
   */
  const handleDownload = async () => {
    if (isDownloading) return;
    setIsDownloading(true);
    try {
      const { blob, filename } = await downloadBrandKitDocument(kit.id);
      const url = URL.createObjectURL(blob);
      const link = document.createElement("a");
      link.href = url;
      link.download = filename || "media-kit.pdf";
      document.body.appendChild(link);
      link.click();
      link.remove();
      URL.revokeObjectURL(url);
    } catch (error) {
      toastError(getApiErrorMessage(error, "Couldn't download your media kit."));
    } finally {
      setIsDownloading(false);
    }
  };

  const subtitle = () => {
    if (isScored) {
      return (
        review.summary ||
        "A local business owner read your kit and scored how ready it is to send."
      );
    }
    if (isReviewing) {
      return "A local business owner is reading it now. Your score lands here in under a minute.";
    }
    if (hasFailed) {
      return review.error_message || "The review didn't finish. Run it again.";
    }
    return kit.validation_note || "This kit hasn't been reviewed yet.";
  };

  return (
    <PortalCard className="p-6">
      <div className="flex flex-col items-center gap-6 sm:flex-row sm:items-start">
        {isScored ? (
          <BrandScoreGauge score={review.overall_score} verdict={review.verdict} />
        ) : (
          <span
            className={`grid h-[136px] w-[136px] flex-none place-items-center rounded-full border-[9px] border-cn-p-track ${
              hasFailed ? "text-cn-p-bad" : "text-cn-p-ink-2"
            }`}
          >
            {isReviewing ? (
              <Loader2 className="h-7 w-7 animate-spin text-cn-p-accent" />
            ) : hasFailed ? (
              <AlertCircle className="h-7 w-7" />
            ) : (
              <ShieldCheck className="h-7 w-7" />
            )}
          </span>
        )}

        <div className="min-w-0 flex-1 text-center sm:text-left">
          <h3 className="text-lg font-bold text-cn-p-ink">Your media kit is ready</h3>
          <p className="mt-1.5 text-[13px] leading-relaxed font-light text-cn-p-ink-2">
            {subtitle()}
          </p>

          {kit.completed_at && (
            <p className="mt-2.5 text-[11px] font-light text-cn-p-ink-2">
              Built {formatDateTime(kit.completed_at)}
            </p>
          )}

          <div className="mt-4 flex flex-wrap justify-center gap-2.5 sm:justify-start">
            {kit.has_pdf && (
              <PortalButton size="sm" onClick={handleDownload} disabled={isDownloading}>
                <Download className="h-3.5 w-3.5" />
                {isDownloading ? "Preparing..." : "Download the PDF"}
              </PortalButton>
            )}
            {canStartReview && (
              <PortalButton variant="sec" size="sm" onClick={onValidate} disabled={isValidating}>
                <ShieldCheck className="h-3.5 w-3.5" />
                {isValidating ? "Starting..." : hasFailed ? "Run the review again" : "Run the review"}
              </PortalButton>
            )}
            <PortalButton variant="sec" size="sm" onClick={onRebuild}>
              Edit my answers and rebuild
            </PortalButton>
          </div>
        </div>
      </div>

      {review?.status === "COMPLETED" && review.is_media_kit === false && (
        <p className="mt-5 flex gap-2.5 rounded-cn-p-sm border border-cn-p-warn-bg bg-cn-p-warn-bg/40 p-3.5 text-[13px] leading-relaxed text-cn-p-ink">
          <AlertCircle className="mt-0.5 h-4 w-4 shrink-0 text-cn-p-warn" />
          <span>
            The reviewer couldn&apos;t read this as a media kit. That usually means your answers
            were too thin to build a page from — add more detail and rebuild.
          </span>
        </p>
      )}
    </PortalCard>
  );
}

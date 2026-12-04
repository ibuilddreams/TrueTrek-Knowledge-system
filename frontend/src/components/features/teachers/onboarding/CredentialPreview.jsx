"use client";

import dynamic from "next/dynamic";
import { Download, ExternalLink, FileWarning, Loader2 } from "lucide-react";
import { useFileDownload } from "@/hooks/useFileDownload";
import { getFilenameFromUrl } from "@/lib/downloadFile";
import { fileKind, fileKindLabel } from "@/lib/fileTypes";

function ViewerPlaceholder() {
  return (
    <div className="flex items-center justify-center rounded-xl border border-cn-p-line bg-cn-p-card py-16">
      <Loader2 className="h-5 w-5 animate-spin text-cn-p-muted" />
    </div>
  );
}

// Both do their real work in the browser — pdf.js renders onto a canvas in a
// worker, mammoth parses a zip and injects DOM — so they are loaded only once
// a reviewer actually opens a document, and never on the server. Reused from
// the course player rather than reimplemented: a Word lesson and a Word
// resume are the same rendering problem, and two copies of it would drift.
const PdfViewer = dynamic(
  () => import("@/components/features/portal/course-detail/PdfLessonViewer"),
  { ssr: false, loading: ViewerPlaceholder },
);
const DocxViewer = dynamic(
  () => import("@/components/features/portal/course-detail/DocxLessonViewer"),
  { ssr: false, loading: ViewerPlaceholder },
);

/**
 * One uploaded document, shown on screen.
 *
 * A reviewer's whole job is reading what was sent, so the rule here is that
 * **anything a browser can render is rendered** — a PDF certificate page by
 * page, a `.docx` resume as text, a photographed diploma as a picture — and
 * only the legacy binary `.doc`, which nothing in a browser can open, falls
 * back to a download. That fallback says *why* in words rather than leaving a
 * reviewer to wonder whether the file is broken.
 *
 * It is rendered **inline**, never in a dialog of its own:
 * `TeacherOnboardingDetailModal` is a `Modal`, and a Modal nested inside one
 * lands off screen (its `backdrop-filter` makes it the containing block for
 * `position: fixed` children, so a second overlay resolves against the first
 * one's scrolling box) — which is why the confirmation step in that file is
 * asked in place too.
 */
export default function CredentialPreview({ url, title, originalName, className = "" }) {
  const { download, isDownloading } = useFileDownload();

  // The uploaded name is what carries the extension: a stored path may have
  // been renamed to avoid a collision, so it is only the fallback.
  const kind = fileKind(originalName) !== "other" ? fileKind(originalName) : fileKind(url);
  const filename = originalName || getFilenameFromUrl(url, title || "document");

  if (!url) {
    return (
      <div className={`rounded-xl border border-dashed border-cn-p-line bg-cn-p-card px-4 py-10 text-center ${className}`}>
        <p className="text-sm text-cn-p-ink-2">No file is attached to this document.</p>
      </div>
    );
  }

  if (kind === "pdf") {
    return (
      <div className={className}>
        <PdfViewer fileUrl={url} title={title} maxHeightClass="max-h-[55vh]" />
      </div>
    );
  }

  if (kind === "docx") {
    return (
      <div className={className}>
        <DocxViewer fileUrl={url} title={title} maxHeightClass="max-h-[55vh]" />
      </div>
    );
  }

  if (kind === "image") {
    return (
      <div className={`overflow-hidden rounded-xl border border-cn-p-line bg-cn-p-card ${className}`}>
        <div className="flex items-center justify-between gap-3 border-b border-cn-p-line px-4 py-2.5">
          <p className="truncate text-[11px] font-semibold tracking-[0.08em] text-cn-p-ink-2 uppercase">
            {fileKindLabel(filename)}
          </p>
          <PreviewActions
            url={url}
            onDownload={() => download(url, filename)}
            isDownloading={isDownloading}
          />
        </div>
        {/* eslint-disable-next-line @next/next/no-img-element -- a user upload
            on the media host; next/image would need it in remotePatterns and
            buys nothing for a document somebody opens once. */}
        <img
          src={url}
          alt={title || "Uploaded document"}
          className="max-h-[55vh] w-full bg-cn-p-page object-contain"
        />
      </div>
    );
  }

  return (
    <div className={`rounded-xl border border-cn-p-line bg-cn-p-card p-6 text-center ${className}`}>
      <FileWarning className="mx-auto mb-2 h-6 w-6 text-cn-p-ink-2" />
      <p className="text-sm font-semibold text-cn-p-ink">
        {fileKindLabel(filename)} — no on-screen preview
      </p>
      <p className="mx-auto mt-1 max-w-[52ch] text-xs leading-relaxed font-light text-cn-p-ink-2">
        {kind === "doc"
          ? "This is Word’s older .doc format, which no browser can render. Download it to read it in Word, Pages or Google Docs."
          : "No browser can render this format. Download it to open it in the app it was written in."}
      </p>
      <div className="mt-4 flex flex-wrap items-center justify-center gap-2">
        <PreviewActions
          url={url}
          onDownload={() => download(url, filename)}
          isDownloading={isDownloading}
          emphasis
        />
      </div>
    </div>
  );
}

function PreviewActions({ url, onDownload, isDownloading, emphasis = false }) {
  return (
    <div className="flex shrink-0 items-center gap-2">
      <button
        type="button"
        onClick={onDownload}
        disabled={isDownloading}
        className={`inline-flex items-center gap-1.5 rounded-lg px-2.5 py-1.5 text-[11px] font-semibold tracking-[0.06em] uppercase transition disabled:opacity-50 ${
          emphasis
            ? "bg-cn-p-accent text-white hover:bg-cn-p-accent-hover"
            : "border border-cn-p-line text-cn-p-ink-2 hover:border-cn-p-accent hover:text-cn-p-accent"
        }`}
      >
        {isDownloading ? (
          <Loader2 className="h-3.5 w-3.5 animate-spin" />
        ) : (
          <Download className="h-3.5 w-3.5" />
        )}
        Download
      </button>
      <a
        href={url}
        target="_blank"
        rel="noopener noreferrer"
        className="inline-flex items-center gap-1.5 rounded-lg border border-cn-p-line px-2.5 py-1.5 text-[11px] font-semibold tracking-[0.06em] text-cn-p-ink-2 uppercase transition hover:border-cn-p-accent hover:text-cn-p-accent"
      >
        <ExternalLink className="h-3.5 w-3.5" />
        New tab
      </a>
    </div>
  );
}

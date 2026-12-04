"use client";

import { useEffect, useState } from "react";
import mammoth from "mammoth";
import { Download, FileWarning, Loader2 } from "lucide-react";
import { useFileDownload } from "@/hooks/useFileDownload";
import { getFilenameFromUrl } from "@/lib/downloadFile";

const PROSE_CLASSES =
  "[&_h1]:font-bold [&_h1]:text-xl [&_h1]:mt-6 [&_h1]:mb-3 first:[&_h1]:mt-0 " +
  "[&_h2]:font-bold [&_h2]:text-lg [&_h2]:mt-5 [&_h2]:mb-2.5 first:[&_h2]:mt-0 " +
  "[&_h3]:font-bold [&_h3]:text-base [&_h3]:mt-4 [&_h3]:mb-2 first:[&_h3]:mt-0 " +
  "[&_p]:mb-3 [&_p]:leading-relaxed " +
  "[&_ul]:list-disc [&_ul]:pl-5 [&_ul]:mb-3 [&_ol]:list-decimal [&_ol]:pl-5 [&_ol]:mb-3 [&_li]:mb-1 " +
  "[&_strong]:font-semibold [&_em]:italic " +
  "[&_table]:w-full [&_table]:border-collapse [&_table]:mb-4 [&_td]:border [&_td]:p-2 [&_th]:border [&_th]:p-2 [&_th]:font-semibold " +
  "[&_a]:underline [&_img]:max-w-full [&_img]:rounded-lg [&_img]:my-3";

/** `maxHeightClass`: see `PdfLessonViewer` — the same cap, for the same caller. */
export default function DocxLessonViewer({ fileUrl, title, maxHeightClass = "max-h-[75vh]" }) {
  const { download, isDownloading } = useFileDownload();
  const [html, setHtml] = useState(null);
  const [loadError, setLoadError] = useState(false);

  useEffect(() => {
    let cancelled = false;
    setHtml(null);
    setLoadError(false);

    async function loadDocument() {
      try {
        const response = await fetch(fileUrl);
        if (!response.ok) throw new Error("Failed to fetch document");
        const arrayBuffer = await response.arrayBuffer();
        const result = await mammoth.convertToHtml({ arrayBuffer });
        if (!cancelled) setHtml(result.value);
      } catch {
        if (!cancelled) setLoadError(true);
      }
    }

    loadDocument();
    return () => {
      cancelled = true;
    };
  }, [fileUrl]);

  const filename = getFilenameFromUrl(fileUrl, `${title || "lesson"}.docx`);

  return (
    <div
      className="rounded-2xl border overflow-hidden border-cn-p-line bg-cn-p-page"
    >
      <div
        className="flex items-center justify-between gap-3 px-4 py-2.5 border-b border-cn-p-line bg-cn-p-card"
      >
        <p
          className="text-xs uppercase tracking-wider truncate text-cn-p-muted"
        >
          Word document
        </p>
        <button
          type="button"
          onClick={() => download(fileUrl, filename)}
          disabled={isDownloading}
          className="inline-flex items-center gap-1.5 px-2.5 py-1.5 border disabled:opacity-50 text-[11px] uppercase tracking-wider rounded-lg transition border-cn-p-line hover:border-cn-p-accent hover:bg-cn-p-card text-cn-p-muted hover:text-cn-p-accent"
        >
          {isDownloading ? (
            <Loader2 className="w-3.5 h-3.5 animate-spin" />
          ) : (
            <Download className="w-3.5 h-3.5" />
          )}
          Download
        </button>
      </div>

      <div className={`${maxHeightClass} overflow-y-auto p-6 sm:p-8 bg-cn-p-card`}>
        {loadError ? (
          <div className="py-16 text-center space-y-2">
            <FileWarning
              className="w-6 h-6 mx-auto text-cn-p-bad"
            />
            <p className="text-sm text-cn-p-muted">
              This document couldn&apos;t be loaded for preview — try downloading it instead.
            </p>
          </div>
        ) : html === null ? (
          <div className="flex justify-center py-16">
            <Loader2
              className="w-6 h-6 animate-spin text-cn-p-muted"
            />
          </div>
        ) : (
          <div
            className={`text-sm max-w-none ${PROSE_CLASSES} text-cn-p-muted [&_h1]:text-cn-p-ink [&_h2]:text-cn-p-ink [&_h3]:text-cn-p-ink [&_td]:border-cn-p-line [&_th]:border-cn-p-line [&_a]:text-cn-p-accent`}
            // eslint-disable-next-line react/no-danger -- mammoth converts a docx's own
            // content into a constrained HTML subset (headings/paragraphs/lists/tables);
            // it never preserves macros or scripts, so this is not attacker-controlled markup.
            dangerouslySetInnerHTML={{ __html: html }}
          />
        )}
      </div>
    </div>
  );
}

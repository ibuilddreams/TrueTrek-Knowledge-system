"use client";

import { useState } from "react";
import { useQuery } from "@tanstack/react-query";
import {
  AlertTriangle,
  Download,
  Loader2,
  MonitorPlay,
  ShieldCheck,
} from "lucide-react";
import {
  getExamRecordingSegment,
  getExamSessionReview,
  getExamSessions,
} from "@/services/examIntegrityService";
import { formatDateTime } from "@/lib/adminFormatters";
import { toastError } from "@/lib/toast";

/**
 * What happened in the room while one paper was sat.
 *
 * Keyed on the **attempt**, not on a session id, because that is the handle
 * every teacher-facing screen already holds — a sitting is read beside the
 * paper it belongs to. It renders nothing at all for an attempt that was
 * never supervised, so the caller can drop it in unconditionally.
 *
 * Two things here are deliberate.
 *
 * **The ordinary events are shown, not just the violations.** A reviewer
 * deciding what a flag means needs the shape of the whole sitting — when it
 * opened, when the recording started, when it ended — because three copy
 * attempts in the first minute and three spread over an hour are different
 * stories, and a list of only the bad ones hides which one this is.
 *
 * **A recording is downloaded as a blob, never linked.** It has no URL of
 * its own: the file is streamed behind a per-course permission check, which
 * is the point, because this is video of a named child's desktop. That is
 * the rule `ClassSessionCard` follows for a class's notes, and it matters
 * more here.
 */
export default function ExamSessionReviewPanel({ attemptId, skin = (value) => value }) {
  const [downloadingId, setDownloadingId] = useState(null);

  const listQuery = useQuery({
    queryKey: ["examSessionForAttempt", attemptId],
    queryFn: async () => {
      const response = await getExamSessions({ attempt: attemptId, pageSize: 1 });
      return response?.data?.results?.[0] || null;
    },
    enabled: Boolean(attemptId),
  });

  const sessionId = listQuery.data?.id;

  const detailQuery = useQuery({
    queryKey: ["examSessionReview", sessionId],
    queryFn: async () => {
      const response = await getExamSessionReview(sessionId);
      return response?.data || null;
    },
    enabled: Boolean(sessionId),
  });

  // An attempt that was never supervised is the common case, and it renders
  // nothing rather than an empty panel saying so.
  if (listQuery.isLoading || !sessionId) return null;

  const session = detailQuery.data;
  if (detailQuery.isLoading || !session) {
    return (
      <div className="flex justify-center py-4" aria-busy="true">
        <Loader2 aria-hidden="true" className="h-4 w-4 animate-spin text-stone-400" />
      </div>
    );
  }

  async function handleDownload(segment) {
    setDownloadingId(segment.id);
    try {
      const blob = await getExamRecordingSegment(segment.id);
      const url = URL.createObjectURL(blob);
      const link = document.createElement("a");
      link.href = url;
      link.download = `exam-${session.id}-part-${segment.index + 1}.webm`;
      document.body.appendChild(link);
      link.click();
      link.remove();
      URL.revokeObjectURL(url);
    } catch {
      toastError("Unable to open that part of the recording.");
    } finally {
      setDownloadingId(null);
    }
  }

  const violations = session.events.filter((event) => event.severity === "VIOLATION");

  return (
    <div className={skin("rounded-xl border border-stone-200 p-4")}>
      <div className="mb-3 flex flex-wrap items-center gap-2">
        <span className={skin("inline-flex items-center gap-1.5 text-sm font-bold text-stone-800")}>
          <ShieldCheck aria-hidden="true" className="h-4 w-4" />
          Supervised sitting
        </span>
        {violations.length > 0 ? (
          <span className={skin("inline-flex items-center gap-1 rounded-full bg-rose-50 px-2.5 py-0.5 text-[11px] font-semibold text-rose-600")}>
            <AlertTriangle aria-hidden="true" className="h-3 w-3" />
            {violations.length} flagged
          </span>
        ) : (
          <span className={skin("rounded-full bg-emerald-50 px-2.5 py-0.5 text-[11px] font-semibold text-emerald-700")}>
            Nothing flagged
          </span>
        )}
        {session.guardian_notified_at && (
          <span className={skin("text-[11px] text-stone-400")}>
            Home notified {formatDateTime(session.guardian_notified_at)}
          </span>
        )}
      </div>

      <ol className="m-0 max-h-[30vh] list-none space-y-1.5 overflow-y-auto p-0 pr-1">
        {session.events.map((event) => (
          <li
            key={event.id}
            className={skin(
              `flex items-baseline justify-between gap-3 rounded-lg px-2.5 py-1.5 text-[13px] ${
                event.severity === "VIOLATION"
                  ? "bg-rose-50 text-rose-700"
                  : "bg-stone-50 text-stone-600"
              }`,
            )}
          >
            <span className="min-w-0">
              {event.event_label}
              {event.detail ? ` — ${event.detail}` : ""}
            </span>
            <span className={skin("shrink-0 text-[11px] tabular-nums text-stone-400")}>
              {formatDateTime(event.created_at)}
            </span>
          </li>
        ))}
      </ol>

      {session.recording_segments.length > 0 && (
        <div className="mt-3 border-t border-stone-200 pt-3">
          <p className={skin("mb-2 flex items-center gap-1.5 text-[11px] font-semibold tracking-wide text-stone-500 uppercase")}>
            <MonitorPlay aria-hidden="true" className="h-3.5 w-3.5" />
            Screen recording · {session.recording_segments.length} part(s)
          </p>
          <div className="flex flex-wrap gap-1.5">
            {session.recording_segments.map((segment) => (
              <button
                key={segment.id}
                type="button"
                onClick={() => handleDownload(segment)}
                disabled={downloadingId === segment.id}
                className={skin(
                  "inline-flex cursor-pointer items-center gap-1.5 rounded-lg border border-stone-200 px-2.5 py-1 text-[11px] font-semibold text-stone-600 transition hover:border-stone-400 disabled:opacity-60",
                )}
              >
                {downloadingId === segment.id ? (
                  <Loader2 aria-hidden="true" className="h-3 w-3 animate-spin" />
                ) : (
                  <Download aria-hidden="true" className="h-3 w-3" />
                )}
                Part {segment.index + 1}
              </button>
            ))}
          </div>
        </div>
      )}

      {session.recording_status === "REFUSED" && (
        <p className={skin("mt-3 text-[13px] text-rose-600")}>
          The student declined or stopped sharing their screen, so there is no
          recording of this sitting.
        </p>
      )}
    </div>
  );
}

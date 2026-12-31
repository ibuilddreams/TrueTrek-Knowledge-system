"use client";

import { useCallback, useEffect, useRef, useState } from "react";
import {
  setExamRecordingStatus,
  uploadExamRecording,
} from "@/services/examIntegrityService";

/**
 * Records the screen a supervised exam is sat on, in the student's own browser.
 *
 * The sibling of `useRoomAudioRecorder`, and deliberately shaped like it —
 * segments rather than one file at the end, uploads serialised and
 * idempotent, stopping awaited rather than fired off — because the problems
 * are the same ones and solving them twice differently is how two recorders
 * start disagreeing. What differs is the source (`getDisplayMedia` rather
 * than a mix of call tracks) and everything that follows from it.
 *
 * Four things here are load-bearing.
 *
 * **The student chooses what to share, and may choose badly.** The browser's
 * picker is the only way to a display stream, and it offers a tab and a
 * window beside the whole screen. A student sharing only the exam tab has
 * technically complied and recorded nothing useful, so `displaySurface` is
 * read back off the track and reported — the server logs what was actually
 * shared, and the panel asks for the whole screen in words. It is **not**
 * refused outright: `getDisplayMedia`'s constraints are a preference rather
 * than a rule in every browser, and failing a child's exam over which
 * button they pressed in an OS dialog would be a cost they cannot undo.
 *
 * **Stopping the share is the student's own doing and must be noticed.**
 * Every browser puts a "Stop sharing" bar over the page, so the one thing
 * guaranteed to happen is that somebody presses it. The track's `ended`
 * event is what catches that, and it reports rather than silently carrying
 * on with a dead recorder.
 *
 * **It is started by a gesture, never on mount.** `getDisplayMedia` throws
 * without one, so the panel's button calls `start` — a `useEffect` here
 * would fail on every browser and look like a bug in the exam.
 *
 * **The last segment is flushed before the paper is submitted**, with
 * `end: true`, which is what closes the sitting server-side. At the moment
 * a student presses Submit the final slice is still being written, so a
 * recorder that merely stopped would lose the minutes most worth having.
 */

const DEFAULT_SEGMENT_SECONDS = 60;
const DEFAULT_VIDEO_BITRATE = 250_000;
const DEFAULT_FRAME_RATE = 5;
const DEFAULT_MIME_TYPES = [
  "video/webm;codecs=vp9",
  "video/webm;codecs=vp8",
  "video/webm",
  "video/mp4",
];

/** Matches `exam_integrity.constants.MIN_SEGMENT_BYTES`. */
const MIN_SEGMENT_BYTES = 1024;

export const RECORDING_STATES = {
  IDLE: "IDLE",
  REQUESTING: "REQUESTING",
  RECORDING: "RECORDING",
  REFUSED: "REFUSED",
  STOPPED: "STOPPED",
  FAILED: "FAILED",
};

function pickMimeType(candidates) {
  if (typeof MediaRecorder === "undefined") return null;
  for (const type of candidates?.length ? candidates : DEFAULT_MIME_TYPES) {
    if (MediaRecorder.isTypeSupported(type)) return type;
  }
  return null;
}

export function useExamScreenRecorder({ sessionId, capture, onRefused }) {
  const [state, setState] = useState(RECORDING_STATES.IDLE);
  const [error, setError] = useState("");

  const streamRef = useRef(null);
  const recorderRef = useRef(null);
  const rotateTimerRef = useRef(null);
  const runningRef = useRef(false);
  const queueRef = useRef(Promise.resolve());
  const sequenceRef = useRef(0);
  const sessionRef = useRef(sessionId);
  const onRefusedRef = useRef(onRefused);

  sessionRef.current = sessionId;
  onRefusedRef.current = onRefused;

  const segmentSeconds = capture?.segment_seconds || DEFAULT_SEGMENT_SECONDS;
  const videoBitrate = capture?.video_bitrate || DEFAULT_VIDEO_BITRATE;
  const frameRate = capture?.frame_rate || DEFAULT_FRAME_RATE;
  const mimeTypes = capture?.mime_types;

  /**
   * Uploads are chained onto one promise rather than fired in parallel, so
   * they arrive in the order they were recorded — the server numbers
   * segments by arrival, and two in flight at once would interleave a
   * paper's own minutes.
   */
  const queueUpload = useCallback((blob, { durationSeconds, end }) => {
    const session = sessionRef.current;
    if (!session) return;
    if (!end && (!blob || blob.size < MIN_SEGMENT_BYTES)) return;

    const clientKey = `${session}-${sequenceRef.current++}-${Date.now().toString(36)}`;
    queueRef.current = queueRef.current
      .then(() =>
        uploadExamRecording(session, {
          blob,
          clientKey,
          durationSeconds,
          end,
        }),
      )
      .catch(() => {
        // Swallowed on purpose. A slice that could not be uploaded is a gap
        // in the evidence, which is the teacher's problem later — never a
        // reason to interrupt a student who is mid-paper.
      });
  }, []);

  const startSegment = useCallback(() => {
    const stream = streamRef.current;
    if (!stream || !runningRef.current) return;

    const type = pickMimeType(mimeTypes);
    let recorder;
    try {
      recorder = new MediaRecorder(
        stream,
        type
          ? { mimeType: type, videoBitsPerSecond: videoBitrate }
          : { videoBitsPerSecond: videoBitrate },
      );
    } catch (recorderError) {
      runningRef.current = false;
      setState(RECORDING_STATES.FAILED);
      setError("This browser can't record the screen. Chrome, Edge and Firefox can.");
      return;
    }

    const chunks = [];
    const startedAt = Date.now();
    let settle;
    // Resolved by `onstop`, so a flush can await the data actually arriving
    // rather than guessing at a tick — `useRoomAudioRecorder`'s rule.
    recorder.__finished = new Promise((resolve) => {
      settle = resolve;
    });
    recorder.__end = false;

    recorder.ondataavailable = (event) => {
      if (event.data && event.data.size) chunks.push(event.data);
    };
    recorder.onstop = () => {
      const blob = new Blob(chunks, { type: recorder.mimeType || type || "video/webm" });
      queueUpload(blob, {
        durationSeconds: Math.round((Date.now() - startedAt) / 1000),
        end: recorder.__end === true,
      });
      settle();
      // Each segment is its own `MediaRecorder` rather than a timesliced
      // one, because only a complete recording is a complete file: the
      // chunks a timeslice yields share one container header and are
      // unplayable on their own.
      if (runningRef.current && recorderRef.current === recorder) startSegment();
    };

    recorderRef.current = recorder;
    try {
      recorder.start();
    } catch {
      settle();
      return;
    }

    rotateTimerRef.current = window.setTimeout(() => {
      if (recorderRef.current !== recorder || !runningRef.current) return;
      try {
        recorder.stop();
      } catch {
        /* already stopped */
      }
    }, segmentSeconds * 1000);
  }, [mimeTypes, queueUpload, segmentSeconds, videoBitrate]);

  const start = useCallback(async () => {
    if (runningRef.current) return true;
    const session = sessionRef.current;
    if (!session) return false;

    if (typeof navigator === "undefined" || !navigator.mediaDevices?.getDisplayMedia) {
      setState(RECORDING_STATES.FAILED);
      setError("This browser can't share a screen. Chrome, Edge and Firefox can.");
      setExamRecordingStatus(session, {
        status: "FAILED",
        detail: "getDisplayMedia unavailable",
      }).catch(() => {});
      return false;
    }

    setState(RECORDING_STATES.REQUESTING);
    setError("");

    let stream;
    try {
      stream = await navigator.mediaDevices.getDisplayMedia({
        video: { frameRate, displaySurface: "monitor" },
        // No microphone and no camera: this records what was on the screen,
        // which is the question a proctored exam asks. Listening to a room
        // that may contain a child's family is a different and much larger
        // thing to ask for, and nothing here needs it.
        audio: false,
      });
    } catch (shareError) {
      // Every browser spells a refusal differently (NotAllowedError,
      // AbortError, a bare DOMException) and all of them mean the same
      // thing here: the student said no, or dismissed the picker.
      setState(RECORDING_STATES.REFUSED);
      setError("Screen sharing was declined. This exam has to be recorded.");
      setExamRecordingStatus(session, {
        status: "REFUSED",
        detail: shareError?.name || "declined",
      }).catch(() => {});
      onRefusedRef.current?.();
      return false;
    }

    streamRef.current = stream;
    runningRef.current = true;
    setState(RECORDING_STATES.RECORDING);

    const [track] = stream.getVideoTracks();
    const surface = track?.getSettings?.().displaySurface || "unknown";
    setExamRecordingStatus(session, {
      status: "RECORDING",
      detail: `shared: ${surface}`,
    }).catch(() => {});

    if (track) {
      // The "Stop sharing" bar every browser puts over the page is the one
      // control the student definitely has, so this is the event that
      // actually fires in practice.
      track.addEventListener("ended", () => {
        if (!runningRef.current) return;
        runningRef.current = false;
        setState(RECORDING_STATES.STOPPED);
        setExamRecordingStatus(sessionRef.current, {
          status: "REFUSED",
          detail: "the student stopped sharing",
        }).catch(() => {});
        onRefusedRef.current?.();
      });
    }

    startSegment();
    return true;
  }, [frameRate, startSegment]);

  /**
   * Stops, waits for the last slice to actually go up, and — with
   * `end: true` — tells the server the paper is finished.
   */
  const stopAndFlush = useCallback(
    async ({ end = true } = {}) => {
      if (!runningRef.current && !recorderRef.current) {
        if (end && sessionRef.current) {
          await queueRef.current.catch(() => {});
        }
        return;
      }
      runningRef.current = false;
      window.clearTimeout(rotateTimerRef.current);

      const recorder = recorderRef.current;
      recorderRef.current = null;
      if (recorder) {
        recorder.__end = end;
        try {
          recorder.stop();
        } catch {
          /* already stopped */
        }
        await recorder.__finished;
      }

      streamRef.current?.getTracks().forEach((track) => track.stop());
      streamRef.current = null;
      setState(RECORDING_STATES.STOPPED);
      await queueRef.current.catch(() => {});
    },
    [],
  );

  useEffect(
    () => () => {
      // Unmount tears the capture down but does **not** send `end`: a
      // navigation is not evidence the paper is finished, and ending the
      // sitting on one would close a session the student is coming back to.
      runningRef.current = false;
      window.clearTimeout(rotateTimerRef.current);
      try {
        recorderRef.current?.stop();
      } catch {
        /* already stopped */
      }
      recorderRef.current = null;
      streamRef.current?.getTracks().forEach((track) => track.stop());
      streamRef.current = null;
    },
    [],
  );

  return {
    state,
    error,
    isRecording: state === RECORDING_STATES.RECORDING,
    start,
    stopAndFlush,
  };
}

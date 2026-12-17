"use client";

import { useEffect, useRef, useState } from "react";
import {
  Camera,
  Circle,
  Loader2,
  Paperclip,
  RotateCcw,
  Square,
  Trash2,
} from "lucide-react";
import {
  ACCEPTED_VIDEO_TYPES,
  MAX_VIDEO_SIZE_MB,
} from "@/constants/studentOnboarding";
import {
  ERROR_CLASS,
  HINT_CLASS,
  LABEL_CLASS,
  PRIMARY_BUTTON_CLASS,
  SECONDARY_BUTTON_CLASS,
} from "@/components/features/teachers/onboarding/fieldStyles";

const VIDEO_MIME_CANDIDATES = [
  "video/webm;codecs=vp9,opus",
  "video/webm;codecs=vp8,opus",
  "video/webm",
  "video/mp4",
];

/** Softest fallbacks last. Demanding mic + facingMode:"user" often throws
 *  NotFoundError ("Requested device not found") on Windows when the OS has
 *  no mic, or only a rear / generic webcam enumerated. */
const CAMERA_CONSTRAINT_TRIES = [
  { video: { facingMode: "user" }, audio: true },
  { video: { facingMode: "user" }, audio: false },
  { video: true, audio: true },
  { video: true, audio: false },
];

function pickRecorderMime() {
  if (typeof MediaRecorder === "undefined") return "";
  for (const type of VIDEO_MIME_CANDIDATES) {
    try {
      if (MediaRecorder.isTypeSupported(type)) return type;
    } catch {
      // Older browsers throw instead of returning false.
    }
  }
  return "";
}

function extensionForMime(mime) {
  if (mime.includes("mp4")) return "mp4";
  return "webm";
}

function cameraErrorMessage(err) {
  const name = err?.name || "";
  if (name === "NotAllowedError" || name === "PermissionDeniedError") {
    return "Camera access was blocked. Allow the camera for this site in the browser address bar, then try again.";
  }
  if (name === "NotFoundError" || name === "DevicesNotFoundError") {
    return "No camera was found on this device. Plug one in, turn it on in Windows privacy settings (Settings → Privacy → Camera), or upload a short phone clip below.";
  }
  if (name === "NotReadableError" || name === "TrackStartError") {
    return "The camera is busy in another app (Zoom, Teams, Camera). Close that, then try again.";
  }
  if (name === "OverconstrainedError") {
    return "This camera could not start with the requested settings. Try again, or upload a short phone clip below.";
  }
  const raw = (err?.message || "").trim();
  if (
    raw &&
    raw.toLowerCase() !== "requested device not found" &&
    name !== "NotSupportedError"
  ) {
    return raw;
  }
  if (name === "NotSupportedError" && raw) return raw;
  return "Could not open the camera. Check Windows camera privacy is on, nothing else is using it, then try again — or upload a short phone clip below.";
}

async function openCameraStream() {
  if (!navigator.mediaDevices?.getUserMedia) {
    const err = new Error(
      "This browser cannot open a camera. Try Chrome or Edge on this device.",
    );
    err.name = "NotSupportedError";
    throw err;
  }
  let lastError = null;
  for (const constraints of CAMERA_CONSTRAINT_TRIES) {
    try {
      return await navigator.mediaDevices.getUserMedia(constraints);
    } catch (err) {
      lastError = err;
    }
  }
  throw lastError || new Error("Could not open the camera.");
}

/**
 * Live face scan from the device camera. When `locked` is true the camera
 * must not open (ID front+back not confirmed yet). After unlock, Gemini
 * compares this face to the portrait on the ID front.
 *
 * If no camera is available, a phone-clip upload is offered as a fallback so
 * the applicant is not stuck — but only while unlocked.
 */
export default function FaceCameraScan({
  label = "Your face scan",
  required = false,
  value = null,
  onChange,
  /** Optional JPEG still grabbed from the live camera when the scan ends. */
  onStillCapture,
  disabled = false,
  /** When true, Open camera stays off until the parent unlocks it (e.g. both ID sides uploaded). */
  locked = false,
  lockedHint = "Finish the steps above before opening the camera.",
  error,
  hint,
  maxSeconds = 8,
  id = "face-camera-scan",
}) {
  const liveRef = useRef(null);
  const playbackRef = useRef(null);
  const streamRef = useRef(null);
  const recorderRef = useRef(null);
  const chunksRef = useRef([]);
  const timerRef = useRef(null);
  const fileInputRef = useRef(null);

  const [phase, setPhase] = useState(value ? "recorded" : "idle");
  const [secondsLeft, setSecondsLeft] = useState(maxSeconds);
  const [busy, setBusy] = useState(false);
  const [localError, setLocalError] = useState("");
  const [previewUrl, setPreviewUrl] = useState(null);
  const [showFileFallback, setShowFileFallback] = useState(false);

  const stopStream = () => {
    if (timerRef.current) {
      clearInterval(timerRef.current);
      timerRef.current = null;
    }
    if (recorderRef.current && recorderRef.current.state !== "inactive") {
      try {
        recorderRef.current.stop();
      } catch {
        // Already stopped.
      }
    }
    recorderRef.current = null;
    streamRef.current?.getTracks().forEach((track) => track.stop());
    streamRef.current = null;
    if (liveRef.current) liveRef.current.srcObject = null;
  };

  useEffect(() => () => stopStream(), []);

  // If ID sides were cleared (or any other lock), kill a live preview so the
  // camera cannot stay open while the gate says it should not.
  useEffect(() => {
    if (!locked && !disabled) return;
    if (phase === "ready" || phase === "recording") {
      stopStream();
      setPhase(value ? "recorded" : "idle");
    }
    // eslint-disable-next-line react-hooks/exhaustive-deps -- only react to lock/disable flips
  }, [locked, disabled]);

  useEffect(() => {
    if (!value) {
      if (previewUrl) URL.revokeObjectURL(previewUrl);
      setPreviewUrl(null);
      if (phase === "recorded") setPhase("idle");
      return;
    }
    const url = URL.createObjectURL(value);
    setPreviewUrl((previous) => {
      if (previous) URL.revokeObjectURL(previous);
      return url;
    });
    setPhase("recorded");
    // eslint-disable-next-line react-hooks/exhaustive-deps -- only when the File identity changes
  }, [value]);

  const attachLive = async () => {
    if (locked || disabled) {
      setLocalError(locked ? lockedHint : "");
      return;
    }
    setLocalError("");
    setShowFileFallback(false);
    setBusy(true);
    try {
      const stream = await openCameraStream();
      streamRef.current = stream;
      if (liveRef.current) {
        liveRef.current.srcObject = stream;
        await liveRef.current.play().catch(() => {});
      }
      setPhase("ready");
    } catch (err) {
      stopStream();
      setLocalError(cameraErrorMessage(err));
      setShowFileFallback(true);
      setPhase("idle");
    } finally {
      setBusy(false);
    }
  };

  const pickFallbackFile = (event) => {
    const selected = event.target.files?.[0] || null;
    event.target.value = "";
    setLocalError("");
    if (!selected) return;
    if (selected.size > MAX_VIDEO_SIZE_MB * 1024 * 1024) {
      setLocalError(
        `That video is larger than ${MAX_VIDEO_SIZE_MB}MB. A short phone clip is usually well under it.`,
      );
      return;
    }
    onChange?.(selected);
    setPhase("recorded");
    setShowFileFallback(false);
  };

  const grabStill = () => {
    const video = liveRef.current;
    if (!video || !video.videoWidth) return null;
    try {
      const canvas = document.createElement("canvas");
      canvas.width = video.videoWidth;
      canvas.height = video.videoHeight;
      const ctx = canvas.getContext("2d");
      if (!ctx) return null;
      // Un-mirror so the still matches what Gemini sees vs a normal ID photo.
      ctx.translate(canvas.width, 0);
      ctx.scale(-1, 1);
      ctx.drawImage(video, 0, 0);
      return new Promise((resolve) => {
        canvas.toBlob(
          (stillBlob) => {
            if (!stillBlob) {
              resolve(null);
              return;
            }
            resolve(
              new File([stillBlob], `face-still-${Date.now()}.jpg`, {
                type: "image/jpeg",
              }),
            );
          },
          "image/jpeg",
          0.92,
        );
      });
    } catch {
      return null;
    }
  };

  const finishRecording = async (blob) => {
    const still = await grabStill();
    stopStream();
    if (!blob || blob.size === 0) {
      setLocalError("That scan was empty — try again facing the camera.");
      setPhase("idle");
      return;
    }
    if (blob.size > MAX_VIDEO_SIZE_MB * 1024 * 1024) {
      setLocalError(
        `That scan is larger than ${MAX_VIDEO_SIZE_MB}MB. Try a shorter clip.`,
      );
      setPhase("idle");
      return;
    }
    const mime = blob.type || "video/webm";
    const file = new File(
      [blob],
      `face-scan-${Date.now()}.${extensionForMime(mime)}`,
      { type: mime },
    );
    onStillCapture?.(still || null);
    onChange?.(file);
    setPhase("recorded");
  };

  const startRecording = () => {
    setLocalError("");
    const stream = streamRef.current;
    if (!stream) {
      setLocalError("Open the camera first.");
      return;
    }
    const mime = pickRecorderMime();
    if (!mime && typeof MediaRecorder === "undefined") {
      setLocalError("This browser cannot record from the camera.");
      return;
    }
    chunksRef.current = [];
    let recorder;
    try {
      recorder = mime
        ? new MediaRecorder(stream, { mimeType: mime })
        : new MediaRecorder(stream);
    } catch {
      setLocalError("Could not start the camera recording.");
      return;
    }
    recorderRef.current = recorder;
    recorder.ondataavailable = (event) => {
      if (event.data?.size) chunksRef.current.push(event.data);
    };
    recorder.onstop = () => {
      const type = recorder.mimeType || mime || "video/webm";
      void finishRecording(new Blob(chunksRef.current, { type }));
    };
    recorder.start(250);
    setPhase("recording");
    setSecondsLeft(maxSeconds);
    timerRef.current = setInterval(() => {
      setSecondsLeft((left) => {
        if (left <= 1) {
          clearInterval(timerRef.current);
          timerRef.current = null;
          if (recorderRef.current?.state === "recording") {
            recorderRef.current.stop();
          }
          return 0;
        }
        return left - 1;
      });
    }, 1000);
  };

  const stopRecording = () => {
    if (timerRef.current) {
      clearInterval(timerRef.current);
      timerRef.current = null;
    }
    if (recorderRef.current?.state === "recording") {
      recorderRef.current.stop();
    }
  };

  const clearCapture = () => {
    stopStream();
    onStillCapture?.(null);
    onChange?.(null);
    setPhase("idle");
    setLocalError("");
    setShowFileFallback(false);
  };

  const retake = async () => {
    onStillCapture?.(null);
    onChange?.(null);
    await attachLive();
  };

  const displayError = error || localError;
  const isLocked = disabled || busy || locked;

  return (
    <div className={`space-y-3 ${locked ? "opacity-70" : ""}`}>
      <span className={LABEL_CLASS}>
        {label}
        {required && <span className="text-cn-p-warn"> *</span>}
      </span>

      {(phase === "ready" || phase === "recording") && (
        <div className="overflow-hidden rounded-xl border border-cn-p-line bg-cn-p-ink">
          <video
            ref={liveRef}
            autoPlay
            playsInline
            muted
            className="max-h-72 w-full scale-x-[-1] object-cover"
          />
          {phase === "recording" && (
            <p className="bg-cn-p-ink px-3 py-2 text-center text-[11px] font-semibold tracking-wide text-white">
              Scanning… {secondsLeft}s
            </p>
          )}
        </div>
      )}

      {phase === "recorded" && previewUrl && (
        <div className="space-y-2">
          <video
            ref={playbackRef}
            src={previewUrl}
            controls
            playsInline
            className="max-h-72 w-full rounded-xl border border-cn-p-line bg-cn-p-ink"
          />
          <p className="truncate text-[11px] text-cn-p-ink-2">
            {value?.name || "Face scan ready"}
          </p>
        </div>
      )}

      <div className="flex flex-wrap items-center gap-2">
        {phase === "idle" && (
          <button
            type="button"
            onClick={attachLive}
            disabled={isLocked}
            className={PRIMARY_BUTTON_CLASS}
          >
            {busy ? (
              <>
                <Loader2 className="h-3.5 w-3.5 animate-spin" />
                Opening camera…
              </>
            ) : (
              <>
                <Camera className="h-3.5 w-3.5" />
                Open camera
              </>
            )}
          </button>
        )}

        {phase === "ready" && (
          <>
            <button
              type="button"
              onClick={startRecording}
              disabled={isLocked}
              className={PRIMARY_BUTTON_CLASS}
            >
              <Circle className="h-3.5 w-3.5 fill-current" />
              Start face scan
            </button>
            <button
              type="button"
              onClick={() => {
                stopStream();
                setPhase("idle");
              }}
              disabled={isLocked}
              className={SECONDARY_BUTTON_CLASS}
            >
              Cancel
            </button>
          </>
        )}

        {phase === "recording" && (
          <button
            type="button"
            onClick={stopRecording}
            disabled={disabled}
            className={PRIMARY_BUTTON_CLASS}
          >
            <Square className="h-3.5 w-3.5 fill-current" />
            Stop scan
          </button>
        )}

        {phase === "recorded" && (
          <>
            <button
              type="button"
              onClick={retake}
              disabled={isLocked}
              className={SECONDARY_BUTTON_CLASS}
            >
              <RotateCcw className="h-3.5 w-3.5" />
              Scan again
            </button>
            <button
              type="button"
              onClick={clearCapture}
              disabled={isLocked}
              className="inline-flex items-center gap-1.5 text-[11px] text-cn-p-ink-2 transition hover:text-cn-p-warn disabled:opacity-60"
            >
              <Trash2 className="h-3.5 w-3.5" />
              Remove
            </button>
          </>
        )}
      </div>

      {showFileFallback && phase === "idle" && !locked && (
        <div className="flex flex-col gap-2 sm:flex-row sm:items-center">
          <button
            type="button"
            onClick={() => fileInputRef.current?.click()}
            disabled={isLocked}
            className={SECONDARY_BUTTON_CLASS}
          >
            <Paperclip className="h-3.5 w-3.5" />
            Upload a phone clip instead
          </button>
          <input
            ref={fileInputRef}
            type="file"
            accept={ACCEPTED_VIDEO_TYPES}
            onChange={pickFallbackFile}
            disabled={isLocked}
            className="hidden"
          />
        </div>
      )}

      {displayError ? (
        <p className={ERROR_CLASS} id={`${id}-error`}>
          {displayError}
        </p>
      ) : locked ? (
        <p className={HINT_CLASS}>{lockedHint}</p>
      ) : (
        <p className={HINT_CLASS}>
          {hint ||
            `Face the camera, reasonably lit — about ${maxSeconds} seconds. A reviewer checks this against the ID.`}
        </p>
      )}
    </div>
  );
}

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

/** True when the live <video> is painting a non-black picture (camera on). */
function frameHasVisibleContent(video) {
  if (!video?.videoWidth || !video?.videoHeight) return false;
  try {
    const canvas = document.createElement("canvas");
    const w = Math.min(80, video.videoWidth);
    const h = Math.min(80, video.videoHeight);
    canvas.width = w;
    canvas.height = h;
    const ctx = canvas.getContext("2d", { willReadFrequently: true });
    if (!ctx) return false;
    ctx.drawImage(video, 0, 0, w, h);
    const { data } = ctx.getImageData(0, 0, w, h);
    let brightnessSum = 0;
    let litSamples = 0;
    const step = 16; // RGBA × 4 → every 4th pixel
    for (let i = 0; i < data.length; i += step) {
      const brightness = (data[i] + data[i + 1] + data[i + 2]) / 3;
      brightnessSum += brightness;
      if (brightness > 20) litSamples += 1;
    }
    const samples = Math.ceil(data.length / step) || 1;
    const avg = brightnessSum / samples;
    // Near-black frames mean the stream never painted (the old "black box").
    return avg > 14 && litSamples / samples > 0.06;
  } catch {
    return false;
  }
}

function waitForLiveFrames(video, { timeoutMs = 4000 } = {}) {
  return new Promise((resolve) => {
    if (!video) {
      resolve(false);
      return;
    }
    const started = Date.now();
    const tick = () => {
      if (frameHasVisibleContent(video)) {
        resolve(true);
        return;
      }
      if (Date.now() - started >= timeoutMs) {
        resolve(false);
        return;
      }
      requestAnimationFrame(tick);
    };
    const onReady = () => {
      video.play().catch(() => {});
      tick();
    };
    if (video.readyState >= HTMLMediaElement.HAVE_CURRENT_DATA) onReady();
    else video.addEventListener("loadeddata", onReady, { once: true });
  });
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
      // Keep <video> always mounted (see below) so srcObject attaches now —
      // not after a phase flip that left a black box with no picture.
      const video = liveRef.current;
      if (!video) {
        throw new Error("Camera preview could not start. Refresh and try again.");
      }
      video.srcObject = stream;
      await video.play().catch(() => {});
      const hasPicture = await waitForLiveFrames(video);
      if (!hasPicture) {
        stopStream();
        setLocalError(
          "Camera opened but no live picture appeared. Uncover the lens, close other apps using the camera, then try again.",
        );
        setShowFileFallback(true);
        setPhase("idle");
        return;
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

  const rejectScan = (message) => {
    stopStream();
    onStillCapture?.(null);
    onChange?.(null);
    setLocalError(message);
    setPhase("idle");
  };

  const finishRecording = async (blob) => {
    // Capture the still WHILE the live stream is still attached. Reject
    // blank / black frames so a dark preview can never count as a face scan.
    const video = liveRef.current;
    if (!frameHasVisibleContent(video)) {
      rejectScan(
        "No face was visible in the camera. Center your face in the live preview, then scan again.",
      );
      return;
    }
    const still = await grabStill();
    if (!still) {
      rejectScan(
        "Could not capture your face from the camera. Keep your face in the live preview and scan again.",
      );
      return;
    }
    stopStream();
    if (!blob || blob.size < 8_000) {
      rejectScan("That scan was empty — try again facing the camera.");
      return;
    }
    if (blob.size > MAX_VIDEO_SIZE_MB * 1024 * 1024) {
      rejectScan(
        `That scan is larger than ${MAX_VIDEO_SIZE_MB}MB. Try a shorter clip.`,
      );
      return;
    }
    const mime = blob.type || "video/webm";
    const file = new File(
      [blob],
      `face-scan-${Date.now()}.${extensionForMime(mime)}`,
      { type: mime },
    );
    onStillCapture?.(still);
    onChange?.(file);
    setLocalError("");
    setPhase("recorded");
  };

  const startRecording = () => {
    setLocalError("");
    const stream = streamRef.current;
    const video = liveRef.current;
    if (!stream) {
      setLocalError("Open the camera first.");
      return;
    }
    if (!frameHasVisibleContent(video)) {
      setLocalError(
        "Wait until you can see your face in the live preview, then start the scan.",
      );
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

      {/* Always mount the live <video> so getUserMedia can bind immediately.
          Hide it off-layout when idle/recorded — remounting was the black-box bug. */}
      <div
        className={
          phase === "ready" || phase === "recording"
            ? "relative min-h-[16rem] overflow-hidden rounded-xl border border-cn-p-line bg-cn-p-ink"
            : "pointer-events-none absolute h-px w-px overflow-hidden opacity-0"
        }
        aria-hidden={phase !== "ready" && phase !== "recording"}
      >
        <video
          ref={liveRef}
          autoPlay
          playsInline
          muted
          className="aspect-video max-h-72 w-full scale-x-[-1] object-cover"
        />
        {phase === "recording" && (
          <p className="pointer-events-none absolute bottom-3 left-1/2 z-10 -translate-x-1/2 rounded-full bg-black/70 px-3 py-1.5 text-center text-[11px] font-semibold tracking-wide text-white shadow-sm">
            Recording live video… {secondsLeft}s
          </p>
        )}
        {phase === "ready" && (
          <p className="pointer-events-none absolute bottom-3 left-1/2 z-10 -translate-x-1/2 rounded-full bg-black/55 px-3 py-1.5 text-center text-[11px] font-medium tracking-wide text-white">
            Camera on — press Start when your face is centered
          </p>
        )}
      </div>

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

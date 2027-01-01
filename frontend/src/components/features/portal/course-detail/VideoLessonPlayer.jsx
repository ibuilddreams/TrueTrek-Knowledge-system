"use client";

import { useEffect, useRef, useState } from "react";
import {
  Loader2,
  Maximize,
  Minimize,
  Pause,
  Play,
  RotateCcw,
  RotateCw,
  Volume1,
  Volume2,
  VolumeX,
} from "lucide-react";
import { getVideoEmbedUrl } from "@/lib/videoEmbed";
import {
  LESSON_WATCHED_RATIO,
  MAX_PLAYBACK_STEP_SECONDS,
  VIDEO_UNLOCK_SECONDS_BEFORE_END,
  WATCH_BUCKET_SECONDS,
} from "@/constants/lessons";
import {
  clearWatchedBuckets,
  loadWatchedBuckets,
  saveWatchedBuckets,
  watchedSeconds,
} from "@/lib/watchProgress";

//: How many new buckets to gather before writing them down again.
const SAVE_EVERY_BUCKETS = 5;

// One step, both ways. The bar used to carry four of these (-10, -5, +5, +10)
// with their seconds spelled out beside each icon, which is eight controls'
// worth of furniture across the bottom of every video for a job two buttons
// do: ten seconds is the step every player has settled on, and somebody who
// wants five drags the scrubber.
const SKIP_SECONDS = 10;

// How long the bar stays up after the last sign of life. Only while playing —
// a paused video keeps its controls, because a paused video is one somebody
// is about to do something with.
const CONTROLS_IDLE_MS = 2600;

function formatTime(seconds) {
  if (!Number.isFinite(seconds) || seconds < 0) return "0:00";
  const mins = Math.floor(seconds / 60);
  const secs = Math.floor(seconds % 60);
  return `${mins}:${String(secs).padStart(2, "0")}`;
}

/** Every control in the bar, so they cannot drift apart. */
function ControlButton({ label, onClick, children }) {
  return (
    <button
      type="button"
      onClick={onClick}
      title={label}
      aria-label={label}
      className="grid h-8 w-8 place-items-center rounded-full text-white/85 transition hover:bg-white/15 hover:text-white focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-white"
    >
      {children}
    </button>
  );
}

/** What a player costs before anybody presses play.
 *
 * `<video>` left to itself is the expensive default: with no `preload` the
 * browser decides, and Chrome on the desktop decides to start pulling the
 * whole file the moment the element renders — on a page whose video is one
 * section among many, that spends the visitor's bandwidth on something most
 * of them never watch, and it spends it *first*, ahead of the API call, the
 * images and the JS the page actually needs to finish rendering. So the
 * default here is `metadata` (enough for the duration and a first frame, a
 * couple of hundred KB) and a public sales page passes `none`, where the
 * fetch is deferred until the play button is pressed.
 *
 * `none` is honoured by withholding the `src` rather than by trusting the
 * attribute: Safari has historically started buffering anyway, and an element
 * with no source cannot.
 */
function NativeVideoPlayer({
  src,
  poster,
  preload = "metadata",
  onWatched,
  onEnded,
  watchKey,
}) {
  const videoRef = useRef(null);
  // Which parts of this video the playhead has actually been through, one
  // entry per `WATCH_BUCKET_SECONDS`. Coverage rather than a running total,
  // so a stutter, a buffering pause or a throttled tab cannot quietly cost a
  // student credit for a video they watched — see `constants/lessons.js`.
  const watchedBucketsRef = useRef(null);
  const reportedRef = useRef(false);
  // Coverage is saved as it is gathered, so a lesson watched over two
  // sittings still completes — see `lib/watchProgress.js`. Throttled,
  // because `timeupdate` fires about four times a second.
  const lastSavedRef = useRef(0);
  // Where the playhead was at the previous `timeupdate`, so a tick that
  // stepped over whole buckets can fill the ones it passed through.
  const lastTimeRef = useRef(null);
  const containerRef = useRef(null);
  const lastActivityRef = useRef(0);
  const deferred = preload === "none";
  const [hasStarted, setHasStarted] = useState(!deferred);
  const [isPlaying, setIsPlaying] = useState(false);
  const [isMuted, setIsMuted] = useState(false);
  const [volume, setVolume] = useState(1);
  const [isBuffering, setIsBuffering] = useState(false);
  const [currentTime, setCurrentTime] = useState(0);
  const [buffered, setBuffered] = useState(0);
  const [duration, setDuration] = useState(0);
  const [isFullscreen, setIsFullscreen] = useState(false);
  const [controlsShown, setControlsShown] = useState(true);
  const [activityAt, setActivityAt] = useState(0);

  useEffect(() => {
    setIsPlaying(false);
    setIsBuffering(false);
    setCurrentTime(0);
    setBuffered(0);
    setDuration(0);
    setHasStarted(!deferred);
  }, [src, deferred]);

  useEffect(() => {
    function handleFullscreenChange() {
      setIsFullscreen(Boolean(document.fullscreenElement));
    }
    document.addEventListener("fullscreenchange", handleFullscreenChange);
    return () =>
      document.removeEventListener("fullscreenchange", handleFullscreenChange);
  }, []);

  // The first press on a deferred player attaches the source; this is what
  // then starts it, once React has put the `src` on the element.
  useEffect(() => {
    if (!deferred || !hasStarted) return;
    const video = videoRef.current;
    if (!video || !video.paused) return;
    video.play().catch(() => {});
  }, [deferred, hasStarted]);

  // The bar lives over the picture, so it stands down while the picture is
  // the point. Anything a viewer does brings it back.
  useEffect(() => {
    setControlsShown(true);
    if (!isPlaying) return undefined;
    const timer = setTimeout(() => setControlsShown(false), CONTROLS_IDLE_MS);
    return () => clearTimeout(timer);
  }, [isPlaying, activityAt]);

  function noteActivity() {
    const now = Date.now();
    // A mousemove fires dozens of times a second; the bar only needs to know
    // that one happened recently.
    if (now - lastActivityRef.current < 400) return;
    lastActivityRef.current = now;
    setActivityAt(now);
  }

  /** Mark where the playhead has been, and report once the lesson counts as
   * watched.
   *
   * Two routes, either of which is enough (`constants/lessons.js`):
   * `LESSON_WATCHED_RATIO` of the video actually played, or the playhead
   * reaching within `VIDEO_UNLOCK_SECONDS_BEFORE_END` of the end — which is
   * what a student who skips forward in ten- or thirty-second jumps hits.
   * Reported once per mount; the server is idempotent anyway.
   */
  function trackWatched(video) {
    const total = Number(video.duration);
    if (!Number.isFinite(total) || total <= 0) return;

    if (!watchedBucketsRef.current) {
      watchedBucketsRef.current = loadWatchedBuckets(watchKey);
    }
    const buckets = watchedBucketsRef.current;
    const now = video.currentTime;
    const previous = lastTimeRef.current;
    lastTimeRef.current = now;

    const bucket = Math.floor(now / WATCH_BUCKET_SECONDS);
    const step = previous === null ? null : now - previous;
    if (step !== null && step > 0 && step <= MAX_PLAYBACK_STEP_SECONDS) {
      // Played through: every bucket between the two ticks counts.
      for (let b = Math.floor(previous / WATCH_BUCKET_SECONDS); b <= bucket; b += 1) {
        buckets.add(b);
      }
    } else {
      // A seek, a skip button, or the first tick: only where it landed.
      buckets.add(bucket);
    }

    if (buckets.size - lastSavedRef.current >= SAVE_EVERY_BUCKETS) {
      lastSavedRef.current = buckets.size;
      saveWatchedBuckets(watchKey, buckets);
    }

    if (reportedRef.current || !onWatched) return;

    const nearTheEnd = now >= Math.max(0, total - VIDEO_UNLOCK_SECONDS_BEFORE_END);
    const watchedEnough = watchedSeconds(buckets) >= total * LESSON_WATCHED_RATIO;
    if (watchedEnough || nearTheEnd) {
      reportedRef.current = true;
      // The server knows from here on, so the saved list is dead weight.
      clearWatchedBuckets(watchKey);
      onWatched();
    }
  }

  function togglePlay() {
    noteActivity();
    if (deferred && !hasStarted) {
      setIsBuffering(true);
      setHasStarted(true);
      return;
    }
    const video = videoRef.current;
    if (!video) return;
    if (video.paused) {
      video.play().catch(() => {});
    } else {
      video.pause();
    }
  }

  function toggleMute() {
    const video = videoRef.current;
    if (!video) return;
    video.muted = !video.muted;
    setIsMuted(video.muted);
  }

  function handleVolume(event) {
    const video = videoRef.current;
    if (!video) return;
    const next = parseFloat(event.target.value);
    video.volume = next;
    video.muted = next === 0;
    setVolume(next);
    setIsMuted(next === 0);
  }

  function skip(seconds) {
    const video = videoRef.current;
    if (!video) return;
    const max = Number.isFinite(video.duration) ? video.duration : Infinity;
    video.currentTime = Math.min(Math.max(video.currentTime + seconds, 0), max);
    noteActivity();
  }

  function handleSeek(event) {
    const video = videoRef.current;
    if (!video) return;
    const seekTime = parseFloat(event.target.value);
    video.currentTime = seekTime;
    setCurrentTime(seekTime);
    noteActivity();
  }

  function handleProgress(event) {
    const video = event.currentTarget;
    if (!video.buffered.length) return;
    setBuffered(video.buffered.end(video.buffered.length - 1));
  }

  function toggleFullscreen() {
    if (!containerRef.current) return;
    if (document.fullscreenElement) {
      document.exitFullscreen();
    } else {
      containerRef.current.requestFullscreen?.();
    }
  }

  const pct = (value) =>
    duration > 0 ? Math.min(100, (value / duration) * 100) : 0;
  const playedPct = pct(currentTime);
  const bufferedPct = pct(buffered);
  const VolumeIcon =
    isMuted || volume === 0 ? VolumeX : volume < 0.5 ? Volume1 : Volume2;

  return (
    <div
      ref={containerRef}
      onMouseMove={noteActivity}
      onMouseLeave={() => isPlaying && setControlsShown(false)}
      className="group relative overflow-hidden rounded-2xl border border-cn-p-line bg-black shadow-inner"
    >
      {/* eslint-disable-next-line jsx-a11y/media-has-caption */}
      <video
        ref={videoRef}
        src={hasStarted ? src : undefined}
        poster={poster || undefined}
        // Once started, the element is told to buffer outright rather than
        // left waiting on `play()`: autoplay policy can refuse that call, and
        // a refused call on a `preload="none"` element downloads nothing at
        // all, which is a play button that visibly does nothing.
        preload={hasStarted ? "auto" : preload}
        onClick={togglePlay}
        onPlay={() => setIsPlaying(true)}
        onPause={() => setIsPlaying(false)}
        onEnded={(event) => {
          setIsPlaying(false);
          // Checked here too: a video can finish without a final
          // `timeupdate` landing inside the window above, and the end of the
          // video is the one moment this must never miss.
          trackWatched(event.currentTarget);
          onEnded?.();
        }}
        onWaiting={() => setIsBuffering(true)}
        onStalled={() => setIsBuffering(true)}
        onPlaying={() => setIsBuffering(false)}
        onCanPlay={() => setIsBuffering(false)}
        onError={() => setIsBuffering(false)}
        onProgress={handleProgress}
        onTimeUpdate={(event) => {
          const video = event.currentTarget;
          setCurrentTime(video.currentTime);
          trackWatched(video);
        }}
        onLoadedMetadata={(event) => setDuration(event.currentTarget.duration)}
        playsInline
        className="aspect-video w-full cursor-pointer select-none bg-black object-contain"
      >
        Your browser does not support the video tag.
      </video>

      {/* The element's own `poster` is letterboxed by the `object-contain`
          the video needs (a video is never cropped), and a photograph is not
          the video's aspect ratio — so before anything starts, the poster is
          laid over the frame as a cover-fitted image instead. Same URL, so
          the browser fetches it once. */}
      {!hasStarted && poster && (
        <img
          src={poster}
          alt=""
          className="pointer-events-none absolute inset-0 h-full w-full object-cover"
        />
      )}

      {!isPlaying && !isBuffering && (
        <button
          type="button"
          onClick={togglePlay}
          aria-label="Play video"
          className="absolute inset-0 grid place-items-center bg-black/30 transition-colors hover:bg-black/20"
        >
          <span className="grid h-16 w-16 place-items-center rounded-full bg-cn-p-accent text-white shadow-2xl transition-transform hover:scale-105 sm:h-[4.5rem] sm:w-[4.5rem]">
            <Play className="ml-1 h-7 w-7 fill-white sm:h-8 sm:w-8" />
          </span>
        </button>
      )}

      {/* A video on a slow connection is indistinguishable from a dead play
          button without this: the press registers, nothing moves, and the
          visitor presses again. */}
      {isBuffering && (
        <div className="pointer-events-none absolute inset-0 flex flex-col items-center justify-center gap-3 bg-black/50">
          <Loader2
            aria-hidden="true"
            className="h-10 w-10 animate-spin text-white"
          />
          <span className="text-xs font-semibold tracking-wide text-white/80">
            Loading video&hellip;
          </span>
        </div>
      )}

      {/* Nothing to control until something is loading: before the first
          press a deferred player knows no duration, so the bar would sit
          over the poster reading "0:00 / 0:00" above a scrubber that cannot
          move. The poster and one play button are the whole of this state. */}
      {hasStarted && (
        <div
          onClick={(event) => event.stopPropagation()}
          className={`absolute inset-x-0 bottom-0 flex flex-col gap-1 bg-linear-to-t from-black/85 via-black/45 to-transparent px-3 pb-2 pt-10 transition-opacity duration-200 focus-within:pointer-events-auto focus-within:opacity-100 sm:px-4 sm:pb-3 ${
            controlsShown ? "opacity-100" : "pointer-events-none opacity-0"
          }`}
        >
          {/* The scrubber is drawn rather than left to the OS slider, which
            renders differently on every platform and cannot show how much of
            the video has actually arrived — the one thing worth knowing on a
            slow connection. The range input stays, invisible, on top of it,
            so dragging, arrow keys and screen readers all still work. */}
          <div className="group/bar relative flex h-4 items-center">
            <div className="absolute inset-x-0 h-[3px] overflow-hidden rounded-full bg-white/25">
              <div
                className="h-full bg-white/40"
                style={{ width: `${bufferedPct}%` }}
              />
            </div>
            <div
              className="absolute left-0 h-[3px] rounded-full bg-cn-p-accent"
              style={{ width: `${playedPct}%` }}
            />
            <span
              aria-hidden="true"
              className="absolute h-3 w-3 -translate-x-1/2 scale-0 rounded-full bg-white shadow transition-transform group-hover/bar:scale-100"
              style={{ left: `${playedPct}%` }}
            />
            <input
              type="range"
              min="0"
              max={duration || 0}
              step="0.1"
              value={Math.min(currentTime, duration || 0)}
              onChange={handleSeek}
              aria-label="Seek"
              className="absolute inset-x-0 h-4 w-full cursor-pointer appearance-none bg-transparent opacity-0"
            />
          </div>

          <div className="flex items-center gap-1">
            <ControlButton
              label={isPlaying ? "Pause" : "Play"}
              onClick={togglePlay}
            >
              {isPlaying ? (
                <Pause className="h-[18px] w-[18px] fill-current" />
              ) : (
                <Play className="h-[18px] w-[18px] fill-current" />
              )}
            </ControlButton>
            <ControlButton
              label={`Back ${SKIP_SECONDS} seconds`}
              onClick={() => skip(-SKIP_SECONDS)}
            >
              <RotateCcw className="h-[17px] w-[17px]" />
            </ControlButton>
            <ControlButton
              label={`Forward ${SKIP_SECONDS} seconds`}
              onClick={() => skip(SKIP_SECONDS)}
            >
              <RotateCw className="h-[17px] w-[17px]" />
            </ControlButton>

            {/* The slider is the reason the mute button is not just a mute
              button; it stays out of the bar's width until it is wanted. */}
            <div className="group/vol hidden items-center sm:flex">
              <ControlButton
                label={isMuted ? "Unmute" : "Mute"}
                onClick={toggleMute}
              >
                <VolumeIcon className="h-[18px] w-[18px]" />
              </ControlButton>
              <input
                type="range"
                min="0"
                max="1"
                step="0.05"
                value={isMuted ? 0 : volume}
                onChange={handleVolume}
                aria-label="Volume"
                className="ml-0 w-0 cursor-pointer accent-white opacity-0 transition-all duration-200 focus-visible:ml-2 focus-visible:w-16 focus-visible:opacity-100 group-hover/vol:ml-2 group-hover/vol:w-16 group-hover/vol:opacity-100"
              />
            </div>

            <span className="ml-1.5 select-none text-xs font-medium tabular-nums text-white/80">
              {formatTime(currentTime)}
              <span className="text-white/40"> / </span>
              {formatTime(duration)}
            </span>

            <div className="ml-auto">
              <ControlButton
                label={isFullscreen ? "Exit fullscreen" : "Fullscreen"}
                onClick={toggleFullscreen}
              >
                {isFullscreen ? (
                  <Minimize className="h-[18px] w-[18px]" />
                ) : (
                  <Maximize className="h-[18px] w-[18px]" />
                )}
              </ControlButton>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}

/** A YouTube/Vimeo embed, mounted on the first press rather than on render.
 *
 * An embed iframe is not free either — YouTube's player pulls roughly a
 * megabyte of its own scripts the moment it exists — so a deferred player
 * shows its poster and only hands the page over to the provider when somebody
 * asks for the video. `autoplay=1` is what makes that one press enough.
 */
function EmbeddedVideoPlayer({
  embedUrl,
  title,
  poster,
  preload = "metadata",
}) {
  const deferred = preload === "none";
  const [hasStarted, setHasStarted] = useState(!deferred);

  useEffect(() => {
    setHasStarted(!deferred);
  }, [embedUrl, deferred]);

  const frameClass =
    "aspect-video w-full rounded-2xl overflow-hidden bg-black border border-cn-p-line";

  if (!hasStarted) {
    return (
      <button
        type="button"
        onClick={() => setHasStarted(true)}
        aria-label={`Play ${title}`}
        className={`${frameClass} relative block cursor-pointer`}
      >
        {poster && (
          <img
            src={poster}
            alt=""
            className="absolute inset-0 h-full w-full object-cover"
          />
        )}
        <span className="absolute inset-0 flex items-center justify-center bg-black/40 transition-colors hover:bg-black/30">
          <span className="w-16 h-16 sm:w-20 sm:h-20 bg-cn-p-accent hover:bg-cn-p-accent-hover text-white rounded-full flex items-center justify-center shadow-2xl transition-transform hover:scale-105">
            <Play className="w-7 h-7 sm:w-8 sm:h-8 fill-white ml-1" />
          </span>
        </span>
      </button>
    );
  }

  // Only a deferred player autoplays: the press that mounted the iframe is
  // the request to watch. A player mounted on render must not start itself.
  let src = embedUrl;
  if (deferred) {
    try {
      const parsed = new URL(embedUrl);
      parsed.searchParams.set("autoplay", "1");
      src = parsed.toString();
    } catch {
      // A src we cannot parse is still playable; it just starts paused.
    }
  }

  return (
    <div className={frameClass}>
      <iframe
        src={src}
        title={title}
        allow="accelerometer; autoplay; clipboard-write; encrypted-media; gyroscope; picture-in-picture"
        allowFullScreen
        loading="lazy"
        className="w-full h-full"
      />
    </div>
  );
}

export default function VideoLessonPlayer({
  lesson,
  poster,
  preload = "metadata",
  // Called once this video has genuinely been played to within
  // `VIDEO_UNLOCK_SECONDS_BEFORE_END` of its end — what opens the next
  // lesson. Only the native player can report it: an embedded video plays
  // inside an iframe this app cannot see into, which is why the server does
  // not let a linked video lock anything (`gates_the_next_lesson`).
  onWatched,
  // The video reached its end. `onWatched` has normally fired some seconds
  // earlier, so by now the next lesson is open — see the lesson screen's
  // auto-advance.
  onEnded,
}) {
  if (lesson.file) {
    return (
      <NativeVideoPlayer
        src={lesson.file}
        poster={poster}
        preload={preload}
        onWatched={onWatched}
        onEnded={onEnded}
        watchKey={lesson.id}
      />
    );
  }

  if (lesson.video_url) {
    const embedUrl = getVideoEmbedUrl(lesson.video_url);

    if (embedUrl) {
      return (
        <EmbeddedVideoPlayer
          embedUrl={embedUrl}
          title={lesson.title}
          poster={poster}
          preload={preload}
        />
      );
    }

    // A link the embed helper did not recognise is played natively, so it
    // can be measured like an upload.
    return (
      <NativeVideoPlayer
        src={lesson.video_url}
        poster={poster}
        preload={preload}
        onWatched={onWatched}
        onEnded={onEnded}
        watchKey={lesson.id}
      />
    );
  }

  return (
    <div className="rounded-2xl border border-dashed px-4 py-10 text-center border-cn-p-line bg-cn-p-page">
      <p className="text-sm text-cn-p-muted">
        No video source is attached to this lesson.
      </p>
    </div>
  );
}

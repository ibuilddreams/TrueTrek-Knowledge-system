"use client";

import { useCallback, useEffect, useRef, useState } from "react";

// The design's briefing room (`.brief` in new-design.html): the founder's
// video on the left over eight columns, the chapter list on the right over
// four. The design file ships it as a still with a "video coming" note; here
// the same furniture drives the real file, so the play button, the chapter
// rail and the progress strip are wired rather than decorative.
//
// All three chapters have been filmed. The rail still handles one that has
// not: a chapter without a `videoUrl` is listed but not playable, and
// dropping a later file in is one line here (a `videoUrl`, its `seconds`,
// and a poster frame beside it in `/public/videos/`). Everything that reads
// like a fact — the per-chapter runtime, the "parts ready" chip, the note at
// the foot of the rail, the segment widths under the title — is derived from
// that table rather than written out, so a chapter that does not exist is
// never advertised as if it did.
//
// `seconds` is the file's real runtime and is what the strip is weighted by
// before playback begins; once the browser has the file's metadata the
// player uses that instead, so the clock can never disagree with the video.
const CHAPTERS = [
  {
    id: "ch-philosophy",
    title: "Orientation, mission and core philosophy",
    videoUrl: "/videos/orientation.mp4",
    poster: "/videos/orientation-poster.jpg",
    seconds: 71,
  },
  {
    id: "ch-curriculum",
    title: "The 9-tier curriculum pathing guide",
    videoUrl: "/videos/build-your-legacy.mp4",
    poster: "/videos/build-your-legacy-poster.jpg",
    seconds: 70,
  },
  // Chapter 3 is the animated product walkthrough (Dec 2026), rendered from
  // `video-production/` and narrated rather than filmed. Its title names what
  // the film actually shows — a pathway bought, a course opened, a lesson
  // completed, a knowledge check sat, an assignment marked and a live class
  // joined. It does *not* cover the Daily Drill, which the previous title
  // promised, so the wording moved with the footage.
  //
  // The film it replaced is still here and still on disk; restoring it is
  // swapping the three lines below back in:
  //
  //   title:    "The portal and live drills walkthrough",
  //   videoUrl: "/videos/cool-nerdz-branded.mp4",
  //   poster:   "/videos/cool-nerdz-branded-poster.jpg",
  //   seconds:  51,
  {
    id: "ch-portal",
    title: "Pathways, courses and live classes",
    videoUrl: "/videos/how-it-works.mp4",
    poster: "/videos/how-it-works-poster.jpg",
    seconds: 51,
  },
];

const READY_CHAPTERS = CHAPTERS.filter((chapter) => Boolean(chapter.videoUrl));
const PENDING_CHAPTERS = CHAPTERS.filter((chapter) => !chapter.videoUrl);

// How far an arrow key steps the playhead. Five seconds is small enough to
// land on a sentence in a 71-second briefing and large enough to be worth a
// keypress.
const SEEK_STEP_SECONDS = 5;

// Only a *keyboard* focus should pin the chrome open. Clicking the seek bar
// focuses it too, and holding the furniture over the video after a click is
// exactly what the note above the markup avoids for the play button.
function isKeyboardFocus(element) {
  try {
    return element.matches(":focus-visible");
  } catch {
    return false;
  }
}

function formatTime(secs) {
  const safe = Number.isFinite(secs) ? Math.max(0, secs) : 0;
  const mins = Math.floor(safe / 60);
  const rest = Math.floor(safe % 60);
  return `${String(mins).padStart(2, "0")}:${String(rest).padStart(2, "0")}`;
}

// The chip over the chapter list. Once all three are filmed it reads like the
// design's own "3 parts, 16 min"; until then it says plainly how many are
// ready rather than quoting a runtime for footage that does not exist.
function partsLabel() {
  if (READY_CHAPTERS.length === CHAPTERS.length) {
    const total = CHAPTERS.reduce((sum, chapter) => sum + chapter.seconds, 0);
    return `${CHAPTERS.length} parts, ${Math.max(1, Math.round(total / 60))} min`;
  }
  return `${READY_CHAPTERS.length} of ${CHAPTERS.length} parts ready`;
}

// The line at the foot of the rail, for as long as a chapter is still
// unfilmed. It names the chapters by their real position in the rail, so it
// cannot promise a part that is already here or miss one that is not.
function pendingLabel() {
  const numbers = PENDING_CHAPTERS.map(
    (chapter) => CHAPTERS.indexOf(chapter) + 1,
  );
  if (numbers.length === 1) {
    return `Chapter ${numbers[0]} is still being filmed. It appears here as soon as it is ready.`;
  }
  const list = `${numbers.slice(0, -1).join(", ")} and ${numbers[numbers.length - 1]}`;
  return `Chapters ${list} are still being filmed. They appear here as soon as they are ready.`;
}

export default function BriefingRoom() {
  const [activeIndex, setActiveIndex] = useState(0);
  const [isPlaying, setIsPlaying] = useState(false);
  const [currentTime, setCurrentTime] = useState(0);
  const [duration, setDuration] = useState(CHAPTERS[0].seconds ?? 0);
  const [isScrubFocused, setIsScrubFocused] = useState(false);
  const videoRef = useRef(null);
  const wantsPlayRef = useRef(false);
  const mountedRef = useRef(false);
  const scrubbingRef = useRef(false);
  // Where a click landed inside a chapter that is still loading. A ratio
  // rather than a time, because the figure it has to be scaled against is
  // the one thing not known yet.
  const pendingSeekRatioRef = useRef(null);

  const active = CHAPTERS[activeIndex];
  const progress = duration > 0 ? Math.min(1, currentTime / duration) : 0;
  // The chrome is up whenever the video is not playing, and stays up while a
  // keyboard user is on the seek bar so the thing they are driving is visible.
  const chromeVisible = !isPlaying || isScrubFocused;

  const play = useCallback(() => {
    const video = videoRef.current;
    if (!video) return;
    const started = video.play();
    // Safari rejects the promise when the gesture is lost; the chrome has to
    // come back rather than sit there hidden over a paused frame.
    if (started && typeof started.catch === "function") {
      started.catch(() => setIsPlaying(false));
    }
  }, []);

  const toggle = useCallback(() => {
    const video = videoRef.current;
    if (!video) return;
    if (video.paused) play();
    else video.pause();
  }, [play]);

  // Seeking. Every jump is clamped against the *element's* own duration
  // rather than the `seconds` in the table above: that figure only weights
  // the strip until metadata arrives, and a seek past the real end leaves the
  // video parked on its last frame with `ended` never firing. Before metadata
  // there is no duration to scale against, so a click is ignored rather than
  // sending the playhead somewhere arbitrary.
  const seekToSeconds = useCallback((seconds) => {
    const video = videoRef.current;
    if (!video) return;
    const total = video.duration;
    if (!Number.isFinite(total) || total <= 0) return;
    const next = Math.min(total, Math.max(0, seconds));
    video.currentTime = next;
    // Set alongside the element rather than waiting for `timeupdate`, which
    // a paused video fires late enough to show as a lag under the cursor.
    setCurrentTime(next);
  }, []);

  const seekToRatio = useCallback(
    (ratio) => {
      const video = videoRef.current;
      if (!video) return;
      const clamped = Math.min(1, Math.max(0, ratio));
      const total = video.duration;
      if (!Number.isFinite(total) || total <= 0) {
        // A chapter swapped in a moment ago has no duration yet. Park the
        // ratio instead of dropping it — `applyPendingSeek` lands it as soon
        // as the file reports one — and move the readout against the table's
        // own figure so the strip follows the pointer meanwhile.
        pendingSeekRatioRef.current = clamped;
        setCurrentTime(clamped * duration);
        return;
      }
      seekToSeconds(clamped * total);
    },
    [duration, seekToSeconds],
  );

  // The deferred half of a cross-chapter jump. Reached from `loadedmetadata`
  // and from `durationchange`, whichever reports the runtime first, and
  // consumed once so a later reload cannot drag the playhead back.
  const applyPendingSeek = useCallback((video) => {
    const pending = pendingSeekRatioRef.current;
    if (pending == null) return;
    const total = video.duration;
    if (!Number.isFinite(total) || total <= 0) return;
    pendingSeekRatioRef.current = null;
    const next = Math.min(total, Math.max(0, pending * total));
    video.currentTime = next;
    setCurrentTime(next);
  }, []);

  // Moving the playhead to a point inside *any* filmed chapter. This is what
  // a click on one of the three segments means, and what a chapter button on
  // the rail asks for with a ratio of 0. Inside the chapter already mounted
  // it is an ordinary seek; into another one the element's `src` has to be
  // swapped and reloaded first, so the position is parked in the ref above
  // and applied when that file reports its duration. The chapter is switched
  // whether or not anything is playing, so a click into part two from a
  // paused part one lands on the frame it asked for.
  const goToChapter = useCallback(
    (index, { ratio = 0, autoPlay = false } = {}) => {
      const chapter = CHAPTERS[index];
      if (!chapter.videoUrl) return;

      if (index === activeIndex) {
        seekToRatio(ratio);
        if (autoPlay) play();
        return;
      }

      pendingSeekRatioRef.current = ratio;
      wantsPlayRef.current = autoPlay;
      setActiveIndex(index);
      // Both move to the new chapter now rather than when its metadata
      // lands, so the segment under the pointer fills on the click;
      // `onLoadedMetadata` replaces them with the file's own figures.
      setDuration(chapter.seconds ?? 0);
      setCurrentTime(ratio * (chapter.seconds ?? 0));
    },
    [activeIndex, play, seekToRatio],
  );

  // The bar's own box is what the ratio is measured against, so the padding
  // that enlarges the hit area has to stay vertical — horizontal padding
  // would offset every click by its width.
  const ratioAt = (element, clientX) => {
    const rect = element.getBoundingClientRect();
    if (rect.width <= 0) return 0;
    return Math.min(1, Math.max(0, (clientX - rect.left) / rect.width));
  };

  // One handler for all three segments. The ratio is measured against the
  // segment that was actually pressed, so a click two thirds of the way into
  // part two means two thirds of part two — not of the chapter playing.
  const handleScrubDown = (index) => (event) => {
    if (event.button > 0) return;
    if (!CHAPTERS[index].videoUrl) return;
    scrubbingRef.current = true;
    try {
      // Capture keeps a drag alive once the pointer leaves the 4px rule,
      // which it does immediately on any real drag.
      event.currentTarget.setPointerCapture(event.pointerId);
    } catch {
      // An enhancement only: without it a drag that leaves the bar stops
      // updating rather than failing the click that started it.
    }
    goToChapter(index, {
      ratio: ratioAt(event.currentTarget, event.clientX),
      // A jump made while something is playing keeps playing; one made from
      // a paused video parks on the frame asked for. Either way the click
      // decides the position, never whether the video runs.
      autoPlay: isPlaying,
    });
  };

  const handleScrubMove = (index) => (event) => {
    if (!scrubbingRef.current) return;
    // The press has already made this segment the active one, so a drag is
    // an ordinary scrub within it. A move on any other segment is a stray
    // event from a capture that has not been released yet.
    if (index !== activeIndex) return;
    seekToRatio(ratioAt(event.currentTarget, event.clientX));
  };

  const handleScrubUp = (event) => {
    if (!scrubbingRef.current) return;
    scrubbingRef.current = false;
    const node = event.currentTarget;
    if (node.hasPointerCapture?.(event.pointerId)) {
      node.releasePointerCapture(event.pointerId);
    }
  };

  const handleScrubKeyDown = (index) => (event) => {
    // There is no playhead inside a chapter that is not the one playing, so
    // nothing for an arrow key to step. Enter and Space open it at the
    // start, which is the one position a key press can be taken to mean.
    if (index !== activeIndex) {
      if (event.key !== "Enter" && event.key !== " " && event.key !== "Spacebar") {
        return;
      }
      event.preventDefault();
      goToChapter(index, { ratio: 0, autoPlay: true });
      return;
    }

    const video = videoRef.current;
    if (!video) return;
    switch (event.key) {
      case "ArrowRight":
      case "ArrowUp":
        seekToSeconds(video.currentTime + SEEK_STEP_SECONDS);
        break;
      case "ArrowLeft":
      case "ArrowDown":
        seekToSeconds(video.currentTime - SEEK_STEP_SECONDS);
        break;
      case "Home":
        seekToSeconds(0);
        break;
      case "End":
        seekToRatio(1);
        break;
      default:
        return;
    }
    // Only now, so an unhandled key still scrolls the page as it would.
    event.preventDefault();
  };

  // React swaps the `src` on the render after `activeIndex` changes, so the
  // element has to be reloaded — and played — here rather than in the click
  // handler, which still holds the previous chapter's video. The *seek* is
  // deliberately not done here: there is no duration to scale a ratio
  // against until metadata arrives. Playing is, because this effect still
  // runs inside the click that caused it and Safari will not start a video
  // from a callback that has lost the gesture.
  useEffect(() => {
    const video = videoRef.current;
    if (!video) return;
    if (!mountedRef.current) {
      mountedRef.current = true;
      return;
    }
    video.load();
    if (wantsPlayRef.current) {
      wantsPlayRef.current = false;
      play();
    }
  }, [activeIndex, play]);

  // A chapter button on the rail is the same jump the strip makes, fixed at
  // the start of the chapter and always playing — that button is a play
  // button, not a scrubber.
  const handleSelectChapter = (index) => {
    goToChapter(index, { ratio: 0, autoPlay: true });
  };

  // Both filmed chapters put type in the band this furniture sits over —
  // chapter one fades up from black and closes on a branded end card, and
  // chapter two opens and closes on full-frame title cards — so the badge,
  // the scrims and the caption block fade out while it plays and come back
  // on pause and on hover. Deliberately not `group-focus-within`: clicking
  // the play button focuses it, which would hold the chrome open over the
  // very frames it has to clear.

  return (
    <div
      data-cn-reveal
      className="cn-reveal grid grid-cols-1 overflow-hidden rounded-cn-lg border border-cn-rule bg-white shadow-cn-1 lg:grid-cols-[minmax(0,8fr)_minmax(0,4fr)]"
    >
      {/* The video. `min-h-full` lets it run the full depth of the chapter
          list beside it; below the breakpoint it falls back to the file's own
          16/9, so nothing is cropped off the sides of a caption. */}
      <div className="group relative aspect-video min-h-full overflow-hidden bg-cn-ink lg:aspect-auto">
        <video
          ref={videoRef}
          src={active.videoUrl ?? undefined}
          poster={active.poster ?? undefined}
          preload="metadata"
          playsInline
          onPlay={() => setIsPlaying(true)}
          onPause={() => setIsPlaying(false)}
          onEnded={() => {
            setIsPlaying(false);
            setCurrentTime(duration);
          }}
          onLoadedMetadata={(event) => {
            const loaded = event.currentTarget.duration;
            if (Number.isFinite(loaded) && loaded > 0) setDuration(loaded);
            applyPendingSeek(event.currentTarget);
          }}
          // Belt and braces for a file that reports its runtime late: both
          // events do the same idempotent thing, and `applyPendingSeek`
          // spends the parked ratio once.
          onDurationChange={(event) => {
            const loaded = event.currentTarget.duration;
            if (Number.isFinite(loaded) && loaded > 0) setDuration(loaded);
            applyPendingSeek(event.currentTarget);
          }}
          onTimeUpdate={(event) =>
            setCurrentTime(event.currentTarget.currentTime)
          }
          onClick={toggle}
          className="h-full w-full cursor-pointer object-cover select-none"
        />

        <div
          aria-hidden={chromeVisible ? undefined : "true"}
          className={`pointer-events-none absolute inset-0 z-[2] transition-opacity duration-300 ease-cn-out ${
            chromeVisible ? "opacity-100" : "opacity-0 group-hover:opacity-100"
          }`}
        >
          {/* The design's two scrims: a flat wash over the whole frame and a
              masked band under the caption so white type stays legible. */}
          <div className="absolute inset-0 bg-[rgba(10,16,40,0.28)]" />
          <div className="absolute inset-x-0 bottom-0 h-[45%] bg-[rgba(10,16,40,0.55)] [mask-image:linear-gradient(180deg,transparent,#000_70%)] [-webkit-mask-image:linear-gradient(180deg,transparent,#000_70%)]" />

          <span className="absolute top-6 left-6 rounded-full border border-white/[0.22] bg-white/[0.14] px-3 py-[5px] text-cn-xs font-semibold text-white backdrop-blur-[8px]">
            Founder briefing
          </span>

          <div className="absolute right-6 bottom-6 left-6 grid gap-3 text-white sm:right-10 sm:left-10">
            <div className="grid gap-1">
              <span className="text-cn-sm text-cn-on-ink-2">
                Chapter {activeIndex + 1} of {CHAPTERS.length}
              </span>
              <strong className="hidden text-cn-xl leading-[1.2] tracking-[-0.02em] sm:block">
                {active.title}
              </strong>
            </div>
            {/* One segment per chapter, the active one filling with the real
                playhead rather than snapping between whole chapters — and
                every *filmed* segment is a transport, not only the one
                playing. Click anywhere on part two while part one is running
                and the player swaps chapter and lands at that point inside
                it; drag to scrub; arrow/Home/End step the chapter playing
                and Enter/Space open one that is not. The hit area is
                `py-2 -my-2`: 20px of target for a 4px rule, taken out of the
                layout again by the negative margin so nothing moves. A
                segment whose chapter has not been filmed stays decorative —
                there is no footage to seek into.

                It accepts a pointer only while the chrome is actually on
                screen. A transparent scrubber lying over a playing video
                would swallow the click meant to pause it and send the
                playhead somewhere nobody asked for. For the same reason it
                leaves the tab order when the chrome goes: a focusable control
                inside an `aria-hidden` region is a trap, and seeking a
                playing video from the keyboard is a pause away. */}
            <div className="mt-2 flex items-center gap-1">
              {CHAPTERS.map((chapter, index) => {
                const isCurrent = index === activeIndex;
                const isReady = Boolean(chapter.videoUrl);
                const fill =
                  index < activeIndex ? 1 : isCurrent ? progress : 0;
                const rule = (
                  <i
                    className={`block h-1 overflow-hidden rounded-[2px] bg-white/[0.28] transition-colors duration-150 ${
                      isReady && !isCurrent
                        ? "group-hover/seek:bg-white/[0.5]"
                        : ""
                    }`}
                  >
                    <i
                      className="block h-full rounded-[2px] bg-white"
                      style={{ width: `${fill * 100}%` }}
                    />
                  </i>
                );

                if (!isReady) {
                  return (
                    <div key={chapter.id} aria-hidden="true" className="flex-1">
                      {rule}
                    </div>
                  );
                }

                return (
                  <div
                    key={chapter.id}
                    // A slider only where there is a playhead to report. The
                    // other filmed segments are jumps, and a `slider` with no
                    // value of its own would be announced as one.
                    role={isCurrent ? "slider" : "button"}
                    tabIndex={chromeVisible ? 0 : -1}
                    title={`Chapter ${index + 1} · ${formatTime(
                      isCurrent ? duration : (chapter.seconds ?? 0),
                    )}`}
                    aria-label={
                      isCurrent
                        ? `Seek within chapter ${index + 1}, ${chapter.title}`
                        : `Play chapter ${index + 1}, ${chapter.title}`
                    }
                    aria-valuemin={isCurrent ? 0 : undefined}
                    aria-valuemax={isCurrent ? Math.round(duration) : undefined}
                    aria-valuenow={
                      isCurrent
                        ? Math.round(Math.min(currentTime, duration))
                        : undefined
                    }
                    aria-valuetext={
                      isCurrent
                        ? `${formatTime(currentTime)} of ${formatTime(duration)}`
                        : undefined
                    }
                    onPointerDown={handleScrubDown(index)}
                    onPointerMove={handleScrubMove(index)}
                    onPointerUp={handleScrubUp}
                    onPointerCancel={handleScrubUp}
                    onKeyDown={handleScrubKeyDown(index)}
                    onFocus={(event) =>
                      setIsScrubFocused(isKeyboardFocus(event.currentTarget))
                    }
                    onBlur={() => setIsScrubFocused(false)}
                    className={`group/seek relative -my-2 flex-1 cursor-pointer touch-none py-2 focus-visible:outline-2 focus-visible:outline-offset-4 focus-visible:outline-white ${
                      chromeVisible
                        ? "pointer-events-auto"
                        : "pointer-events-none group-hover:pointer-events-auto"
                    }`}
                  >
                    {rule}
                    {/* The handle is the affordance: the design has no knob
                        sitting on the rule, so it is drawn only while the
                        pointer or the keyboard is actually on the bar — and
                        only on the segment that has a playhead. A knob at the
                        left edge of a part that is not playing would read as
                        a position rather than an invitation; that segment
                        brightens instead. */}
                    {isCurrent && (
                      <span
                        aria-hidden="true"
                        className="pointer-events-none absolute top-1/2 h-2.5 w-2.5 -translate-x-1/2 -translate-y-1/2 rounded-full bg-white opacity-0 shadow-[0_0_0_3px_rgba(10,16,40,0.35)] transition-opacity duration-150 group-hover/seek:opacity-100 group-focus/seek:opacity-100"
                        style={{ left: `${fill * 100}%` }}
                      />
                    )}
                  </div>
                );
              })}
            </div>
            <div className="flex justify-between text-cn-xs text-cn-on-ink-2 tabular-nums">
              <span>{formatTime(currentTime)}</span>
              <span>{formatTime(duration)}</span>
            </div>
          </div>
        </div>

        {/* Kept in the DOM while it plays rather than unmounted, so there is
            always a focusable control for pausing. */}
        <button
          type="button"
          aria-label={isPlaying ? "Pause chapter" : "Play chapter"}
          onClick={toggle}
          className={`absolute top-1/2 left-1/2 z-[3] grid h-14 w-14 -translate-x-1/2 -translate-y-[70%] place-items-center rounded-full border-0 bg-white text-cn-accent transition duration-200 ease-cn-out hover:scale-[1.06] focus-visible:opacity-100 active:scale-[0.97] sm:h-[72px] sm:w-[72px] sm:-translate-y-[60%] ${
            chromeVisible ? "opacity-100" : "opacity-0 group-hover:opacity-100"
          }`}
        >
          {isPlaying ? (
            <svg
              width="26"
              height="26"
              viewBox="0 0 24 24"
              fill="none"
              stroke="currentColor"
              strokeWidth="2.2"
              strokeLinecap="round"
              strokeLinejoin="round"
              aria-hidden="true"
            >
              <path d="M9 5v14M15 5v14" />
            </svg>
          ) : (
            <svg
              width="26"
              height="26"
              viewBox="0 0 24 24"
              fill="none"
              stroke="currentColor"
              strokeWidth="2.2"
              strokeLinecap="round"
              strokeLinejoin="round"
              aria-hidden="true"
              className="translate-x-[2px]"
            >
              <path d="M7 4l13 8-13 8z" />
            </svg>
          )}
        </button>
      </div>

      {/* The chapter list. */}
      <div className="flex flex-col border-t border-cn-rule bg-white lg:border-t-0 lg:border-l">
        <div className="flex items-center justify-between border-b border-cn-rule px-6 py-4">
          <b className="text-cn-base">Chapters</b>
          <span className="rounded-full bg-cn-paper-3 px-2.5 py-[3px] text-cn-xs font-semibold text-cn-accent-3">
            {partsLabel()}
          </span>
        </div>

        <ol className="m-0 grid flex-1 list-none content-start gap-1 p-2 lg:content-evenly">
          {CHAPTERS.map((chapter, index) => {
            const isCurrent = index === activeIndex;
            const isReady = Boolean(chapter.videoUrl);
            return (
              <li key={chapter.id}>
                <button
                  type="button"
                  disabled={!isReady}
                  aria-current={isCurrent ? "true" : undefined}
                  onClick={() => handleSelectChapter(index)}
                  className={`group grid w-full grid-cols-[40px_minmax(0,1fr)_auto] items-center gap-4 rounded-cn border-0 p-4 text-left text-cn-ink transition-[background-color,transform] duration-200 ease-cn-out hover:-translate-y-px ${
                    isCurrent
                      ? "bg-cn-paper-2 shadow-[inset_3px_0_0_var(--color-cn-accent)]"
                      : "bg-transparent"
                  } ${
                    isReady
                      ? isCurrent
                        ? ""
                        : "hover:bg-cn-paper-2"
                      : "cursor-not-allowed"
                  }`}
                >
                  <span
                    className={`grid h-10 w-10 place-items-center rounded-full border text-cn-sm font-bold ${
                      isCurrent
                        ? "border-cn-accent bg-cn-accent text-white"
                        : isReady
                          ? "border-cn-rule-strong bg-white text-cn-ink-2"
                          : "border-cn-rule bg-cn-paper-2 text-cn-muted"
                    }`}
                  >
                    <span
                      className={
                        isCurrent
                          ? "hidden"
                          : isReady
                            ? "group-hover:hidden"
                            : ""
                      }
                    >
                      {index + 1}
                    </span>
                    {isReady && (
                      <svg
                        width="14"
                        height="14"
                        viewBox="0 0 24 24"
                        fill="none"
                        stroke="currentColor"
                        strokeWidth="2.4"
                        strokeLinecap="round"
                        strokeLinejoin="round"
                        aria-hidden="true"
                        className={
                          isCurrent ? "block" : "hidden group-hover:block"
                        }
                      >
                        <path d="M7 4l13 8-13 8z" />
                      </svg>
                    )}
                  </span>
                  <span className="grid min-w-0 gap-0.5">
                    <span
                      className={`text-cn-xs font-semibold ${
                        isCurrent ? "text-cn-accent" : "text-cn-muted"
                      }`}
                    >
                      Chapter {index + 1}
                    </span>
                    <span
                      className={`font-semibold leading-[1.35] ${
                        isReady ? "" : "text-cn-muted"
                      }`}
                    >
                      {chapter.title}
                    </span>
                  </span>
                  {isReady ? (
                    <span className="text-cn-sm text-cn-muted tabular-nums">
                      {formatTime(
                        isCurrent ? duration : (chapter.seconds ?? 0),
                      )}
                    </span>
                  ) : (
                    <span className="rounded-full bg-cn-paper-3 px-2.5 py-[3px] text-cn-xs font-semibold text-cn-muted">
                      Soon
                    </span>
                  )}
                </button>
              </li>
            );
          })}
        </ol>

        {/* The foot of the rail, and only while a chapter is still unfilmed.
            The total runtime used to sit here as well; it said nothing the
            chip above the list does not already say ("3 parts, 3 min"), so
            the rail now ends on the chapters themselves. What is left is the
            one thing the table knows and nothing else on the panel says:
            which part has not been filmed yet. With every chapter in, this
            renders nothing at all. */}
        {PENDING_CHAPTERS.length > 0 && (
          <div className="mt-auto border-t border-cn-rule px-6 py-5">
            <p className="m-0 text-cn-sm leading-[1.5] text-cn-ink-2">
              {pendingLabel()}
            </p>
          </div>
        )}
      </div>
    </div>
  );
}

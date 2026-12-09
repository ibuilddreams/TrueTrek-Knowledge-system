"use client";

import { useCallback, useEffect, useRef, useState } from "react";

import AdvisorAvatar from "@/components/ui/AdvisorAvatar";
import { ADVISORY_COUNCIL } from "@/data/advisoryCouncil";

// The design's briefing room (`.brief` in new-design.html): the founder's
// video on the left over eight columns, the chapter list on the right over
// four. The design file ships it as a still with a "video coming" note; here
// the same furniture drives the real file, so the play button, the chapter
// rail and the progress strip are wired rather than decorative.
//
// Only chapter one has been filmed. A chapter without a `videoUrl` is listed
// but not playable — the rail still says there are three parts, and dropping
// the next file in is one line here (a `videoUrl`, its `seconds`, and a
// poster frame beside it in `/public/videos/`). Everything that reads like a
// fact — the per-chapter runtime, the "parts ready" chip, the segment widths
// under the title — is derived from that table rather than written out, so a
// chapter that does not exist is never advertised as if it did.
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
    videoUrl: null,
    poster: null,
    seconds: null,
  },
  {
    id: "ch-portal",
    title: "The portal and live drills walkthrough",
    videoUrl: null,
    poster: null,
    seconds: null,
  },
];

const READY_CHAPTERS = CHAPTERS.filter((chapter) => Boolean(chapter.videoUrl));

// Who is speaking, read off the council roster rather than written out again
// here, so the name, the role and the portrait under "Narrated by" cannot
// drift from the one record every other surface renders him from. Looked up
// by slug rather than through `getCouncilAdvisor`, which falls back to the
// first advisor on the rail when it does not recognise an id — a different
// man's face under this credit is worse than no face at all, which is why
// the strip is dropped entirely if the record ever goes.
const NARRATOR = ADVISORY_COUNCIL.find(
  (advisor) => advisor.slug === "oumar-hill",
);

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
      seekToSeconds(ratio * video.duration);
    },
    [seekToSeconds],
  );

  // The bar's own box is what the ratio is measured against, so the padding
  // that enlarges the hit area has to stay vertical — horizontal padding
  // would offset every click by its width.
  const ratioAt = (element, clientX) => {
    const rect = element.getBoundingClientRect();
    if (rect.width <= 0) return 0;
    return Math.min(1, Math.max(0, (clientX - rect.left) / rect.width));
  };

  const handleScrubDown = (event) => {
    if (event.button > 0) return;
    scrubbingRef.current = true;
    try {
      // Capture keeps a drag alive once the pointer leaves the 4px rule,
      // which it does immediately on any real drag.
      event.currentTarget.setPointerCapture(event.pointerId);
    } catch {
      // An enhancement only: without it a drag that leaves the bar stops
      // updating rather than failing the click that started it.
    }
    seekToRatio(ratioAt(event.currentTarget, event.clientX));
  };

  const handleScrubMove = (event) => {
    if (!scrubbingRef.current) return;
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

  const handleScrubKeyDown = (event) => {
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
  // handler, which still holds the previous chapter's video.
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

  const handleSelectChapter = (index) => {
    const chapter = CHAPTERS[index];
    if (!chapter.videoUrl) return;

    if (index === activeIndex) {
      const video = videoRef.current;
      if (video) video.currentTime = 0;
      setCurrentTime(0);
      play();
      return;
    }

    wantsPlayRef.current = true;
    setActiveIndex(index);
    setCurrentTime(0);
    setDuration(chapter.seconds ?? 0);
  };

  // The video fades up from black and closes on a branded end card, and the
  // furniture sits over the band that card's wordmark and strapline occupy —
  // so the badge, the scrims and the caption block fade out while it plays
  // and come back on pause and on hover. Deliberately not
  // `group-focus-within`: clicking the play button focuses it, which would
  // hold the chrome open over the very frames it has to clear.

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
                playhead rather than snapping between whole chapters — and the
                active one is also the transport. It is a `slider` rather than
                a row of decorative rules, so click anywhere on it to jump,
                drag to scrub, and arrow/Home/End to step it from the
                keyboard. The hit area is `py-2 -my-2`: 20px of target for a
                4px rule, taken out of the layout again by the negative margin
                so nothing moves. A segment whose chapter has not been filmed
                stays decorative — there is no footage to seek into.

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
                const fill =
                  index < activeIndex ? 1 : isCurrent ? progress : 0;
                const rule = (
                  <i className="block h-1 overflow-hidden rounded-[2px] bg-white/[0.28]">
                    <i
                      className="block h-full rounded-[2px] bg-white"
                      style={{ width: `${fill * 100}%` }}
                    />
                  </i>
                );

                if (!isCurrent) {
                  return (
                    <div key={chapter.id} aria-hidden="true" className="flex-1">
                      {rule}
                    </div>
                  );
                }

                return (
                  <div
                    key={chapter.id}
                    role="slider"
                    tabIndex={chromeVisible ? 0 : -1}
                    aria-label={`Seek within chapter ${index + 1}, ${chapter.title}`}
                    aria-valuemin={0}
                    aria-valuemax={Math.round(duration)}
                    aria-valuenow={Math.round(Math.min(currentTime, duration))}
                    aria-valuetext={`${formatTime(currentTime)} of ${formatTime(
                      duration,
                    )}`}
                    onPointerDown={handleScrubDown}
                    onPointerMove={handleScrubMove}
                    onPointerUp={handleScrubUp}
                    onPointerCancel={handleScrubUp}
                    onKeyDown={handleScrubKeyDown}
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
                        pointer or the keyboard is actually on the bar. */}
                    <span
                      aria-hidden="true"
                      className="pointer-events-none absolute top-1/2 h-2.5 w-2.5 -translate-x-1/2 -translate-y-1/2 rounded-full bg-white opacity-0 shadow-[0_0_0_3px_rgba(10,16,40,0.35)] transition-opacity duration-150 group-hover/seek:opacity-100 group-focus/seek:opacity-100"
                      style={{ left: `${fill * 100}%` }}
                    />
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

        <ol className="m-0 grid flex-1 list-none content-start gap-0.5 p-2">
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
                  className={`group grid w-full grid-cols-[40px_minmax(0,1fr)_auto] items-center gap-4 rounded-cn border-0 p-4 text-left text-cn-ink transition-colors duration-200 ease-cn-out ${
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

        {NARRATOR && (
          <div className="flex items-center gap-3 border-t border-cn-rule px-6 py-4 text-cn-sm text-cn-ink-2">
            {/* Every advisor portrait on the site goes through here, so a
                seat whose photograph has not arrived falls back to an
                initial rather than a broken frame or a stand-in face. */}
            <AdvisorAvatar
              name={NARRATOR.name}
              src={NARRATOR.photo}
              className="h-10 w-10 shrink-0 rounded-full object-cover shadow-[0_0_0_2px_var(--color-cn-paper),0_0_0_3px_var(--color-cn-rule)]"
            />
            <span>
              <small className="block text-cn-xs text-cn-muted">
                Narrated by
              </small>
              <b className="text-cn-ink">{NARRATOR.name}</b>,{" "}
              {NARRATOR.role.toLowerCase()}
            </span>
          </div>
        )}
      </div>
    </div>
  );
}

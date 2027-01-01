"use client";

import { Check, Lock, Play } from "lucide-react";
import { getLessonTypeMeta } from "@/lib/curriculumMeta";

/**
 * The one row the student's curriculum is drawn with, and the tile that heads
 * it — shared by the lesson screen's playlist rail
 * (`lesson-view/CurriculumPanel`) and the course page's module accordion
 * (`course-detail/CourseDetailScreen`).
 *
 * They are two views of the same list and a student moves between them
 * constantly, so a row must not look like a different kind of thing on each.
 * What differs is only the width they have: the rail stacks a row's status
 * under its title, while the page has room to put it at the right-hand edge.
 * That is the `pill` / `trailing` pair below, and it is the whole of the
 * difference.
 */

/** "5 min" / "1h 20m", and nothing at all for a lesson nobody has timed. */
export function formatLessonMinutes(value) {
  const minutes = Number(value) || 0;
  if (minutes <= 0) return null;
  if (minutes < 60) return `${minutes} min`;
  const hours = Math.floor(minutes / 60);
  const rest = minutes % 60;
  return rest > 0 ? `${hours}h ${rest}m` : `${hours}h`;
}

/** What kind of thing a lesson is, how it is pictured, and how long it takes. */
export function describeLesson(lesson) {
  const kind = getLessonTypeMeta(lesson?.content_type);
  return {
    tone: lesson?.content_type === "VIDEO" ? "video" : "reading",
    icon: kind.icon,
    meta: [kind.label, formatLessonMinutes(lesson?.duration_minutes)]
      .filter(Boolean)
      .join(" · "),
  };
}

/**
 * The 16:9 tile a row leads with — the playlist's thumbnail.
 *
 * A video wears **the player's own play button**: the accent-blue disc with a
 * white triangle that `VideoLessonPlayer` puts over its poster, shrunk to fit
 * here. The mark is the same one the student is about to press, so the list
 * and the screen beside it say "video" the same way; the frame around it is
 * the portal's light blue rather than a black rectangle, because there is no
 * frame of film behind it and a black box with nothing in it reads as a
 * picture that failed to load.
 *
 * `reading` is the lighter tile every other kind of lesson wears and `task`
 * the quiet grey one an assignment or a quiz gets, since neither is part of
 * the reading. A finished row keeps its tile and takes a **green tick in the
 * corner** rather than swapping the picture for one, exactly as a watched
 * video does: what a row is and whether it is done are two facts, and the
 * tile should not have to choose between them.
 */
const TILE_TONES = {
  video: "bg-cn-p-soft",
  reading: "bg-cn-p-soft text-cn-p-accent",
  task: "bg-cn-p-neutral-bg text-cn-p-ink-2",
};

// The open row is filled with the same soft blue the tiles are, so there the
// frame goes white instead: otherwise the tile dissolves into the row and the
// one row a reader is looking at is the only one with no thumbnail.
const ACTIVE_TILE_TONES = {
  video: "bg-cn-p-card",
  reading: "bg-cn-p-card text-cn-p-accent",
  task: "bg-cn-p-card text-cn-p-ink-2",
};

export function RowTile({ tone, icon: Icon, isCompleted, isActive, isLocked = false }) {
  const tones = isActive ? ACTIVE_TILE_TONES : TILE_TONES;
  return (
    <span
      className={`relative grid h-[34px] w-[52px] flex-none place-items-center overflow-hidden rounded-lg ${
        tones[tone] ?? tones.reading
      }`}
    >
      {/* A locked row says so before it says anything else. Asked first
          because a video tile draws its own play badge and would otherwise
          invite a click on a row that cannot be opened. */}
      {isLocked ? (
        <Lock aria-hidden="true" className="h-4 w-4" strokeWidth={2} />
      ) : tone === "video" ? (
        <span className="grid h-5 w-5 place-items-center rounded-full bg-cn-p-accent text-white shadow-sm">
          {/* `ml-px` and the fill are the player's own: a triangle is heavier
              on its left, so it only looks centred once nudged right. */}
          <Play aria-hidden="true" className="ml-px h-2.5 w-2.5 fill-white" />
        </span>
      ) : (
        Icon && <Icon aria-hidden="true" className="h-4 w-4" strokeWidth={2} />
      )}
      {isCompleted && (
        <span className="absolute right-0 bottom-0 grid h-[15px] w-[16px] place-items-center rounded-tl-md bg-cn-p-ok text-white">
          <Check aria-hidden="true" className="h-2.5 w-2.5" strokeWidth={4} />
        </span>
      )}
    </span>
  );
}

/**
 * One row: a bordered card holding the tile, a two-line title and the line of
 * detail under it.
 *
 * The three states are the **border's** to tell, which is why the rows are
 * cards at all — open is the accent outline on the soft fill, done is a green
 * one, and everything else is the hairline. The title wraps to two lines
 * rather than truncating: these are sentences ("You Are Not Starting From
 * Zero"), and a list cut at 28 characters hides the word that tells two
 * lessons apart.
 */
export function CurriculumRow({
  isActive = false,
  isCompleted = false,
  isDisabled = false,
  onClick,
  tile,
  title,
  meta,
  pill,
  trailing,
  rowRef,
}) {
  const border = isActive
    ? "border-cn-p-accent bg-cn-p-soft"
    : isCompleted
      ? "border-cn-p-ok/40 bg-cn-p-card hover:border-cn-p-ok hover:bg-cn-p-page"
      : "border-cn-p-line bg-cn-p-card hover:border-cn-p-line-2 hover:bg-cn-p-page";

  return (
    <button
      ref={rowRef}
      type="button"
      onClick={isDisabled ? undefined : onClick}
      disabled={isDisabled}
      aria-current={isActive ? "true" : undefined}
      className={`flex w-full items-center gap-2.5 rounded-xl border p-2 text-left transition-colors duration-150 disabled:cursor-not-allowed disabled:opacity-55 disabled:hover:border-cn-p-line disabled:hover:bg-cn-p-card ${border}`}
    >
      {tile}
      <span className="flex min-w-0 flex-1 flex-col gap-1">
        <span
          className={`line-clamp-2 text-[12.5px] leading-[1.35] font-semibold ${
            isActive
              ? "text-cn-p-soft-ink"
              : isCompleted
                ? // Finished work recedes so the next thing to do is what the
                  // eye lands on. Receded, never struck through: these stay
                  // worth re-reading.
                  "text-cn-p-ink-2"
                : "text-cn-p-ink"
          }`}
        >
          {title}
        </span>
        {(meta || pill) && (
          <span className="flex flex-wrap items-center gap-x-2 gap-y-1">
            {meta && <span className="truncate text-[11px] text-cn-p-muted">{meta}</span>}
            {pill}
          </span>
        )}
      </span>
      {trailing && <span className="flex flex-none items-center gap-3 pr-1">{trailing}</span>}
    </button>
  );
}

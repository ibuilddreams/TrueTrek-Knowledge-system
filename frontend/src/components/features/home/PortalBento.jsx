"use client";

import { useEffect, useState } from "react";
import { useQuery } from "@tanstack/react-query";
import { Check, Play } from "lucide-react";
import { DELIVERY_MODE_OPTIONS } from "@/lib/courseDeliveryMode";
import { getMyPointsSummary } from "@/services/pointsService";
import { useAuth } from "@/hooks/useAuth";
import CountUp from "./CountUp";
import DailyDrillTile from "./DailyDrillTile";

// The design's portal bento: one wide tile showing progress tracking, then
// four narrow ones for grading, the daily drill, course types and rewards.
//
// Everything inside the tiles is an *illustration* of the portal, not live
// data — a signed-out visitor has no courses, no points and no grades, and
// the section's job is to show what the portal looks like. The sample rows
// are therefore fixed, and deliberately use the same course codes and
// pathway photographs the real catalog uses so the picture is honest.
//
// Two tiles are exceptions. The daily drill is the only thing here a visitor
// can do without an account, so it plays a real published drill rather than
// miming one (see `DailyDrillTile`); and the rewards tile shows a signed-in
// student their actual balance (see `RewardsTile`), since by then there is a
// real number and showing an invented one beside it would be a lie.
const LESSON_ROWS = [
  {
    title: "The Athlete CEO Mindset",
    percent: 44,
    code: "CEO-101",
    teacher: "Michael Carter",
    next: "The Operating Cadence",
    image: "/images/design/path-ceo.webp",
  },
  {
    title: "The Coaching Exit Strategy",
    percent: 22,
    code: "COH-412",
    teacher: "Emily Rodriguez",
    next: "Preparing Years Before",
    image: "/images/design/path-coaching.webp",
  },
  {
    title: "Building the Target Fit Matrix",
    percent: 68,
    code: "REC-103",
    teacher: "David Nguyen",
    next: "The core model",
    image: "/images/design/path-recruiting.webp",
  },
];

// Built per tile rather than written once and overridden, because two
// background (or border, or text) utilities on one element resolve by the
// order Tailwind emits them, not the order they are written — appending
// `bg-cn-accent` to a string that already says `bg-white` silently loses, and
// the cobalt tile renders white with white text on it.
const TILE_BASE =
  "relative flex flex-col gap-4 overflow-hidden rounded-cn-lg border p-10 shadow-cn-1 transition-shadow duration-200 ease-cn-out hover:shadow-cn-2";

function tileClass(variant = "paper") {
  return variant === "cobalt"
    ? `${TILE_BASE} border-transparent bg-cn-accent text-cn-on-ink`
    : `${TILE_BASE} border-cn-rule bg-white`;
}
const TILE_H3_BASE = "text-cn-xl font-bold tracking-[-0.015em]";
const TILE_H3 = `${TILE_H3_BASE} text-cn-ink`;
// On the cobalt tile the heading and paragraph inherit the tile's own colour
// rather than naming one, for the same emission-order reason.
const TILE_H3_ON_COBALT = TILE_H3_BASE;
const TILE_P = "max-w-[42ch] text-cn-ink-2";
// `mt-auto` is what keeps every tile's panel on the same baseline however
// long the paragraph above it runs.
const MINI = "mt-auto grid gap-3 rounded-cn bg-cn-paper-2 p-4";

function Bar({ percent, className = "" }) {
  return (
    <span
      className={`block overflow-hidden rounded-full bg-cn-paper-4 ${className}`}
    >
      <span
        className="cn-bar-fill block h-full rounded-[inherit] bg-cn-accent"
        style={{ width: `${percent}%` }}
      />
    </span>
  );
}

// The rewards tile.
//
// A signed-in student sees their own balance — the same figure the portal's
// Rewards tab leads with, read from the same endpoint, so the homepage can
// never quote a number their portal disagrees with. The query is gated on
// being a *student* rather than merely signed in, because `/rewards/points/my/`
// is `IsStudent` and a teacher or admin reading this page would only earn a
// 403; they see the illustration, like everybody else signed out.
//
// `MENTOR_SESSION_POINTS` is the seeded "One-on-One Mentor Session" reward's
// own `points_required`. It is held here rather than fetched because this is
// marketing copy on a public page: naming the figure costs one constant, while
// resolving it would mean a catalog request for every visitor, and an admin
// who reprices that reward is editing the homepage's promise either way.
const MENTOR_SESSION_POINTS = 1000;

// What a signed-out visitor sees instead. Drawn from a range that stays short
// of the goal, so the bar still reads as progress towards something, and
// rounded to ten because every rule in `rewards` pays in round numbers.
const DEMO_POINTS_MIN = 320;
const DEMO_POINTS_MAX = 960;
const DEMO_POINTS_FALLBACK = 640;

function drawDemoPoints() {
  const span = (DEMO_POINTS_MAX - DEMO_POINTS_MIN) / 10;
  return DEMO_POINTS_MIN + Math.round(Math.random() * span) * 10;
}

function RewardsTile({ className = "", style }) {
  const { isAuthenticated, isStudent } = useAuth();
  const showsRealBalance = isAuthenticated && isStudent;

  // Drawn after mount, never during render: picking it while rendering gives
  // the server and the browser two different numbers and breaks hydration,
  // and redrawing it per render would make the figure flicker every time the
  // bento re-renders. The first paint shows the fallback, which `CountUp`
  // animates away from before anybody can read it.
  const [demoPoints, setDemoPoints] = useState(DEMO_POINTS_FALLBACK);
  useEffect(() => {
    setDemoPoints(drawDemoPoints());
  }, []);

  const { data: summary } = useQuery({
    queryKey: ["points", "summary"],
    queryFn: async () => {
      const response = await getMyPointsSummary();
      return response?.data || { balance: 0, total_earned: 0, total_spent: 0 };
    },
    enabled: showsRealBalance,
  });

  // The illustration stands in until a real balance is actually in hand, not
  // merely until the viewer is known to be a student. Auth rehydrates from the
  // cookie after the first paint and the request takes a moment after that, so
  // keying this on `showsRealBalance` alone would walk the figure from the
  // sample through a spurious zero to the truth — two visible jumps for one
  // number. This way there is exactly one, and nothing ever reads "0" except a
  // student whose balance really is nothing.
  const balance = showsRealBalance ? summary?.balance : undefined;
  const points = balance ?? demoPoints;
  const remaining = Math.max(0, MENTOR_SESSION_POINTS - points);
  const percent = Math.min(100, Math.round((points / MENTOR_SESSION_POINTS) * 100));

  return (
    <article data-cn-reveal style={style} className={`cn-reveal ${className}`}>
      <h3 className={TILE_H3}>Rewards that mean something</h3>
      <p className={TILE_P}>
        Quests and drills earn points for mentorship, merch and access.
      </p>
      <div className={MINI}>
        {/* "Reward points" is what the portal calls them — the rewards tab's
            own history view is "Reward points history" and the quest strip
            reads "Reward points today". */}
        <span className="text-cn-xs text-cn-muted">Reward points</span>
        <CountUp
          value={points}
          className="text-[clamp(2.5rem,3vw+1rem,3.5rem)] leading-none font-extrabold tracking-[-0.04em] tabular-nums text-cn-ink"
        />
        <Bar percent={percent} className="h-1.5" />
        <span className="text-cn-xs text-cn-muted">
          {remaining > 0
            ? `${remaining.toLocaleString()} points to a ${MENTOR_SESSION_POINTS.toLocaleString()}-point mentor session`
            : "Enough for a mentor session"}
        </span>
      </div>
    </article>
  );
}

export default function PortalBento() {
  return (
    <div id="portal-bento" className="grid gap-6 md:grid-cols-2 lg:grid-cols-6">
      {/* Progress tracking — the wide tile, split text / window. */}
      <article
        data-cn-reveal
        className={`cn-reveal ${tileClass()} md:col-span-2 lg:col-span-4 lg:grid lg:grid-cols-[minmax(0,5fr)_minmax(0,7fr)] lg:items-center lg:gap-10`}
      >
        <div className="grid content-center gap-4">
          <h3 className={TILE_H3}>Lessons that track themselves</h3>
          <p className={TILE_P}>
            Every lesson, assignment and quiz updates progress the moment it is
            done.
          </p>
          <ul className="mt-2 grid list-none gap-2 p-0 text-cn-sm text-cn-ink-2">
            {[
              "Progress saved on every lesson",
              "Your next lesson, always one click away",
            ].map((item) => (
              <li key={item} className="flex items-center gap-2">
                <Check
                  className="w-4 h-4 flex-none text-cn-accent"
                  strokeWidth={2.4}
                />
                {item}
              </li>
            ))}
          </ul>
        </div>

        <div className="overflow-hidden rounded-cn border border-cn-rule bg-white shadow-cn-2">
          <div className="flex items-center justify-between border-b border-cn-rule bg-cn-paper-2 px-4 py-3">
            <b className="text-cn-sm text-cn-ink">Continue learning</b>
            <span className="rounded-full bg-cn-paper-3 px-2.5 py-0.5 text-cn-xs font-semibold text-cn-accent-3">
              {LESSON_ROWS.length} in progress
            </span>
          </div>
          <ul className="m-0 list-none px-4 py-1">
            {LESSON_ROWS.map((row) => (
              <li
                key={row.code}
                className="grid grid-cols-[52px_minmax(0,1fr)] items-center gap-4 border-b border-cn-rule py-3 last:border-b-0"
              >
                <span className="h-[52px] w-[52px] overflow-hidden rounded-xl">
                  <img
                    src={row.image}
                    alt=""
                    width={104}
                    height={104}
                    loading="lazy"
                    className="h-full w-full object-cover"
                  />
                </span>
                <span className="grid min-w-0 gap-1.5">
                  <span className="flex items-baseline justify-between gap-3">
                    <b className="truncate text-cn-sm text-cn-ink">
                      {row.title}
                    </b>
                    <span className="text-cn-sm font-bold tabular-nums text-cn-accent">
                      {row.percent}%
                    </span>
                  </span>
                  <Bar percent={row.percent} className="h-[5px]" />
                  <span className="flex flex-wrap items-center gap-x-3 gap-y-1 text-cn-xs text-cn-muted">
                    <span className="font-bold text-cn-ink-2">{row.code}</span>
                    {row.teacher}
                    <span className="inline-flex items-center gap-1 font-semibold text-cn-accent-3 max-sm:w-full sm:ml-auto">
                      <Play className="w-3 h-3 fill-current text-cn-accent" />
                      Next: {row.next}
                    </span>
                  </span>
                </span>
              </li>
            ))}
          </ul>
        </div>
      </article>

      {/* Grading — the one cobalt tile in the grid. */}
      <article
        data-cn-reveal
        style={{ "--cn-d": 1 }}
        className={`cn-reveal ${tileClass("cobalt")} lg:col-span-2`}
      >
        <h3 className={TILE_H3_ON_COBALT}>Graded with feedback</h3>
        <p className="max-w-[42ch] text-cn-on-ink-2">
          Teachers grade from one queue. Students see the score and the note
          straight away.
        </p>
        <div className={`${MINI} bg-white/10`}>
          <div className="flex items-center justify-between gap-3 rounded-cn-sm bg-white/12 p-4">
            <span>
              <b className="block">CEO-101 Module 1</b>
              <span className="text-cn-xs opacity-80">
                Feedback from Michael Carter
              </span>
            </span>
            <span className="flex-none text-cn-2xl leading-[1.55] font-extrabold tracking-[-0.03em] whitespace-nowrap">
              <CountUp value={132} />
              <span className="text-cn-base opacity-60"> / 150</span>
            </span>
          </div>
        </div>
      </article>

      {/* The daily drill — the one tile that is not an illustration. */}
      <DailyDrillTile className={`${tileClass()} lg:col-span-2`} />

      {/* Course types, then the live classes that sit on top of them. */}
      <article
        data-cn-reveal
        style={{ "--cn-d": 1 }}
        className={`cn-reveal ${tileClass()} lg:col-span-2`}
      >
        <h3 className={TILE_H3}>Three ways to learn</h3>
        <p className={TILE_P}>
          Every course is one of three types — and instructors go live on top
          of them.
        </p>
        <ul className="grid gap-2">
          {DELIVERY_MODE_OPTIONS.map(({ value, label, summary, icon: Icon }) => (
            <li
              key={value}
              className="flex items-center gap-3 rounded-cn-sm border border-cn-rule bg-white p-3"
            >
              <span className="grid h-9 w-9 flex-none place-items-center rounded-full bg-cn-paper-2 text-cn-accent">
                <Icon className="h-4 w-4" />
              </span>
              <span className="grid min-w-0 gap-0.5">
                <b className="truncate text-cn-sm text-cn-ink">{label}</b>
                <span className="truncate text-cn-xs text-cn-muted">
                  {summary}
                </span>
              </span>
            </li>
          ))}
        </ul>
        <div className={MINI}>
          <div className="flex items-center justify-between gap-3">
            <span className="flex items-center gap-2 text-cn-sm font-semibold text-cn-ink">
              <span className="cn-livedot h-2 w-2 rounded-full bg-cn-live" />
              Office hours
            </span>
            <span className="flex">
              {["ER", "AJ", "LS", "+6"].map((initials) => (
                <span
                  key={initials}
                  className="-ml-2 grid h-9 w-9 place-items-center rounded-full border-2 border-white bg-cn-paper-3 text-[11px] font-bold text-cn-accent first:ml-0"
                >
                  {initials}
                </span>
              ))}
            </span>
          </div>
          <span className="grid h-11 place-items-center rounded-cn-sm bg-cn-accent px-4 text-cn-sm font-semibold text-white">
            Join class
          </span>
        </div>
      </article>

      {/* Rewards. */}
      <RewardsTile
        style={{ "--cn-d": 2 }}
        className={`${tileClass()} md:col-span-2 lg:col-span-2`}
      />
    </div>
  );
}

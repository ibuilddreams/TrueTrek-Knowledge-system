"use client";

import Link from "next/link";
import { ArrowRight, Check, GraduationCap, MessagesSquare } from "lucide-react";
import CobaltSectionHead from "@/components/features/home/CobaltSectionHead";
import { TRACKS } from "@/data/joinTeam";
import { useApplyAction } from "./useApplyAction";

// Each track's mark. Held here rather than in `data/joinTeam.js` so that file
// stays importable from anywhere without dragging an icon library with it —
// the rule `lib/courseDeliveryMode.js` follows for the same pairing.
const ICONS = {
  TEACHER: GraduationCap,
  ADVISOR: MessagesSquare,
};

/**
 * "Two ways in." The teacher and the advisor side by side, with what each one
 * is actually asked to produce.
 *
 * **Enquiring is always offered; applying is not.** The enquiry form takes
 * anybody — it writes a row and emails the faculty team, and a signed-in
 * student asking about teaching is a perfectly ordinary thing to do. Applying
 * is the half that depends on who is reading, so `useApplyAction` decides it
 * and this component only renders the answer; see that hook for why.
 */
const PRIMARY_ACTION_CLASS =
  "inline-flex h-[46px] items-center justify-center gap-2 rounded-cn-sm bg-cn-accent px-5 text-cn-sm font-semibold text-white no-underline shadow-cn-1 transition-[background-color,transform] duration-150 ease-cn-out hover:-translate-y-px hover:bg-cn-accent-2";
const SECONDARY_ACTION_CLASS =
  "inline-flex h-[46px] items-center justify-center rounded-cn-sm border border-cn-rule-strong bg-white px-5 text-cn-sm font-semibold text-cn-ink no-underline transition-[border-color,transform] duration-150 ease-cn-out hover:-translate-y-px hover:border-cn-ink";

export default function JoinTracks({ sectionRef, selectedTrack, onChooseTrack }) {
  return (
    <section id="join-tracks" ref={sectionRef} className="cn-section scroll-mt-24">
      <div className="cn-container">
        <CobaltSectionHead
          headingId="join-tracks-heading"
          heading="Two ways in."
          lead="They ask for different evidence, because one builds a course and the other sits alone with a student."
        />

        <div className="grid gap-6 md:grid-cols-2">
          {TRACKS.map((track, index) => (
            <TrackCard
              key={track.id}
              track={track}
              index={index}
              isSelected={selectedTrack === track.id}
              onChooseTrack={onChooseTrack}
            />
          ))}
        </div>
      </div>
    </section>
  );
}

/**
 * One track's card.
 *
 * Its own component rather than markup inside the `.map` above, because
 * `useApplyAction` is a hook, and a hook inside a loop body is a hook called
 * a variable number of times — which React forbids.
 */
function TrackCard({ track, index, isSelected, onChooseTrack }) {
  const Icon = ICONS[track.id];
  const apply = useApplyAction(track.id);

  return (
    <article
      data-cn-reveal
      style={{ "--cn-d": index }}
      className={`cn-reveal grid content-start gap-4 rounded-cn-lg border bg-white p-8 shadow-cn-2 transition-[border-color,box-shadow] duration-150 ease-cn-out ${
        isSelected
          ? "border-cn-accent shadow-cn-3"
          : "border-cn-rule hover:border-cn-rule-strong"
      }`}
    >
      <span className="grid h-12 w-12 place-items-center rounded-cn bg-cn-paper-3 text-cn-accent">
        <Icon className="h-6 w-6" strokeWidth={1.9} />
      </span>

      <div>
        <p className="text-cn-xs font-bold tracking-[0.12em] text-cn-accent uppercase">
          {track.eyebrow}
        </p>
        <h3 className="mt-2 text-cn-xl leading-[1.1] font-extrabold tracking-[-0.025em] text-cn-ink">
          {track.title}
        </h3>
      </div>

      <p className="text-cn-ink-2">{track.blurb}</p>

      <div className="grid gap-3 rounded-cn border border-cn-rule bg-cn-paper-2 p-5">
        <b className="text-cn-sm text-cn-ink">What the application asks for</b>
        <ul className="m-0 grid list-none gap-2 p-0 text-cn-sm text-cn-ink-2">
          {track.requirements.map((item) => (
            <li key={item} className="flex gap-2">
              <Check
                className="mt-0.5 h-4 w-4 flex-none text-cn-accent"
                strokeWidth={2.4}
              />
              <span>{item}</span>
            </li>
          ))}
        </ul>
      </div>

      <div className="mt-1 flex flex-wrap items-center gap-3">
        {/* Offered whenever the enquiry form is on the page — it takes
            anybody, signed in or not. `onChooseTrack` is absent while the
            form is switched off, and a button that scrolled to a section
            which is not rendered would simply do nothing. */}
        {onChooseTrack && (
          <button
            type="button"
            onClick={() => onChooseTrack(track.id)}
            className={PRIMARY_ACTION_CLASS}
          >
            {track.enquireLabel}
            <ArrowRight className="h-4 w-4" />
          </button>
        )}

        {/* Offered only where it leads somewhere this reader can actually go.
            A signed-in student pressing Apply was being silently redirected
            into their own portal, because `/signup` is a guest-only route.
            It takes the primary treatment when it is the card's one control,
            so a card is never left leading with a bordered button. */}
        {apply.kind !== "none" && (
          <Link
            href={apply.href}
            className={onChooseTrack ? SECONDARY_ACTION_CLASS : PRIMARY_ACTION_CLASS}
          >
            {apply.label}
          </Link>
        )}
      </div>

      <p className="text-cn-xs text-cn-muted">{apply.note}</p>
    </article>
  );
}

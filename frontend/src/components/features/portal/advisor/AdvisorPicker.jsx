"use client";

import { Bot, CalendarCheck, MessageSquare, Zap } from "lucide-react";
import { AI_ADVISORS } from "@/data/advisors";
import { getInitials } from "@/components/features/classroom/classSessionUtils";
import PortalCard from "../shell/PortalCard";
import { PortalButton, PortalKicker, PortalPill } from "../shell/PortalUI";

/**
 * Step one: choose who you are talking to.
 *
 * Three things carry the design.
 *
 * **One card shell for both kinds.** An AI and a person are different
 * offers, but a grid where the two are built differently reads as two
 * unfinished screens rather than one considered choice. They share the
 * frame, the avatar size, the type scale and the footer; what differs is
 * the badge, the subline and how many actions sit at the bottom.
 *
 * **The actions are real buttons.** The card used to be one big `<button>`
 * with "Ask a question" and "Book a meeting" painted inside it as spans —
 * they looked like controls, were announced as nothing, and both did the
 * same thing. Now each does what it says, and the card itself is an
 * ordinary container, so a screen reader meets two labelled buttons instead
 * of one block of run-together text.
 *
 * **Every card is the same height.** The footer is pushed down with
 * `mt-auto`, so a person with no headline and a person with three
 * specialities still line up. Ragged card bottoms are the single thing that
 * most makes a roster look unfinished.
 *
 * The AI cards still say "AI" in the badge and the subline, for the reason
 * `data/advisors.js` gives: this audience includes minors.
 */
export default function AdvisorPicker({ advisors = [], onPick, isLoading }) {
  return (
    <div className="grid gap-8">
      <section className="grid gap-3">
        <SectionHead
          label="Answer me now"
          hint="Free · instant"
          tone="blue"
        />
        <CardGrid>
          {AI_ADVISORS.map((advisor) => (
            <AdvisorCard
              key={advisor.id}
              avatar={<Bot className="h-5 w-5" />}
              name={advisor.name}
              badge={<PortalPill tone="blue">AI</PortalPill>}
              subline={advisor.voice === "female" ? "Female voice" : "Male voice"}
              body={advisor.blurb}
              actions={
                <PortalButton
                  size="sm"
                  onClick={() => onPick({ kind: "ai", advisor, intent: "chat" })}
                >
                  <Zap className="h-4 w-4" />
                  Start chatting
                </PortalButton>
              }
            />
          ))}
        </CardGrid>
      </section>

      <section className="grid gap-3">
        <SectionHead label="Talk to a person" hint="Replies in their own time" />

        {isLoading ? (
          <PortalCard className="p-6">
            <p className="text-sm text-cn-p-ink-2">Loading advisors…</p>
          </PortalCard>
        ) : advisors.length === 0 ? (
          <PortalCard className="p-6">
            <PortalKicker>No human advisors yet</PortalKicker>
            <p className="mt-2 text-sm text-cn-p-ink-2">
              Nobody has been set up as an advisor on the academy yet. The AI
              advisors above can still help in the meantime.
            </p>
          </PortalCard>
        ) : (
          <CardGrid>
            {advisors.map((advisor) => (
              <AdvisorCard
                key={advisor.id}
                avatar={
                  advisor.avatar ? (
                    <img
                      src={advisor.avatar}
                      alt=""
                      aria-hidden="true"
                      className="h-full w-full rounded-cn-p-sm object-cover"
                    />
                  ) : (
                    // Initials, not a generic person glyph: a roster of
                    // identical silhouettes looks like missing data.
                    <span className="text-sm font-bold">
                      {getInitials(advisor.name)}
                    </span>
                  )
                }
                avatarTone={advisor.avatar ? "bare" : "neutral"}
                name={advisor.name}
                // Only the exception is badged. Nearly every advisor takes
                // meetings, so a "Bookable" chip on all of them is decoration
                // a reader learns to skip; the one who cannot is the fact
                // worth carrying, and the Book button beside it is disabled
                // to match.
                badge={
                  advisor.accepts_meetings ? null : (
                    <PortalPill tone="neutral">Questions only</PortalPill>
                  )
                }
                subline={advisor.headline || "Advisor"}
                tags={specialities(advisor)}
                actions={
                  <>
                    <PortalButton
                      size="sm"
                      onClick={() => onPick({ kind: "human", advisor, intent: "ask" })}
                    >
                      <MessageSquare className="h-4 w-4" />
                      Ask a question
                    </PortalButton>
                    <PortalButton
                      size="sm"
                      variant="sec"
                      disabled={!advisor.accepts_meetings}
                      title={
                        advisor.accepts_meetings
                          ? undefined
                          : `${advisor.name} has not opened any times yet`
                      }
                      onClick={() => onPick({ kind: "human", advisor, intent: "book" })}
                    >
                      <CalendarCheck className="h-4 w-4" />
                      Book
                    </PortalButton>
                  </>
                }
              />
            ))}
          </CardGrid>
        )}
      </section>
    </div>
  );
}

/**
 * The specialities worth printing: the ones the headline has not already
 * said.
 *
 * An instructor profile's headline is frequently built from the same
 * pathways as its skills ("Teaches The Entrepreneur Pathway and The Coaching
 * Pathway", skills: the very same), so showing both put the identical phrase
 * on screen twice in two type styles. Filtering leaves the chips carrying
 * only what is new.
 */
function specialities(advisor) {
  const headline = (advisor.headline || "").toLowerCase();
  return (advisor.skills || []).filter(
    (skill) => !headline.includes(String(skill).toLowerCase()),
  );
}

function SectionHead({ label, hint, tone = "neutral" }) {
  return (
    <div className="flex flex-wrap items-center justify-between gap-2">
      <h2 className="text-xs font-bold tracking-[0.1em] text-cn-p-muted uppercase">
        {label}
      </h2>
      {hint && <PortalPill tone={tone}>{hint}</PortalPill>}
    </div>
  );
}

/**
 * `items-stretch` plus `h-full` on the card is what keeps a row level; three
 * columns only above 1536px, because the card needs room for two buttons
 * side by side before it is worth narrowing.
 */
function CardGrid({ children }) {
  return (
    <div className="grid items-stretch gap-4 sm:grid-cols-2 2xl:grid-cols-3">
      {children}
    </div>
  );
}

const AVATAR_TONES = {
  blue: "bg-cn-p-soft text-cn-p-soft-ink",
  neutral: "bg-cn-p-neutral-bg text-cn-p-ink-2",
  bare: "bg-transparent",
};

function AdvisorCard({
  avatar,
  avatarTone = "blue",
  name,
  badge,
  subline,
  body,
  tags = [],
  actions,
}) {
  return (
    <article className="flex h-full flex-col gap-4 rounded-cn-p border border-cn-p-line bg-cn-p-card p-5 transition-colors duration-150 hover:border-cn-p-line-2">
      <div className="flex items-start gap-3.5">
        <span
          className={`grid h-11 w-11 flex-none place-items-center overflow-hidden rounded-cn-p-sm ${
            AVATAR_TONES[avatarTone] ?? AVATAR_TONES.blue
          }`}
        >
          {avatar}
        </span>

        <div className="min-w-0 flex-1">
          <div className="flex items-center gap-2">
            <h3 className="min-w-0 truncate text-[15px] font-bold text-cn-p-ink">
              {name}
            </h3>
            {badge}
          </div>
          <p className="mt-0.5 truncate text-[13px] text-cn-p-ink-2">{subline}</p>
        </div>
      </div>

      {body && <p className="text-sm leading-relaxed text-cn-p-ink-2">{body}</p>}

      {tags.length > 0 && (
        <ul className="flex flex-wrap gap-1.5">
          {tags.slice(0, 3).map((tag) => (
            <li
              key={tag}
              className="rounded-full bg-cn-p-page px-2.5 py-1 text-[11px] font-semibold text-cn-p-ink-2"
            >
              {tag}
            </li>
          ))}
        </ul>
      )}

      <div className="mt-auto flex flex-wrap gap-2 pt-1">{actions}</div>
    </article>
  );
}

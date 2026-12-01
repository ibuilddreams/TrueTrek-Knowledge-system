"use client";

import { PortalKicker, PortalPill } from "../shell/PortalUI";

// The hand-authored drill (`daily_drill.DrillQuestion`), in the same card the
// AI one uses — one scale, one option button, one closing callout, so a
// student who gets a legacy drill on Tuesday and an AI one on Wednesday is
// not handed two designs.
//
// The dark scenario panel this card used to open with is gone, for the reason
// `AIQuestionDrillCard` states: the design puts the case to the reader as
// plain prose, and inverting it made the thing being thought about look like
// a decorative banner. The "Recruit & NIL Integrity" heading, the "Dilemma
// case" badge and the "Governance Scenario" label went with it — all three
// were typed into the component, and no field behind them is sent (the same
// rule `DrillTab` follows about the mock's invented figures).
//
// Scoring is what genuinely differs from the AI drill and is kept: a legacy
// option is marked out of 100 rather than right or wrong, so a score short of
// a perfect one is the warn tone rather than the bad one, and `impact` and
// `rationale` are shown under the option that earned it. The server only ever
// sends those three fields for the option the student actually picked (see
// `DrillQuestionSerializer.get_options`), which is what `isRevealed` reads.
export default function LegacyQuestionDrillCard({ data, onSubmit, isSubmitting }) {
  const question = data.question;
  const attempted = data.attempted;
  const isPerfectScore = data.score_awarded === 100;

  return (
    <div className="flex flex-col gap-[18px] rounded-cn-p border border-cn-p-line bg-cn-p-card p-8">
      <div className="flex flex-wrap items-center gap-2">
        <PortalPill tone="blue">Situational drill</PortalPill>
        <span className="text-sm text-cn-p-muted">
          {attempted ? "Completed today" : "Today's exercise"}
        </span>
      </div>

      <h3 className="text-[22px] leading-[1.4] font-bold text-cn-p-ink">
        {question.scenario}
      </h3>

      {question.guidelines && (
        <p className="text-sm text-cn-p-ink-2">
          <b className="font-semibold text-cn-p-ink">Guidelines:</b> {question.guidelines}
        </p>
      )}

      <PortalKicker>Select your action</PortalKicker>

      <div className="flex flex-col gap-2.5">
        {question.options.map((option) => {
          const isRevealed = option.score !== undefined;
          const isChosen = attempted && isRevealed;
          const isPerfect = isChosen && option.score === 100;

          return (
            <button
              key={option.id}
              type="button"
              aria-pressed={isChosen}
              disabled={attempted || isSubmitting}
              onClick={() => onSubmit(option.key)}
              className={`flex w-full items-start gap-3.5 rounded-xl border-[1.5px] p-4 text-left transition-[border-color,background-color] duration-150 disabled:cursor-default ${
                isChosen
                  ? isPerfect
                    ? "border-cn-p-ok bg-cn-p-ok-bg"
                    : "border-cn-p-warn bg-cn-p-warn-bg"
                  : "border-cn-p-line bg-cn-p-card enabled:hover:border-cn-p-accent-soft"
              }`}
            >
              <span
                className={`grid h-[30px] w-[30px] flex-none place-items-center rounded-lg font-bold ${
                  isChosen
                    ? isPerfect
                      ? "bg-cn-p-ok text-white"
                      : "bg-cn-p-warn text-white"
                    : "bg-cn-p-neutral-bg text-cn-p-ink"
                }`}
              >
                {option.key}
              </span>

              <span className="flex-1 pt-1">
                <span className="block text-sm leading-relaxed font-medium text-cn-p-ink">
                  {option.text}
                </span>

                {isChosen && (
                  <span className="mt-2.5 block border-t border-dotted border-cn-p-line pt-2.5 text-[13px] leading-relaxed">
                    <b
                      className={`block font-bold ${isPerfect ? "text-cn-p-ok" : "text-cn-p-warn"}`}
                    >
                      Score {option.score}/100 — {isPerfect ? "strong move" : "diluted result"}
                    </b>
                    {option.impact && (
                      <span className="mt-1 block text-cn-p-ink-2">{option.impact}</span>
                    )}
                    {option.rationale && (
                      <span className="mt-1 block text-cn-p-ink-2">
                        <b className="font-semibold text-cn-p-ink">Rationale:</b>{" "}
                        {option.rationale}
                      </span>
                    )}
                  </span>
                )}
              </span>
            </button>
          );
        })}
      </div>

      {/* The AI card's `.callout`, with this drill's own verdict: a mark out
          of 100 and whatever it paid, rather than a right/wrong answer. */}
      {attempted && (
        <div
          className={`rounded-xl px-[18px] py-4 text-sm leading-relaxed font-medium ${
            isPerfectScore ? "bg-cn-p-ok-bg text-cn-p-ok" : "bg-cn-p-soft text-cn-p-soft-ink"
          }`}
        >
          <b className="font-bold">
            {isPerfectScore ? "Perfect score." : `You scored ${data.score_awarded ?? 0}/100.`}
            {data.xp_earned > 0 ? ` +${data.xp_earned} reward points.` : ""}
          </b>{" "}
          Your scorecard has been updated — a new drill arrives tomorrow.
        </div>
      )}

      {!attempted && (
        <span className="text-sm text-cn-p-muted">
          {isSubmitting
            ? "Submitting your answer..."
            : "Drill tracking updates automatically on your scorecard."}
        </span>
      )}
    </div>
  );
}

"use client";

import CobaltSectionHead from "@/components/features/home/CobaltSectionHead";
import { PROCESS_STEPS } from "@/data/joinTeam";

// "From a note to a classroom." The same four-marker timeline the For schools
// page draws, and for the same reason: the rule behind the markers is hidden
// once the steps wrap, where a line between rows would join two steps that do
// not follow each other.
//
// It describes the wait as well as the work. An application here is read by a
// person, and a page that implied otherwise would set somebody up to wonder
// whether theirs was lost.
export default function JoinProcess() {
  return (
    <section id="join-process" className="cn-section">
      <div className="cn-container">
        <CobaltSectionHead
          headingId="join-process-heading"
          heading="From a note to a classroom."
          lead="Four steps, and you can stop after the first one if the answer is no."
        />

        <ol className="relative m-0 grid list-none grid-cols-1 gap-6 p-0 sm:grid-cols-2 lg:grid-cols-4">
          <span
            aria-hidden="true"
            className="absolute top-6 right-6 left-6 hidden h-0.5 bg-cn-rule-strong lg:block"
          />
          {PROCESS_STEPS.map((step, index) => (
            <li
              key={step.title}
              data-cn-reveal
              style={{ "--cn-d": index }}
              className="cn-reveal relative grid content-start gap-3"
            >
              {/* The ring is paper, not a border, so the rule behind the
                  markers is masked rather than crossing them. */}
              <span className="mb-3 grid h-12 w-12 place-items-center rounded-full bg-cn-accent font-extrabold text-white shadow-[0_0_0_6px_var(--color-cn-paper),0_6px_16px_-6px_rgba(36,80,230,0.6)]">
                {String(index + 1).padStart(2, "0")}
              </span>
              <h3 className="text-cn-lg leading-[1.2] font-bold tracking-[-0.015em] text-cn-ink">
                {step.title}
              </h3>
              <p className="text-cn-sm text-cn-ink-2">{step.body}</p>
            </li>
          ))}
        </ol>
      </div>
    </section>
  );
}

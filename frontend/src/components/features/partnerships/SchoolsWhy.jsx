"use client";

import { CalendarCheck, GraduationCap, LifeBuoy, ScrollText } from "lucide-react";
import CobaltSectionHead from "@/components/features/home/CobaltSectionHead";

// "Why schools license this." The reasons a school signs up, ahead of the
// detail of what a licence contains — somebody arriving here is deciding
// whether this is worth a meeting, not yet which level to buy.
//
// **Copy note:** Oumar is writing the final wording for this section. What is
// here is written to be replaced: every claim below is one the product can
// actually stand behind today, so the page is honest in the meantime rather
// than empty, and each card is a single `title` + `body` pair so swapping the
// words is an edit to this array and nothing else.
//
// Two rules held while writing it, and worth holding when it is rewritten.
// **No statistics** — no percentages, no "schools see X" — because nothing
// here has a study behind it and a number with no source is the fastest way
// to lose a district's trust. And **no outcome promises**: this says what the
// programme teaches and what the staff tools do, never what a student's
// results will be.
const REASONS = [
  {
    icon: GraduationCap,
    title: "The course nobody else is teaching",
    body: "Recruiting, NIL, money, brand, transition out of sport, and the life skills that sit underneath all of it. It is a full curriculum with assignments, graded work and exams — not an assembly, a one-off workshop or a slide deck.",
  },
  {
    icon: LifeBuoy,
    title: "Your counselors see it coming",
    body: "Progress, engagement and overdue work roll up per student, so a counselor finds the student who has stopped showing up in week three rather than at the end of term.",
  },
  {
    icon: ScrollText,
    title: "Compliance you can file",
    body: "NIL contract templates, booster gift policy covenants and an eligibility checklist by season — the paperwork an athletic department is already being asked for, in one place.",
  },
  {
    icon: CalendarCheck,
    title: "Running inside a term, not a year",
    body: "A briefing, your colors and insignia, counselors and teachers added, and a cohort bulk-enrolled from a spreadsheet. No install, no IT project, and nothing for your staff to build.",
  },
];

export default function SchoolsWhy() {
  return (
    <section id="schools-why" className="cn-section">
      <div className="cn-container">
        <CobaltSectionHead
          headingId="schools-why-heading"
          heading="Why schools license this."
          lead="Your students are already making decisions about money, brand and recruiting. This is where they learn how."
        />

        <div className="grid gap-6 sm:grid-cols-2 lg:grid-cols-4">
          {REASONS.map((reason, index) => (
            <article
              key={reason.title}
              data-cn-reveal
              style={{ "--cn-d": index }}
              className="cn-reveal grid content-start gap-3 rounded-cn-lg border border-cn-rule bg-white p-6 shadow-cn-1 transition-[transform,border-color,box-shadow] duration-200 ease-cn-out hover:-translate-y-1 hover:border-cn-rule-strong hover:shadow-cn-3"
            >
              <span className="grid h-11 w-11 place-items-center rounded-cn bg-cn-paper-3 text-cn-accent">
                <reason.icon className="h-5 w-5" strokeWidth={2.2} />
              </span>
              <h3 className="text-cn-lg leading-[1.2] font-bold tracking-[-0.015em] text-cn-ink">
                {reason.title}
              </h3>
              <p className="leading-relaxed text-cn-ink-2">{reason.body}</p>
            </article>
          ))}
        </div>
      </div>
    </section>
  );
}

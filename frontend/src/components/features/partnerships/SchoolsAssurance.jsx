"use client";

import Link from "next/link";
import { ArrowRight, Check, Lock, ShieldCheck } from "lucide-react";
import CobaltSectionHead from "@/components/features/home/CobaltSectionHead";
import { ROUTES } from "@/constants/routes";

// "Data you can account for. Results you can stand behind."
//
// The two questions a school asks before anything else, and the two this page
// never answered: what happens to our students' data, and how do we know a
// grade from your portal means anything.
//
// **Every line is something the product actually does.** The privacy column
// describes how this codebase serves student work — per-viewer permission
// checks rather than public media URLs, guardian consent for anybody under
// age, a roster the school can have removed — and the integrity column
// describes the exam rules as they are implemented: a limited number of
// attempts per cycle, a different paper each time, revision required before
// another cycle opens, a final exam that only unlocks once the course is
// finished, and optional proctoring with consent on both sides. Nothing here
// is a certification we do not hold, and there are deliberately no
// statistics: a number nobody can produce a source for is worse than no
// number at all.
const PRIVACY_POINTS = [
  "Student records are handled within FERPA and COPPA, and a licensed school's roster stays the school's.",
  "Student work, recordings and exam footage are served behind a permission check for each viewer — never a public link that can be forwarded.",
  "Anybody under age joins with a parent or guardian on the account, and a supervised exam can be set to require that guardian's consent before anything is recorded.",
  "We do not sell student data or share it with advertisers, and a school can ask for a student's record to be removed.",
];

const INTEGRITY_POINTS = [
  "Three attempts per cycle. Run out without passing and the next set only opens after the student has been back through the module — the lesson video again, and the recap of every lesson with its cheat sheet.",
  "No two attempts are the same paper: questions are re-drawn and re-ordered each time, so a student cannot memorize one set of answers and repeat it.",
  "The final exam is sampled from across the course's own quizzes and opens only once every module is genuinely finished — lessons completed, quizzes passed, assignments graded.",
  "Exams can be supervised: the screen recorded for review, copy, paste and printing blocked, screenshot attempts logged, and repeated breaches reported to the student's teacher and guardians.",
];

function PointList({ points }) {
  return (
    <ul className="m-0 grid list-none gap-3 p-0">
      {points.map((point) => (
        <li key={point} className="flex items-start gap-2.5 text-cn-ink-2">
          <Check
            aria-hidden="true"
            className="mt-1 h-4 w-4 flex-none text-cn-accent"
            strokeWidth={2.4}
          />
          <span className="leading-relaxed">{point}</span>
        </li>
      ))}
    </ul>
  );
}

export default function SchoolsAssurance() {
  return (
    <section id="schools-assurance" className="cn-section">
      <div className="cn-container">
        <CobaltSectionHead
          headingId="schools-assurance-heading"
          heading="Data you can account for. Results you can stand behind."
          lead="The two questions your board will ask: what happens to our students' data, and what a pass from this portal actually means."
        />

        <div className="grid gap-6 md:grid-cols-2">
          <article
            data-cn-reveal
            className="cn-reveal grid content-start gap-4 rounded-cn-lg border border-cn-rule bg-white p-6 shadow-cn-1 sm:p-8"
          >
            <span className="grid h-11 w-11 place-items-center rounded-cn bg-cn-paper-3 text-cn-accent">
              <Lock className="h-5 w-5" strokeWidth={2.2} />
            </span>
            <h3 className="text-cn-xl leading-[1.2] font-bold tracking-[-0.02em] text-cn-ink">
              Data is protected for privacy rights
            </h3>
            <PointList points={PRIVACY_POINTS} />
            <Link
              href={ROUTES.PRIVACY}
              className="inline-flex items-center gap-1.5 text-cn-sm font-semibold text-cn-accent no-underline hover:underline"
            >
              Read the privacy policy
              <ArrowRight aria-hidden="true" className="h-4 w-4" />
            </Link>
          </article>

          <article
            data-cn-reveal
            style={{ "--cn-d": 1 }}
            className="cn-reveal grid content-start gap-4 rounded-cn-lg border border-cn-rule bg-white p-6 shadow-cn-1 sm:p-8"
          >
            <span className="grid h-11 w-11 place-items-center rounded-cn bg-cn-paper-3 text-cn-accent">
              <ShieldCheck className="h-5 w-5" strokeWidth={2.2} />
            </span>
            <h3 className="text-cn-xl leading-[1.2] font-bold tracking-[-0.02em] text-cn-ink">
              A student can&apos;t just pass a test
            </h3>
            <PointList points={INTEGRITY_POINTS} />
          </article>
        </div>
      </div>
    </section>
  );
}

"use client";

import Link from "next/link";
import {
  ArrowRight,
  Compass,
  GraduationCap,
  LogIn,
  Target,
  UserPlus,
} from "lucide-react";
import { GET_STARTED_STEPS } from "@/constants/faq";
import { ROUTES } from "@/constants/routes";
import ContactAdvisorEntry from "./ContactAdvisorEntry";

// `GET_STARTED_STEPS` carries an icon *name* rather than a component, so the
// constants file stays free of framework imports. This is where the two meet;
// a step naming an icon that isn't here renders without one rather than
// crashing the page.
const STEP_ICONS = {
  UserPlus,
  Target,
  Compass,
  GraduationCap,
};

// "How to get started": the four steps between landing here and a first
// lesson, with the two things a reader does next held beside them.
//
// The steps carry no card of their own — a light outline icon in the margin,
// the step number in accent beside its title, and the copy under it, with
// whitespace rather than a border doing the separating. The rail beside them
// is sticky on a wide screen and sits under the steps on a narrow one, which
// is why the steps are a single column rather than the four-across timeline
// `SchoolsTimeline` uses: a reader works down this list, and the two actions
// have to stay in reach while they do.
export default function GetStartedSteps() {
  // `scroll-mt` clears the sticky navbar for the hero's jump link, the same
  // clearance the home page's anchored sections use.
  return (
    <section id="faq-get-started" className="cn-section scroll-mt-24">
      <div className="cn-container">
        <div className="grid gap-12 lg:grid-cols-[minmax(0,8fr)_minmax(0,4fr)] lg:items-start lg:gap-16">
          <div>
            <h2
              id="faq-get-started-heading"
              data-cn-reveal
              className="cn-reveal mb-12 text-cn-2xl leading-[1.04] font-extrabold tracking-[-0.035em] text-cn-ink"
            >
              How to join Cool Nerdz:
            </h2>

            <ol className="m-0 grid list-none grid-cols-1 gap-12 p-0">
              {GET_STARTED_STEPS.map((step, index) => {
                const Icon = STEP_ICONS[step.icon];
                return (
                  <li
                    key={step.id}
                    id={`faq-get-started-step-${step.id}`}
                    data-cn-reveal
                    style={{ "--cn-d": index }}
                    className="cn-reveal grid grid-cols-[auto_minmax(0,1fr)] gap-x-5 gap-y-3"
                  >
                    {/* A thin outline glyph in the margin, not a filled tile:
                        it marks the step without competing with the heading
                        beside it. */}
                    <span
                      aria-hidden="true"
                      className="flex h-8 w-8 flex-none items-center justify-center text-cn-accent-soft"
                    >
                      {Icon ? (
                        <Icon className="h-8 w-8" strokeWidth={1.25} />
                      ) : null}
                    </span>

                    <h3 className="self-center text-cn-xl leading-[1.2] font-bold tracking-[-0.02em] text-cn-accent">
                      Step {index + 1}. {step.title}
                    </h3>

                    <div className="col-span-2 grid gap-3 sm:col-span-1 sm:col-start-2">
                      <p className="max-w-[62ch] text-cn-ink-2">{step.body}</p>
                      {step.link && (
                        <Link
                          href={step.link.href}
                          className="inline-flex w-fit items-center gap-2 text-cn-sm font-semibold tracking-[0.06em] text-cn-accent uppercase no-underline transition-colors duration-150 ease-cn-out hover:text-cn-accent-3"
                        >
                          {step.link.label}
                          <ArrowRight aria-hidden="true" className="h-4 w-4" />
                        </Link>
                      )}
                    </div>
                  </li>
                );
              })}
            </ol>
          </div>

          <aside
            data-cn-reveal
            className="cn-reveal grid gap-8 lg:sticky lg:top-24"
          >
            {/* The two notes pinned beside the steps, the way the reference
                page pins its own: each sits on a sheet of paper tilted a
                degree or two behind it, which straightens when the pointer is
                over the card. The card itself never tilts — rotating type is
                the part that reads as a mistake rather than as a note. */}
            <div className="group relative isolate">
              <span
                aria-hidden="true"
                className="absolute -inset-1.5 -rotate-[2.5deg] rounded-cn-lg bg-white shadow-cn-2 transition-transform duration-300 ease-cn-out group-hover:-rotate-[1deg]"
              />
              <div className="relative grid gap-3 rounded-cn-lg bg-cn-accent p-6 shadow-cn-3">
                <h3 className="text-cn-xl leading-[1.12] font-extrabold tracking-[-0.02em] text-cn-on-ink">
                  Ready to start?
                </h3>
                <p className="text-cn-sm text-cn-on-ink-2">
                  Create your account and you'll be on the first step in under
                  a minute.
                </p>
                <Link
                  id="btn-faq-get-started-signup"
                  href={ROUTES.SIGNUP}
                  className="mt-1 inline-flex h-[50px] items-center justify-center gap-2 rounded-cn-sm bg-white px-6 text-cn-base font-semibold text-cn-accent-3 no-underline transition-transform duration-150 ease-cn-out hover:-translate-y-px"
                >
                  Get started
                  <ArrowRight aria-hidden="true" className="h-4 w-4" />
                </Link>
                <Link
                  id="btn-faq-get-started-login"
                  href={ROUTES.LOGIN}
                  className="inline-flex h-[50px] items-center justify-center gap-2 rounded-cn-sm border border-white/30 bg-white/12 px-6 text-cn-base font-semibold text-white no-underline transition-colors duration-150 ease-cn-out hover:bg-white/20"
                >
                  <LogIn aria-hidden="true" className="h-4 w-4" />
                  I already have an account
                </Link>
              </div>
            </div>

            <div className="group relative isolate">
              <span
                aria-hidden="true"
                className="absolute -inset-1.5 rotate-[2.5deg] rounded-cn-lg bg-white shadow-cn-2 transition-transform duration-300 ease-cn-out group-hover:rotate-[1deg]"
              />
              <div className="relative grid gap-3 rounded-cn-lg bg-cn-paper-3 p-6 shadow-cn-2">
                <h3 className="text-cn-xl leading-[1.12] font-extrabold tracking-[-0.02em] text-cn-accent-3">
                  Need help?
                </h3>
                <p className="text-cn-sm text-cn-ink-2">
                  Read the questions below, or send the team a question and get
                  a reply in your portal within 24 hours.
                </p>
                {/* `ContactAdvisorEntry` renders nothing for a signed-in
                    teacher or admin — advisor contact is student-facing — so
                    the anchor beneath it is what keeps this note useful for
                    them. */}
                <ContactAdvisorEntry
                  id="btn-faq-get-started-ask-advisor"
                  icon={ArrowRight}
                  className="mt-1 inline-flex h-[50px] items-center justify-center gap-2 rounded-cn-sm bg-white px-6 text-cn-base font-semibold text-cn-accent-3 shadow-cn-1 transition-transform duration-150 ease-cn-out hover:-translate-y-px"
                />
                <a
                  id="link-faq-get-started-questions"
                  href="#faq-categories"
                  className="inline-flex w-fit items-center gap-2 text-cn-sm font-semibold tracking-[0.06em] text-cn-accent uppercase no-underline transition-colors duration-150 ease-cn-out hover:text-cn-accent-3"
                >
                  Jump to the questions
                  <ArrowRight aria-hidden="true" className="h-4 w-4" />
                </a>
              </div>
            </div>
          </aside>
        </div>
      </div>
    </section>
  );
}

"use client";

import Link from "next/link";
// `Link2` rather than a LinkedIn glyph: lucide-react dropped every brand
// icon at v1, so there is no mark to use and a hand-rolled SVG of
// somebody's logo is not one to add.
import { ArrowRight, Check, Globe, Link2, Users } from "lucide-react";
import { FACULTY_BRAND } from "@/data/joinTeam";
import { useApplyAction } from "./useApplyAction";

// The hero's primary control is rendered as either an anchor or a button
// depending on where it leads (see the docstring), so its styling is written
// once here rather than twice in the branch.
const PRIMARY_CTA_CLASS =
  "inline-flex h-[50px] items-center justify-center gap-2 rounded-cn-sm bg-cn-accent px-6 text-cn-base font-semibold text-white no-underline shadow-cn-1 transition-[background-color,transform] duration-150 ease-cn-out hover:-translate-y-px hover:bg-cn-accent-2";

const CHECKS = [
  "Teachers and advisors",
  "No teaching qualification needed",
  "Read by a person, not a filter",
];

/**
 * The top of `/join-our-team`: who the page is for, and the one action.
 *
 * The right-hand side is a **mock of a faculty card rather than a
 * photograph**, which is a deliberate choice twice over. It shows the thing
 * the form below actually asks for — a profile with its links attached — so
 * somebody understands the ask before they scroll to it. And a stock
 * photograph of a smiling teacher beside the words "our faculty" is an
 * identity claim about people who do not work here, which is the same rule
 * `backend/.../_assets/advisor_images` is governed by.
 *
 * **"Teach today" is the one action, and where it goes depends on who is
 * reading** — decided by `useApplyAction`, not here, because `/signup` is a
 * guest-only route and this page already learned that lesson on its track
 * cards. A visitor gets the teacher application itself, with the account it
 * creates spelled out underneath and the enquiry form still offered beside
 * it as the lighter way in. Anybody already signed in cannot start that
 * application at all — a role is fixed on an account at creation — so for
 * them the same button scrolls to the enquiry form, which is open to
 * everyone. The button is therefore an `<a>` in the first case and a
 * `<button>` in the second: a real destination has to be middle-clickable
 * and keyboard-openable, and a scroll must not pretend to be a link.
 *
 * `onEnquire` is that scroll. It was called `onApply` while the hero's
 * primary button was "Tell us about you" and the two meant the same thing;
 * they no longer do, and a prop named after the action it is not would be
 * the next person's mistake to make.
 */
export default function JoinHero({ onEnquire, onSeeRoles }) {
  // The teacher track: this hero is the page's own call to action, and the
  // advisor route is one scroll below in `JoinTracks`, which asks the same
  // hook for its own answer.
  const apply = useApplyAction("TEACHER");
  return (
    <header className="relative isolate overflow-hidden py-16">
      <div
        aria-hidden="true"
        className="pointer-events-none absolute inset-0 -z-10 bg-[radial-gradient(ellipse_55%_70%_at_75%_35%,var(--color-cn-paper-3),rgba(234,239,253,0)_70%)]"
      />

      <div className="cn-container grid items-center gap-10 lg:grid-cols-2 lg:gap-16">
        <div>
          <span className="cn-enter inline-flex h-[34px] items-center gap-2 rounded-full border border-cn-rule bg-white pr-3 pl-1 text-cn-sm font-medium text-cn-ink-2 shadow-cn-1">
            <b className="inline-grid h-[26px] place-items-center rounded-full bg-cn-accent px-2 text-cn-xs font-bold text-white">
              Join our team
            </b>
            {FACULTY_BRAND}
          </span>

          <h1 className="cn-enter mt-6 max-w-[15ch] text-cn-display-s font-extrabold tracking-[-0.035em] text-cn-ink">
            Teach the things school leaves out.
          </h1>

          <p
            className="cn-enter mt-6 max-w-[42ch] text-cn-lg leading-[1.55] text-cn-ink-2"
            style={{ "--cn-delay": "90ms" }}
          >
            The {FACULTY_BRAND} are the people behind the curriculum — course
            builders and one-to-one advisors who teach money, contracts,
            recruiting, business and life after sport. Tell us what you teach
            and where you already publish.
          </p>

          <div
            className="cn-enter mt-10 flex flex-wrap gap-3"
            style={{ "--cn-delay": "180ms" }}
          >
            {apply.kind === "none" ? (
              // Nothing to apply for, so the button is the gentler route in —
              // and where the enquiry form is switched off there is no route
              // at all, which is a control not worth rendering. The sentence
              // explaining their situation is on the track card below.
              onEnquire && (
                <button
                  type="button"
                  onClick={onEnquire}
                  className={PRIMARY_CTA_CLASS}
                >
                  Teach today
                  <ArrowRight className="h-[18px] w-[18px]" />
                </button>
              )
            ) : (
              <Link href={apply.href} className={PRIMARY_CTA_CLASS}>
                Teach today
                <ArrowRight className="h-[18px] w-[18px]" />
              </Link>
            )}
            <button
              type="button"
              onClick={onSeeRoles}
              className="inline-flex h-[50px] items-center justify-center rounded-cn-sm border border-cn-rule-strong bg-white px-6 text-cn-base font-semibold text-cn-ink shadow-cn-1 transition-[border-color,transform] duration-150 ease-cn-out hover:-translate-y-px hover:border-cn-ink"
            >
              Teacher or advisor?
            </button>
          </div>

          {/* Shown only where the button really does open an application and
              create an account — the one case the warning is about. For a
              signed-in reader the button already scrolls to the enquiry form
              and `useApplyAction`'s note for them belongs on the track card
              that explains their situation, not under a heading that would
              then contradict it. The enquiry form stays one click away here,
              because "send a note, no account" is this page's gentlest route
              in and losing it from the hero would bury it. */}
          {apply.kind === "signup" && (
            <div
              className="cn-enter mt-4 flex flex-wrap items-center gap-x-3 gap-y-2"
              style={{ "--cn-delay": "225ms" }}
            >
              <p className="text-cn-sm text-cn-muted">{apply.note}</p>
              {onEnquire && (
                <button
                  type="button"
                  onClick={onEnquire}
                  className="text-cn-sm font-semibold text-cn-accent underline underline-offset-4 transition-colors duration-150 ease-cn-out hover:text-cn-accent-2"
                >
                  Tell us about you instead
                </button>
              )}
            </div>
          )}

          <ul
            className="cn-enter mt-10 flex list-none flex-wrap gap-x-6 gap-y-2 p-0 text-cn-sm text-cn-ink-2"
            style={{ "--cn-delay": "270ms" }}
          >
            {CHECKS.map((item) => (
              <li key={item} className="flex items-center gap-1.5">
                <Check className="h-4 w-4 text-cn-accent" strokeWidth={2.4} />
                {item}
              </li>
            ))}
          </ul>
        </div>

        <div
          className="cn-enter relative py-6 pr-6 max-lg:hidden"
          style={{ "--cn-delay": "180ms", "--cn-dur": "1.1s" }}
          aria-hidden="true"
        >
          {/* An illustration of the form's own output, not a person: see the
              component docstring. Hidden from assistive technology, because
              everything it says is said in words above. */}
          <div className="rounded-cn-lg border border-cn-rule bg-white p-7 shadow-cn-3">
            <div className="flex items-center gap-4">
              <span className="grid h-14 w-14 flex-none place-items-center rounded-cn bg-cn-paper-3 text-cn-lg font-extrabold text-cn-accent">
                CN
              </span>
              <span className="grid gap-1.5">
                <i className="block h-3 w-[160px] rounded-full bg-cn-paper-4" />
                <i className="block h-2.5 w-[110px] rounded-full bg-cn-paper-2" />
              </span>
              <span className="ml-auto inline-flex h-7 items-center rounded-full bg-cn-ok-bg px-3 text-cn-xs font-bold text-cn-ok">
                Approved
              </span>
            </div>

            <div className="mt-6 grid gap-2">
              {[
                { Icon: Link2, label: "linkedin.com/in/your-profile" },
                { Icon: Globe, label: "your-site.com" },
                { Icon: Users, label: "3 courses · 412 learners" },
              ].map(({ Icon, label }) => (
                <span
                  key={label}
                  className="flex items-center gap-3 rounded-cn-sm border border-cn-rule bg-cn-paper-2 px-4 py-3 text-cn-sm text-cn-ink-2"
                >
                  <Icon className="h-4 w-4 flex-none text-cn-accent" />
                  {label}
                </span>
              ))}
            </div>

            <div className="mt-6 grid gap-2 border-t border-cn-rule pt-5">
              <b className="text-cn-sm text-cn-ink">What they said</b>
              <p className="text-cn-sm leading-[1.6] text-cn-muted">
                “I've coached contract negotiation for eleven years and I'd
                like to build the course I wish my athletes had had.”
              </p>
            </div>
          </div>

          <div className="cn-float absolute top-[4%] -left-[6%] flex items-center gap-3 rounded-cn border border-cn-rule bg-white px-4 py-3 text-cn-sm whitespace-nowrap shadow-cn-2">
            <span className="grid h-9 w-9 flex-none place-items-center rounded-[10px] bg-cn-paper-3 text-cn-accent">
              <Link2 className="h-[18px] w-[18px]" />
            </span>
            <span>
              <b className="block text-cn-sm">Link your profiles</b>
              <span className="text-cn-xs text-cn-muted">
                We read them before we reply
              </span>
            </span>
          </div>
        </div>
      </div>
    </header>
  );
}

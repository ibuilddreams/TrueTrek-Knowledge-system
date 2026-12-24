"use client";

// `Link2` rather than a LinkedIn glyph: lucide-react dropped every brand
// icon at v1, so there is no mark to use and a hand-rolled SVG of
// somebody's logo is not one to add.
import { ArrowRight, Check, Globe, Link2, Users } from "lucide-react";
import { FACULTY_BRAND } from "@/data/joinTeam";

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
 */
export default function JoinHero({ onApply, onSeeRoles }) {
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
            <button
              type="button"
              onClick={onApply}
              className="inline-flex h-[50px] items-center justify-center gap-2 rounded-cn-sm bg-cn-accent px-6 text-cn-base font-semibold text-white shadow-cn-1 transition-[background-color,transform] duration-150 ease-cn-out hover:-translate-y-px hover:bg-cn-accent-2"
            >
              Tell us about you
              <ArrowRight className="h-[18px] w-[18px]" />
            </button>
            <button
              type="button"
              onClick={onSeeRoles}
              className="inline-flex h-[50px] items-center justify-center rounded-cn-sm border border-cn-rule-strong bg-white px-6 text-cn-base font-semibold text-cn-ink shadow-cn-1 transition-[border-color,transform] duration-150 ease-cn-out hover:-translate-y-px hover:border-cn-ink"
            >
              Teacher or advisor?
            </button>
          </div>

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

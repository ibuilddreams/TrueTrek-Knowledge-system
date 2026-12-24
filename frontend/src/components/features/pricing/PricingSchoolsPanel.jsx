"use client";

import Link from "next/link";
import { ArrowRight } from "lucide-react";
import { ROUTES } from "@/constants/routes";
import { LICENCE_LEVELS } from "@/data/schoolLicensing";

// The schools band under the three student plans: the per-student rates, and
// the way through to the estimator and briefing form that actually quote one.
//
// The rates are read from `schoolLicensing.js` rather than retyped, so this
// panel and the estimator on /partnerships can never quote a school two
// different figures. The fee itself is deliberately not computed here — a
// larger student body buys a lower rate, and the discount only makes sense
// beside the slider that sets the roster.
export default function PricingSchoolsPanel() {
  return (
    <section id="pricing-schools-panel" className="cn-section">
      <div className="cn-container">
        <div
          data-cn-reveal
          className="cn-reveal rounded-cn-lg border border-cn-rule bg-white p-8 shadow-cn-1 md:p-10"
        >
          <div className="grid gap-4 md:grid-cols-[minmax(0,1fr)_auto] md:items-end">
            <div>
              <h2 className="text-cn-2xl font-bold tracking-[-0.02em] text-cn-ink">
                Schools &amp; academies
              </h2>
              <p className="mt-2 text-cn-sm text-cn-ink-2">
                Per student, per year — Gold, Platinum and Legacy. Minimum
                500 students.
              </p>
            </div>
            <Link
              href={ROUTES.PARTNERSHIPS}
              className="inline-flex h-11 w-fit items-center justify-center gap-2 rounded-cn-sm border border-cn-rule-strong bg-white px-5 text-cn-sm font-semibold text-cn-ink no-underline shadow-cn-1 transition-[border-color,transform] duration-150 ease-cn-out hover:-translate-y-px hover:border-cn-ink"
            >
              Estimate a licence
              <ArrowRight className="h-4 w-4" />
            </Link>
          </div>

          <div className="mt-6 grid gap-4 sm:grid-cols-3">
            {LICENCE_LEVELS.map((level) => (
              <div
                key={level.id}
                className="rounded-cn border border-cn-rule bg-cn-paper-2 p-5"
              >
                <p className="text-cn-base font-bold text-cn-ink">
                  {level.name} ·{" "}
                  {level.compareAtRate ? (
                    <span className="mr-1.5 font-medium text-cn-muted line-through tabular-nums">
                      ${level.compareAtRate}
                    </span>
                  ) : null}
                  <span className="tabular-nums">${level.rate}</span>
                </p>
                <p className="mt-1.5 text-cn-sm text-cn-ink-2">{level.scope}</p>
              </div>
            ))}
          </div>

          <p className="mt-6 text-cn-xs text-cn-muted">
            School licences are quoted by the partnerships team and do not open
            courses in the product yet.
          </p>
        </div>
      </div>
    </section>
  );
}

"use client";

import Link from "next/link";
import { ArrowRight, Receipt, Repeat } from "lucide-react";
import { ROUTES } from "@/constants/routes";
import { formatCoursePrice } from "@/lib/store";
import { membershipCourseOfferText, membershipMonthlyFrom } from "@/data/membershipOffer";

// What the bundle in the builder costs, the two ways of paying for it.
//
// The builder already prints a total, and a total on its own is only ever a
// big number: somebody hand-picking six courses sees "$240" and has nothing
// to read it against. This is the other half of that sentence — what the same
// learning costs on a membership — and it is here rather than on the pricing
// page because this is the moment the question is actually being asked.
//
// **Every figure is real.** The left-hand side is the basket itself, priced
// by the catalog; the right-hand side is read off `data/membershipOffer.js`
// and `data/pricingPlans.js`, which are the pricing page's own copy of what
// the membership is charged. Nothing here is a worked example and nothing is
// rounded in the membership's favour.
//
// **And it does not overstate what a membership covers.** A membership opens
// the *published* pathways (`memberships/catalog.py`), not a bundle somebody
// assembled themselves — so this says "a pathway" and never "these courses",
// which would be a promise the checkout does not keep.
export default function BuilderValueComparison({ courseCount, total }) {
  const monthlyFrom = membershipMonthlyFrom();
  const memberCourseText = membershipCourseOfferText();
  const amount = Number(total);

  if (!courseCount || !Number.isFinite(amount) || amount <= 0) return null;

  const perCourse = amount / courseCount;

  return (
    <div
      id="pathway-builder-value-comparison"
      className="rounded-cn border border-cn-rule bg-cn-paper-2 p-3.5"
    >
      <h3 className="text-[13px] font-bold tracking-[-0.01em] text-cn-ink">
        What this costs, two ways
      </h3>

      <div className="mt-2.5 space-y-2.5">
        <div className="rounded-cn-sm border border-cn-rule bg-white p-3">
          <div className="flex items-start gap-2">
            <Receipt aria-hidden="true" className="mt-0.5 h-4 w-4 shrink-0 text-cn-muted" />
            <div className="min-w-0 flex-1">
              <div className="flex items-baseline justify-between gap-2">
                <span className="text-[13px] font-semibold text-cn-ink">
                  These {courseCount} course{courseCount === 1 ? "" : "s"}
                </span>
                <span className="text-sm font-extrabold tracking-[-0.02em] tabular-nums text-cn-ink">
                  {formatCoursePrice(amount)}
                </span>
              </div>
              <p className="mt-0.5 text-[12px] leading-relaxed text-cn-muted">
                About {formatCoursePrice(perCourse)} a course, paid once.
              </p>
            </div>
          </div>
        </div>

        {/* The one tinted block in the panel: `cn-paper-3` is the design's
            quiet accent wash, light enough to keep ink-on-paper contrast (the
            saturated `cn-accent-soft` is a dot and ping colour, not a
            background for body copy). */}
        {monthlyFrom !== null && (
          <div className="rounded-cn-sm border border-cn-accent/30 bg-cn-paper-3 p-3">
            <div className="flex items-start gap-2">
              <Repeat aria-hidden="true" className="mt-0.5 h-4 w-4 shrink-0 text-cn-accent" />
              <div className="min-w-0 flex-1">
                <div className="flex items-baseline justify-between gap-2">
                  <span className="text-[13px] font-semibold text-cn-ink">
                    Or on a membership
                  </span>
                  <span className="text-sm font-extrabold tracking-[-0.02em] tabular-nums text-cn-ink">
                    {formatCoursePrice(monthlyFrom)}
                    <span className="text-[11px] font-semibold text-cn-muted">/mo</span>
                  </span>
                </div>
                <p className="mt-0.5 text-[12px] leading-relaxed text-cn-ink-2">
                  A whole published pathway — every course inside it, live classes
                  included. {memberCourseText}
                </p>
                <Link
                  href={ROUTES.PRICING}
                  className="mt-1.5 inline-flex items-center gap-1 text-[12px] font-semibold text-cn-accent-3 no-underline transition-colors hover:text-cn-accent"
                >
                  Compare the plans
                  <ArrowRight aria-hidden="true" className="h-3 w-3" />
                </Link>
              </div>
            </div>
          </div>
        )}
      </div>
    </div>
  );
}

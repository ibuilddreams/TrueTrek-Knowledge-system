"use client";

import Link from "next/link";
import { ArrowRight } from "lucide-react";
import { ROUTES } from "@/constants/routes";
import { PATHWAY_PRICE_RANGE, SINGLE_COURSE_FROM } from "@/data/pricingPlans";

// The way through to /pricing from a page that is showing somebody pathways.
//
// Both of those pages withhold the per-bundle price from guests
// (`usePathwayPricing`), which leaves a visitor reading a shelf with no figure
// anywhere on it — so the strip carries the headline range and the link to
// `/pricing`, which is the one surface that prints every figure outright.
// Shared rather than written twice: the curriculum page and every audience
// page carry it, and a copied band is how two quotes of the same range drift
// apart.
export default function PricingEntryBanner() {
  return (
    <section id="pricing-entry-banner" className="cn-section">
      <div className="cn-container">
        <div
          data-cn-reveal
          className="cn-reveal grid gap-5 rounded-cn-lg border border-cn-rule bg-white p-8 shadow-cn-1 md:grid-cols-[minmax(0,1fr)_auto] md:items-center md:p-10"
        >
          <div>
            <h2 className="text-cn-2xl font-bold tracking-[-0.02em] text-cn-ink">
              Pay once. Keep it for life.
            </h2>
            <p className="mt-2 max-w-[56ch] text-cn-base text-cn-ink-2">
              A pathway is {PATHWAY_PRICE_RANGE} and opens every course inside
              it, for good. Single courses start from {SINGLE_COURSE_FROM}, and
              schools license seats by the year.
            </p>
          </div>

          <Link
            href={ROUTES.PRICING}
            className="inline-flex h-[50px] w-fit items-center justify-center gap-2 rounded-cn-sm bg-cn-accent px-6 text-cn-base font-semibold text-white no-underline transition-[background-color,transform] duration-150 ease-cn-out hover:-translate-y-px hover:bg-cn-accent-2"
          >
            See pricing
            <ArrowRight className="h-[18px] w-[18px]" />
          </Link>
        </div>
      </div>
    </section>
  );
}

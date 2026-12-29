"use client";

import { useRef, useState } from "react";
import { useQuery } from "@tanstack/react-query";
import { Tag } from "lucide-react";
import useScrollReveal from "@/hooks/useScrollReveal";
import { getPublicPathways } from "@/services/pathwaysService";
import { BILLING_INTERVALS, PRICING_PLANS } from "@/data/pricingPlans";
import CobaltPageHeader from "@/components/ui/CobaltPageHeader";
import PricingPlanCard from "./PricingPlanCard";
import PricingBundleSection from "./PricingBundleSection";
import PricingPathwayTable from "./PricingPathwayTable";
import PricingSchoolsPanel from "./PricingSchoolsPanel";

export default function Pricing() {
  const pageRef = useRef(null);
  const [billingInterval, setBillingInterval] = useState(BILLING_INTERVALS.MONTHLY);
  const [selectedPlanId, setSelectedPlanId] = useState(null);

  const pathwaysQuery = useQuery({
    queryKey: ["pricing-pathways"],
    queryFn: async () => {
      const response = await getPublicPathways({ pageSize: 100 });
      return response?.data?.results || [];
    },
  });

  const pathways = pathwaysQuery.data || [];

  useScrollReveal(pageRef, [pathways.length, billingInterval]);

  return (
    <div
      id="pricing-container"
      ref={pageRef}
      className="min-h-screen bg-cn-paper text-cn-ink"
    >
      {/* The banner and the section below it both carry the full rhythm by
          default, which stacked 168px of paper between the lead and the
          billing toggle — a long way to travel past nothing to reach the
          first control on the page. Both halves come down together; cutting
          one alone just moves the hole. */}
      <CobaltPageHeader
        id="pricing-header"
        icon={Tag}
        eyebrow="Pricing"
        padding="compact"
        title="Choose how you learn."
        lead="Start with one course, the Personal Plan, or Team Access, monthly or yearly. Pathway bundles sit below those plans."
      />

      <section id="pricing-plans" className="cn-section pt-10 md:pt-12">
        <div className="cn-container">
          <div className="mb-8 flex flex-wrap items-center justify-center gap-2">
            <button
              type="button"
              onClick={() => setBillingInterval(BILLING_INTERVALS.MONTHLY)}
              className={`inline-flex h-11 items-center justify-center rounded-full px-5 text-cn-sm font-semibold transition-colors duration-150 ${
                billingInterval === BILLING_INTERVALS.MONTHLY
                  ? "bg-cn-accent text-white"
                  : "border border-cn-rule bg-white text-cn-ink"
              }`}
            >
              Monthly
            </button>
            <button
              type="button"
              onClick={() => setBillingInterval(BILLING_INTERVALS.YEARLY)}
              className={`inline-flex h-11 items-center justify-center rounded-full px-5 text-cn-sm font-semibold transition-colors duration-150 ${
                billingInterval === BILLING_INTERVALS.YEARLY
                  ? "bg-cn-accent text-white"
                  : "border border-cn-rule bg-white text-cn-ink"
              }`}
            >
              Yearly
            </button>
          </div>

          <div className="grid items-stretch gap-6 lg:grid-cols-3">
            {PRICING_PLANS.map((plan, index) => (
              <PricingPlanCard
                key={plan.id}
                plan={plan}
                interval={billingInterval}
                revealDelay={index}
                selected={selectedPlanId === plan.id}
                onSelect={() => setSelectedPlanId(plan.id)}
              />
            ))}
          </div>
        </div>
      </section>

      <PricingBundleSection pathways={pathways} />

      <PricingPathwayTable
        pathways={pathways}
        isLoading={pathwaysQuery.isLoading}
      />

      <PricingSchoolsPanel />
    </div>
  );
}

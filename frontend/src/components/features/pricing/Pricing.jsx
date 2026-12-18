"use client";

import { useRef } from "react";
import { useQuery } from "@tanstack/react-query";
import { Tag } from "lucide-react";
import useScrollReveal from "@/hooks/useScrollReveal";
import { getPublicPathways } from "@/services/pathwaysService";
import { PRICING_PLANS } from "@/data/pricingPlans";
import CobaltPageHeader from "@/components/ui/CobaltPageHeader";
import PricingPlanCard from "./PricingPlanCard";
import PricingPathwayTable from "./PricingPathwayTable";
import PricingSchoolsPanel from "./PricingSchoolsPanel";

// `/pricing` — the one page that answers "what does this cost?".
//
// Three ways to pay across the top (the one-time purchase, which is what the
// product sells today, and the two published memberships, which are marked as
// not yet live), then every pathway with its real price and the action that
// buys it, then the school licence rates.
//
// The plan cards are copy (`data/pricingPlans.js`); the price list below them
// is the catalog. Keeping the two apart is deliberate — a headline range can
// be written down, but a figure somebody is about to pay has to come from the
// same place the checkout reads it from.
export default function Pricing() {
  const pageRef = useRef(null);

  // `/pathways/public/` is paginated, so the array is under `data.results`.
  // Its own cache key rather than the curriculum page's: two queries sharing a
  // key must agree on the shape they return.
  const pathwaysQuery = useQuery({
    queryKey: ["pricing-pathways"],
    queryFn: async () => {
      const response = await getPublicPathways({ pageSize: 100 });
      return response?.data?.results || [];
    },
  });

  const pathways = pathwaysQuery.data || [];

  // Re-run the reveal sweep once the price list arrives, so rows that render
  // after the first pass reveal exactly as the plan cards did.
  useScrollReveal(pageRef, [pathways.length]);

  return (
    <div
      id="pricing-container"
      ref={pageRef}
      className="min-h-screen bg-cn-paper text-cn-ink"
    >
      <CobaltPageHeader
        id="pricing-header"
        icon={Tag}
        eyebrow="Pricing"
        title="Choose how you learn."
        lead="Pay once for a pathway and keep it for life. Schools license seats by the year."
      />

      <section id="pricing-plans" className="cn-section">
        <div className="cn-container">
          <div className="grid items-stretch gap-6 lg:grid-cols-3">
            {PRICING_PLANS.map((plan, index) => (
              <PricingPlanCard key={plan.id} plan={plan} revealDelay={index} />
            ))}
          </div>
        </div>
      </section>

      <PricingPathwayTable
        pathways={pathways}
        isLoading={pathwaysQuery.isLoading}
      />

      <PricingSchoolsPanel />
    </div>
  );
}

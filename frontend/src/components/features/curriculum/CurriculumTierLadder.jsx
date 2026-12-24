"use client";

import CobaltSectionHead from "@/components/features/home/CobaltSectionHead";

// "The tiers, in order." — the design's ladder. Nine cards, each carrying its
// number, name and what it covers, with a rule across the top that fills
// further the higher the tier: the ladder shows its own progression rather
// than describing it.
//
// Driven by the real tiers from the public course filters, so the names,
// ordering and count are the catalog's own. The design hardcodes nine; this
// scales the top rule by the tier's position in whatever is actually there.
export default function CurriculumTierLadder({ tiers = [] }) {
  if (tiers.length === 0) return null;

  const ordered = [...tiers].sort((a, b) => (a.level || 0) - (b.level || 0));
  const groups = [
    {
      id: "core",
      name: "Core",
      lead: "The first three success tiers.",
      tiers: ordered.filter((tier) => (tier.level || 0) <= 3),
    },
    {
      id: "pro",
      name: "Pro",
      lead: "The next three success tiers.",
      tiers: ordered.filter((tier) => (tier.level || 0) >= 4 && (tier.level || 0) <= 6),
    },
    {
      id: "flagship",
      name: "Flagship",
      lead: "The elite success tiers.",
      tiers: ordered.filter((tier) => (tier.level || 0) >= 7),
    },
  ].filter((group) => group.tiers.length > 0);

  return (
    <section id="curriculum-tier-ladder" className="cn-section">
      <div className="cn-container">
        <CobaltSectionHead
          headingId="curriculum-tier-ladder-heading"
          heading="How we measure success."
          lead="The nine tiers stay as an advisor tool. Core is the first three, Pro is the next three, and Flagship is the elite level."
        />

        {groups.map((group) => (
          <div key={group.id} className="mb-12 last:mb-0">
            <h3 className="text-cn-xl font-bold tracking-[-0.02em] text-cn-ink">{group.name}</h3>
            <p className="mt-1 mb-6 text-cn-sm text-cn-ink-2">{group.lead}</p>
            <ol className="m-0 grid list-none gap-6 p-0 sm:grid-cols-2 lg:grid-cols-3">
              {group.tiers.map((tier, index) => (
                <li
                  key={tier.id}
                  data-cn-reveal
                  style={{ "--cn-d": index % 3 }}
                  className="cn-reveal relative grid gap-3 rounded-cn-lg border border-cn-rule bg-white px-6 pt-10 pb-6 shadow-cn-1 transition-[transform,box-shadow] duration-200 ease-cn-out hover:-translate-y-[3px] hover:shadow-cn-2"
                >
                  {/* The fill is the tier's share of the ladder, not a progress
                      value — tier 9 of 9 is full, tier 1 is a stub. */}
                  <span
                    aria-hidden="true"
                    className="absolute inset-x-6 top-0 h-1 origin-left rounded-b-[4px] bg-cn-accent"
                    style={{
                      transform: `scaleX(${((tier.level || index + 1) / ordered.length).toFixed(3)})`,
                    }}
                  />
                  <span className="text-cn-3xl leading-none font-extrabold tracking-[-0.04em] text-cn-accent">
                    {String(tier.level ?? index + 1).padStart(2, "0")}
                  </span>
                  <h4 className="text-cn-lg leading-[1.2] font-bold tracking-[-0.015em] text-cn-ink">
                    {tier.name}
                  </h4>
                  <p className="text-cn-sm text-cn-ink-2">{tier.focus_description}</p>
                </li>
              ))}
            </ol>
          </div>
        ))}
      </div>
    </section>
  );
}

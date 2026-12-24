"use client";

import CobaltSectionHead from "@/components/features/home/CobaltSectionHead";
import { WHAT_YOU_GET } from "@/data/joinTeam";

// "What teaching here is actually like." Four claims, each one checkable
// against something the product really does — a recruiting page that promises
// what the platform does not have is a page that loses the applicant twice,
// once on arrival and once on the way out.
export default function JoinBenefits() {
  return (
    <section id="join-benefits" className="cn-section cn-band bg-cn-paper-2">
      <div className="cn-container">
        <CobaltSectionHead
          headingId="join-benefits-heading"
          heading="What teaching here is actually like."
          lead="Four things we can say plainly, because they are built rather than promised."
        />

        <div className="grid gap-6 sm:grid-cols-2 lg:grid-cols-4">
          {WHAT_YOU_GET.map((item, index) => (
            <article
              key={item.title}
              data-cn-reveal
              style={{ "--cn-d": index }}
              className="cn-reveal grid content-start gap-3 rounded-cn border border-cn-rule bg-white p-6 shadow-cn-1"
            >
              <span className="grid h-10 w-10 place-items-center rounded-[10px] bg-cn-accent text-cn-sm font-extrabold text-white">
                {String(index + 1).padStart(2, "0")}
              </span>
              <h3 className="text-cn-lg leading-[1.2] font-bold tracking-[-0.015em] text-cn-ink">
                {item.title}
              </h3>
              <p className="text-cn-sm text-cn-ink-2">{item.body}</p>
            </article>
          ))}
        </div>
      </div>
    </section>
  );
}

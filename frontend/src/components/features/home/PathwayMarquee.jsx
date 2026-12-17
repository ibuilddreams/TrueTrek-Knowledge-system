"use client";

import Link from "next/link";
import { ArrowRight } from "lucide-react";
import { ROUTES } from "@/constants/routes";
import { pathwayImage, shortPathwayName } from "@/data/pathwayImages";
import { spellNumberCapitalised } from "@/lib/numberWords";

// The strip of pathway chips that runs under the hero: "nine pathways, one
// portal", shown rather than claimed.
//
// The track holds the list **twice** and slides exactly -50%, which is what
// makes the loop seamless — at the end of the animation the second copy sits
// precisely where the first began, so the jump back to 0 is invisible. Change
// one of those two things and you must change the other.
//
// Each chip links to its pathway page (`/pathways/<slug>`). The animation
// pauses on hover / focus-within (see `.cn-marquee-track` in globals.css) so
// a moving target is still hittable. Only the first copy is in the
// accessibility tree — the loop's duplicate is `aria-hidden` so nine pathways
// are not announced twice.
function PathwayChip({ chip, asLink }) {
  // Same subtle lift as home CTAs (`hover:-translate-y-px`) — chips pause the
  // marquee on hover so the pop is readable while you aim a click.
  const className =
    "inline-flex items-center gap-3.5 rounded-2xl border border-cn-rule bg-white py-2 pr-[22px] pl-2 whitespace-nowrap no-underline shadow-cn-1 transition-[transform,border-color,box-shadow] duration-150 ease-cn-out hover:-translate-y-px hover:border-cn-rule-strong hover:shadow-cn-2";
  const body = (
    <>
      <span className="grid h-12 w-12 flex-none place-items-center overflow-hidden rounded-[10px] bg-linear-135 from-cn-paper-3 via-cn-paper-4 to-cn-accent-soft">
        {chip.image && (
          <img
            src={chip.image}
            alt=""
            width={96}
            height={96}
            loading="lazy"
            className="h-full w-full object-cover"
          />
        )}
      </span>
      <b className="text-cn-base font-semibold tracking-[-0.01em] text-cn-ink">
        {chip.name}
      </b>
      <small className="border-l border-cn-rule pl-3 text-cn-sm tabular-nums text-cn-muted">
        {chip.count} courses
      </small>
    </>
  );

  if (!asLink || !chip.slug) {
    return <span className={className}>{body}</span>;
  }

  return (
    <Link
      href={`${ROUTES.PATHWAYS}/${chip.slug}`}
      className={className}
      title={`Open ${chip.name} pathway`}
    >
      {body}
    </Link>
  );
}

export default function PathwayMarquee({ pathways = [] }) {
  if (pathways.length === 0) return null;

  const chips = pathways.map((pathway) => ({
    id: pathway.id,
    slug: pathway.slug,
    name: shortPathwayName(pathway.name),
    count: pathway.course_count,
    image: pathwayImage(pathway.slug),
  }));

  return (
    <div
      id="pathway-marquee"
      className="group grid grid-cols-1 gap-6 overflow-hidden pt-10"
      aria-label="Pathways"
    >
      <div className="cn-container">
        <div className="flex flex-wrap items-baseline justify-between gap-4 border-t border-cn-rule pt-6">
          <p className="text-cn-sm text-cn-muted">
            <b className="font-semibold text-cn-ink">
              {spellNumberCapitalised(pathways.length)} pathways, one portal.
            </b>{" "}
            Every learner starts somewhere different.
          </p>
          <Link
            href={ROUTES.CURRICULUM}
            className="inline-flex items-center gap-1.5 text-cn-sm font-semibold text-cn-accent no-underline transition-transform duration-150 ease-cn-out hover:-translate-y-px"
          >
            See the curriculum
            <ArrowRight className="w-4 h-4" />
          </Link>
        </div>
      </div>

      {/* Faded at both ends so chips arrive and leave rather than being cut. */}
      <div className="cn-marquee-mask">
        <div className="cn-marquee-track flex w-max gap-4">
          {chips.map((chip) => (
            <PathwayChip key={`a-${chip.id}`} chip={chip} asLink />
          ))}
          {/* Decorative duplicate for the seamless loop — not in the a11y tree. */}
          <span className="contents" aria-hidden="true">
            {chips.map((chip) => (
              <PathwayChip key={`b-${chip.id}`} chip={chip} asLink={false} />
            ))}
          </span>
        </div>
      </div>
    </div>
  );
}

"use client";

import { useRef } from "react";
import Link from "next/link";
import { useQuery } from "@tanstack/react-query";
import { ArrowRight, ChevronRight, Layers } from "lucide-react";
import useScrollReveal from "@/hooks/useScrollReveal";
import { ROUTES } from "@/constants/routes";
import { getPublicPathways } from "@/services/pathwaysService";
import {
  PATHWAY_BUNDLES,
  getPathwayBundle,
  pathwaysInBundle,
} from "@/data/pathwayBundles";
import Loader from "@/components/ui/Loader";
import PlanTagBadge from "@/components/ui/PlanTagBadge";
import CobaltPathwayCard from "@/components/features/pathways/CobaltPathwayCard";
import PricingEntryBanner from "@/components/features/pricing/PricingEntryBanner";
import CurriculumClosingCta from "./CurriculumClosingCta";

// One pricing bundle's own page: every pathway Core, Pro or Flagship opens,
// in a grid of three.
//
// It exists because the curriculum page shows each bundle as a rail — three
// cards at a time with an arrow for the next three — which is the right shape
// for a section that has to carry all three bundles, and the wrong one for
// somebody who has decided which bundle they are reading and now wants the
// whole list. That reader follows the rail's heading link here and sees every
// pathway at once, with nothing to scroll sideways past.
//
// **The banner is a two-column band rather than the shared
// `ui/CobaltPageHeader`.** That component stacks a title over its lead in one
// left column, which is right for a page whose title is a sentence — and
// wrong here, where the title is one word. "Core" over a single line of lead
// left two thirds of the band empty, and the figures that would have filled
// it sat below the fold in tiles of their own, so the page opened on a word
// and a lot of paper. The facts are in the band now, beside the title, which
// is what the design does everywhere a banner has something to say.
//
// **The membership is the pricing page's, not a third copy of it.**
// `pathwaysInBundle` is the same function `PricingBundleCard` and the rails
// both call, so this page can only ever list what a purchase of this bundle
// actually opens — and it is cumulative for the same reason: Pro opens Core's
// pathways too, and Flagship opens every published one.
//
// **No price is printed here.** What a bundle costs is `/pricing`'s to state,
// quoted once in the product; this page links to that bundle's own card
// there. (The per-pathway sticker on each card is the catalog's own figure
// and a different thing — `usePathwayPricing` still decides who sees it.)
const PATHWAY_PAGE_SIZE = 100;
// There are six audience cards in all (`data/audiences.js`), so a bundle can
// never legitimately name more; the cap is a guard against a malformed
// payload stretching the panel, not a design choice.
const MAX_AUDIENCE_CHIPS = 6;

function Figure({ label, value, isReady }) {
  return (
    <div>
      <dt className="text-cn-xs font-semibold tracking-[0.1em] text-cn-muted uppercase">
        {label}
      </dt>
      <dd className="m-0 mt-1 text-cn-3xl leading-[1.1] font-extrabold tracking-[-0.03em] text-cn-ink tabular-nums">
        {isReady ? value : "—"}
      </dd>
    </div>
  );
}

export default function CurriculumBundleDetail({ bundleId }) {
  const pageRef = useRef(null);
  const bundle = getPathwayBundle(bundleId);

  // The same query key the curriculum page uses, so arriving here from a rail
  // reads the list out of the cache rather than fetching it a second time.
  const pathwaysQuery = useQuery({
    queryKey: ["curriculum-pathways"],
    queryFn: async () => {
      const response = await getPublicPathways({ pageSize: PATHWAY_PAGE_SIZE });
      return response?.data?.results || [];
    },
  });

  const allPathways = pathwaysQuery.data || [];
  const pathways = bundle ? pathwaysInBundle(allPathways, bundle.id) : [];
  const isReady = pathwaysQuery.isSuccess;

  // **Bands, not courses.** Adding up `course_count` across a bundle looks
  // like the obvious headline and is wrong: a course belongs to as many
  // pathways as list it, so the thirty-four published pathways hold 620
  // course *places* over a catalog of 335 courses, and a bundle page claiming
  // "620 courses" would be overstating it by roughly three times. The payload
  // carries no course ids, so there is nothing here to de-duplicate against —
  // and the honest per-pathway figure is already printed on every card below.
  // A `PathwayTier` belongs to exactly one pathway, so this sum is exact.
  const tierCount = pathways.reduce(
    (total, pathway) => total + (pathway.pathway_tiers?.length ?? 0),
    0,
  );

  // Who the bundle is for, counted rather than claimed: the distinct audience
  // each pathway was written for. `primary_audience` is null when a pathway
  // was written for several at once, and the first of its audiences is then
  // the nearest true answer — the same rule `CobaltPathwayCard` follows, so
  // the chips here and the badges on the cards below cannot disagree.
  const audiences = [
    ...new Set(
      pathways
        .map(
          (pathway) =>
            pathway.primary_audience?.name || pathway.audiences?.[0]?.name,
        )
        .filter(Boolean),
    ),
  ].slice(0, MAX_AUDIENCE_CHIPS);

  useScrollReveal(pageRef, [pathways.length]);

  // Defensive only — the route resolves the bundle before rendering this.
  if (!bundle) return null;

  return (
    <div
      id={`curriculum-bundle-page-${bundle.id}`}
      ref={pageRef}
      className="min-h-screen bg-cn-paper text-cn-ink"
    >
      <header
        id={`curriculum-bundle-header-${bundle.id}`}
        className="cn-banner relative isolate overflow-hidden border-b border-cn-rule bg-cn-paper-2 py-10 md:py-14"
      >
        <div className="cn-container grid items-center gap-8 lg:grid-cols-[minmax(0,7fr)_minmax(0,5fr)] lg:gap-14">
          <div>
            <nav
              aria-label="Breadcrumb"
              className="cn-enter mb-5 flex flex-wrap items-center gap-1.5 text-cn-sm text-cn-muted"
            >
              <Link
                href={ROUTES.CURRICULUM}
                className="font-semibold text-cn-ink-2 no-underline hover:text-cn-accent"
              >
                Curriculum
              </Link>
              <ChevronRight aria-hidden="true" className="h-3.5 w-3.5" />
              <Link
                href={`${ROUTES.CURRICULUM}#curriculum-pathway-cards`}
                className="font-semibold text-cn-ink-2 no-underline hover:text-cn-accent"
              >
                Bundles
              </Link>
              <ChevronRight aria-hidden="true" className="h-3.5 w-3.5" />
              <span aria-current="page" className="font-semibold text-cn-ink">
                {bundle.name}
              </span>
            </nav>

            {/* The bundle's own rung of the metal ladder rather than the
                word "Pathway bundle", which said only what the breadcrumb
                above it already says. `ui/PlanTagBadge` is the same chip the
                pricing cards carry, so somebody who followed a gold card here
                arrives at a gold banner. */}
            <PlanTagBadge
              label={bundle.tag}
              tier={bundle.tier}
              icon={Layers}
              tone="raised"
              className="cn-enter"
            />

            <h1
              className="cn-enter mt-4 text-cn-display-s leading-[1.02] font-extrabold tracking-[-0.035em] text-cn-ink"
              style={{ "--cn-delay": "60ms" }}
            >
              {bundle.name}
            </h1>

            <p
              className="cn-enter mt-4 max-w-[52ch] text-lg leading-[1.5] text-pretty text-cn-ink-2"
              style={{ "--cn-delay": "120ms" }}
            >
              {bundle.summary}
            </p>

            {/* The switcher sits under the title rather than in a band of its
                own: somebody comparing Core with Pro is reading one page and
                then the other, and sending them back through /curriculum to
                do it is a detour. It also gives the left column a second
                block, so the band reads as two columns rather than as a word
                beside a panel. */}
            <nav
              aria-label="Other pathway bundles"
              className="cn-enter mt-6 flex flex-wrap items-center gap-2"
              style={{ "--cn-delay": "150ms" }}
            >
              <span className="text-cn-sm text-cn-muted">Compare with</span>
              {PATHWAY_BUNDLES.filter((other) => other.id !== bundle.id).map(
                (other) => (
                  <Link
                    key={other.id}
                    href={`${ROUTES.CURRICULUM_BUNDLES}/${other.id}`}
                    className="inline-flex h-9 items-center rounded-full border border-cn-rule bg-white px-4 text-cn-sm font-semibold text-cn-ink-2 no-underline shadow-cn-1 transition-colors duration-150 hover:border-cn-ink hover:text-cn-ink"
                  >
                    {other.name}
                  </Link>
                ),
              )}
            </nav>
          </div>

          {/* The right column of the band. It carries what a reader of a
              bundle page is actually weighing — how much is in it, who it was
              written for, and the way to the price — so the band has two
              sides rather than a wall of paper beside one word. */}
          <aside
            className="cn-enter rounded-cn-lg border border-cn-rule bg-white p-6 shadow-cn-2"
            style={{ "--cn-delay": "180ms" }}
          >
            <dl className="m-0 grid grid-cols-2 gap-5">
              <Figure
                label="Pathways"
                value={pathways.length}
                isReady={isReady}
              />
              <Figure label="Tiers" value={tierCount} isReady={isReady} />
            </dl>

            {audiences.length > 0 && (
              <div className="mt-5 border-t border-cn-rule pt-4">
                <p className="text-cn-xs font-semibold tracking-[0.1em] text-cn-muted uppercase">
                  Written for
                </p>
                <ul className="m-0 mt-2.5 flex list-none flex-wrap gap-1.5 p-0">
                  {audiences.map((audience) => (
                    <li
                      key={audience}
                      className="rounded-full bg-cn-paper-2 px-2.5 py-1 text-cn-xs font-semibold text-cn-ink-2"
                    >
                      {audience}
                    </li>
                  ))}
                </ul>
              </div>
            )}

            <Link
              href={`${ROUTES.PRICING}#pricing-bundle-${bundle.id}`}
              className="mt-5 inline-flex h-[46px] w-full items-center justify-center gap-2 rounded-cn-sm bg-cn-accent px-5 text-cn-sm font-semibold text-white no-underline transition-[background-color,transform] duration-150 ease-cn-out hover:-translate-y-px hover:bg-cn-accent-2"
            >
              What {bundle.name} costs
              <ArrowRight aria-hidden="true" className="h-4 w-4" />
            </Link>
          </aside>
        </div>
      </header>

      <section
        id="curriculum-bundle-pathways"
        className="cn-section pt-10 md:pt-12"
      >
        <div className="cn-container">
          <div className="mb-8 border-b border-cn-rule pb-5">
            <div className="min-w-0">
              <h2 className="text-cn-2xl font-bold tracking-[-0.02em] text-cn-ink">
                Every pathway in {bundle.name}
              </h2>
              {/* `includes` rather than `summary`, which the banner above
                  already carries: this is the line that says a bundle is
                  cumulative ("Everything in Core, plus…"), which is the one
                  thing a reader comparing the three has to be told. */}
              <p className="mt-1.5 max-w-[60ch] text-cn-sm text-cn-ink-2">
                {bundle.includes} One payment opens every course inside each
                of them, for life.
              </p>
            </div>

          </div>

          {pathwaysQuery.isLoading ? (
            <div className="rounded-cn-lg border border-cn-rule bg-white py-16 shadow-cn-1">
              <Loader fullScreen={false} tone="cobalt" label="Loading pathways" />
            </div>
          ) : pathways.length === 0 ? (
            <p className="rounded-cn-lg border border-cn-rule bg-white p-10 text-center text-cn-ink-2 shadow-cn-1">
              No pathways are published in this bundle yet.
            </p>
          ) : (
            <div className="grid gap-6 sm:grid-cols-2 lg:grid-cols-3">
              {pathways.map((pathway, index) => (
                <CobaltPathwayCard
                  key={pathway.id}
                  pathway={pathway}
                  revealDelay={index % 3}
                />
              ))}
            </div>
          )}
        </div>
      </section>

      <PricingEntryBanner />
      <CurriculumClosingCta />
    </div>
  );
}

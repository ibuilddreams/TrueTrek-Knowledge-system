"use client";

import { useRef, useState } from "react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { useQuery } from "@tanstack/react-query";
import { ArrowRight } from "lucide-react";
import useScrollReveal from "@/hooks/useScrollReveal";
import { useAuth } from "@/hooks/useAuth";
import { ROUTES } from "@/constants/routes";
import {
  AUDIENCE_SWITCHER_PROFILES,
  getAudienceProfile,
} from "@/data/audiences";
import BuildYourOwnPathwayBanner from "@/components/features/pathways/BuildYourOwnPathwayBanner";
import CourseSuggestionCarousel from "@/components/ui/CourseSuggestionCarousel";
import { getPublicPathways } from "@/services/pathwaysService";
import { getPublicCourses } from "@/services/coursesService";
import { toastInfo } from "@/lib/toast";
import CobaltSectionHead from "@/components/features/home/CobaltSectionHead";
import CobaltPathwayCard from "@/components/features/pathways/CobaltPathwayCard";
import SignInToBuildModal from "@/components/features/pathways/SignInToBuildModal";
import PricingEntryBanner from "@/components/features/pricing/PricingEntryBanner";
import AudienceClosingCta from "./AudienceClosingCta";

// One audience's page: who it is for, how much there is for them, and the
// pathways built for them. The chip row moves between audiences in place —
// the design has no audiences index, so this page is both the destination and
// the switcher.
//
// Both figures in the banner are counted server-side for this audience:
// pathways by their own audience link, courses by the published pathways that
// carry them. Only the counts are read from the course query — the catalog
// itself is the store's job.
const PATHWAY_PAGE_SIZE = 100;

function Stat({ label, value, isReady }) {
  return (
    <div className="rounded-cn border border-cn-rule bg-white px-6 py-4 shadow-cn-1">
      <dt className="text-cn-sm text-cn-muted">{label}</dt>
      <dd className="m-0 text-cn-3xl leading-[1.55] font-extrabold tracking-[-0.03em] tabular-nums text-cn-ink">
        {isReady ? value : "—"}
      </dd>
    </div>
  );
}

export default function AudienceDetail({ slug }) {
  const router = useRouter();
  const pageRef = useRef(null);
  const profile = getAudienceProfile(slug);
  const audienceSlug = profile?.slug;
  const isEveryone = audienceSlug === "everyone";
  const { isAuthenticated, isStudent } = useAuth();

  const [isBuildSignInOpen, setIsBuildSignInOpen] = useState(false);

  // Same gate as `BuildYourOwnPathwayBanner` on /pathways — guests get the
  // sign-in dialog, non-students a toast, students the existing builder.
  function handleMakeYourOwnPathway() {
    if (!isAuthenticated) {
      setIsBuildSignInOpen(true);
      return;
    }
    if (!isStudent) {
      toastInfo("Only student accounts can build their own pathway.");
      return;
    }
    router.push(ROUTES.PATHWAY_BUILDER);
  }

  const pathwaysQuery = useQuery({
    queryKey: ["audience-pathways", audienceSlug],
    queryFn: async () => {
      const response = await getPublicPathways({
        pageSize: PATHWAY_PAGE_SIZE,
        audience: audienceSlug,
      });
      return response?.data || { results: [], count: 0 };
    },
    enabled: Boolean(audienceSlug),
  });

  // Asked for a single row: this is only here for the headline count, so it
  // never pulls a page of courses it would then throw away.
  const coursesQuery = useQuery({
    queryKey: ["audience-course-count", audienceSlug],
    queryFn: async () => {
      const response = await getPublicCourses({
        page: 1,
        pageSize: 1,
        audience: audienceSlug,
      });
      return response?.data?.count || 0;
    },
    enabled: Boolean(audienceSlug),
  });

  const pathways = pathwaysQuery.data?.results || [];
  const totalPathways = pathwaysQuery.data?.count || 0;
  const totalCourses = coursesQuery.data || 0;

  useScrollReveal(pageRef, [pathways.length]);

  // Defensive only — the route resolves the slug before rendering this.
  if (!profile) return null;

  return (
    <div
      id={`audience-page-${profile.slug}`}
      ref={pageRef}
      className="min-h-screen bg-cn-paper text-cn-ink"
    >
      <header className="cn-banner relative isolate overflow-hidden bg-cn-paper-2 py-24">
        <div className="cn-container grid items-center gap-10 lg:grid-cols-2 lg:gap-16">
          <div>
            <Link
              href={ROUTES.HOME}
              className="cn-enter mb-4 inline-flex text-cn-sm font-semibold text-cn-accent no-underline hover:underline"
            >
              Who it&apos;s for
            </Link>
            <h1 className="cn-enter max-w-[14ch] text-cn-display-s font-extrabold tracking-[-0.035em] text-cn-ink">
              {profile.title}
            </h1>
            <p
              className="cn-enter mt-6 max-w-[40ch] text-cn-lg leading-[1.5] text-cn-ink-2"
              style={{ "--cn-delay": "90ms" }}
            >
              {profile.description}
            </p>

            {isEveryone && (
              <button
                id="everyone-make-your-own-pathway-btn"
                type="button"
                onClick={handleMakeYourOwnPathway}
                className="cn-enter mt-6 inline-flex h-[50px] items-center justify-center gap-2 rounded-cn-sm bg-cn-accent px-6 text-cn-base font-semibold text-white shadow-cn-1 transition-[background-color,transform] duration-150 ease-cn-out hover:-translate-y-px hover:bg-cn-accent-2"
                style={{ "--cn-delay": "120ms" }}
              >
                Make Your Own Pathway
                <ArrowRight className="h-4 w-4" />
              </button>
            )}

            <dl
              className="cn-enter mt-6 grid grid-cols-2 gap-3"
              style={{ "--cn-delay": "180ms" }}
            >
              <Stat
                label={`Pathway${totalPathways === 1 ? "" : "s"}`}
                value={totalPathways}
                isReady={pathwaysQuery.isSuccess}
              />
              <Stat
                label={`Course${totalCourses === 1 ? "" : "s"}`}
                value={totalCourses}
                isReady={coursesQuery.isSuccess}
              />
            </dl>

            {/* The switcher. `aria-current` rather than `aria-pressed`: these
                are links to other pages, not toggles on this one. */}
            <nav
              aria-label="Audiences"
              className="cn-enter mt-6 flex flex-wrap gap-2"
              style={{ "--cn-delay": "270ms" }}
            >
              {AUDIENCE_SWITCHER_PROFILES.map((item) => {
                const isCurrent = item.slug === profile.slug;
                return (
                  <Link
                    key={item.id}
                    href={`${ROUTES.AUDIENCES}/${item.slug}`}
                    aria-current={isCurrent ? "page" : undefined}
                    className={`inline-grid h-10 place-items-center rounded-full border px-4 text-cn-sm no-underline transition-colors duration-150 ease-cn-out ${
                      isCurrent
                        ? "border-cn-ink bg-cn-ink font-medium text-cn-on-ink"
                        : "border-cn-rule-strong bg-white font-medium text-cn-ink-2 hover:border-cn-ink hover:text-cn-ink"
                    }`}
                  >
                    {item.title}
                  </Link>
                );
              })}
            </nav>
          </div>

          <figure
            className="cn-enter m-0 aspect-4/3 overflow-hidden rounded-cn-lg shadow-cn-3 max-lg:hidden"
            style={{ "--cn-delay": "180ms" }}
          >
            <img
              src={profile.image}
              alt={profile.title}
              width={1200}
              height={900}
              fetchPriority="high"
              className="h-full w-full object-cover"
            />
          </figure>
        </div>
      </header>

      <section id="audience-pathways-section" className="cn-section">
        <div className="cn-container">
          <CobaltSectionHead
            headingId="audience-pathways-heading"
            heading={
              isEveryone
                ? "Build a pathway that fits you."
                : `Pathways for ${profile.headingName}.`
            }
            lead={
              isEveryone
                ? "Hand-pick courses from across the catalog, bundle them into one pathway, and enroll in every course inside it."
                : "Bundled programs with a clear path from learning to putting it into practice."
            }
          />

          {isEveryone && (
            <div className="mb-8">
              <button
                id="everyone-make-your-own-pathway-section-btn"
                type="button"
                onClick={handleMakeYourOwnPathway}
                className="inline-flex h-[50px] items-center justify-center gap-2 rounded-cn-sm bg-cn-accent px-6 text-cn-base font-semibold text-white shadow-cn-1 transition-[background-color,transform] duration-150 ease-cn-out hover:-translate-y-px hover:bg-cn-accent-2"
              >
                Make Your Own Pathway
                <ArrowRight className="h-4 w-4" />
              </button>
            </div>
          )}

          {pathwaysQuery.isSuccess && pathways.length === 0 ? (
            <p className="rounded-cn-lg border border-cn-rule bg-white p-10 text-center text-cn-ink-2 shadow-cn-1">
              {isEveryone
                ? "No curated pathways on this card — make your own from the catalog."
                : "No pathways are published for this profile yet."}
            </p>
          ) : (
            // A rail rather than a grid: an audience with nine bundles ran
            // for three rows down the page, which pushed the way to build
            // your own — the thing directly below this — off the screen
            // entirely. Three cards read at a glance and the rest are an
            // arrow or a swipe away.
            //
            // `ui/CourseSuggestionCarousel` is that rail, reused rather than
            // rebuilt (the same one `PathwayCourseList` and
            // `CurriculumPathwayRow` use): it owns the scroll-snap track, the
            // hidden scrollbar and arrows that appear only when the track
            // actually overflows, so an audience with two bundles shows no
            // arrow to press rather than a dead one.
            <CourseSuggestionCarousel
              ariaLabel={`Pathways for ${profile.headingName}`}
              itemNoun="pathways"
              tone="cobalt"
            >
              {pathways.map((pathway, index) => (
                <li
                  key={pathway.id}
                  className="grid min-w-0 shrink-0 basis-[85%] snap-start sm:basis-[calc(50%-10px)] lg:basis-[calc(33.333%-13.34px)]"
                >
                  <CobaltPathwayCard pathway={pathway} revealDelay={index % 3} />
                </li>
              ))}
            </CourseSuggestionCarousel>
          )}

          {/* Directly under the bundles, because that is the order the
              question arrives in: a reader looks at what is curated for them
              first, and only then asks whether they can assemble their own.
              Every audience offers it, not just Everyone — the Everyone card
              already leads with the builder in its hero, so it does not
              repeat it here. */}
          {!isEveryone && (
            <BuildYourOwnPathwayBanner
              heading={`Not quite it? ${profile.ownPathwayLabel}.`}
              ctaLabel={profile.ownPathwayLabel}
              className="mt-10 mb-0"
            />
          )}
        </div>
      </section>

      {/* The pathway cards above withhold their price from guests, so the
          range and the way to the full breakdown sit directly under them. */}
      <PricingEntryBanner />

      <AudienceClosingCta />

      <SignInToBuildModal
        isOpen={isBuildSignInOpen}
        onClose={() => setIsBuildSignInOpen(false)}
      />
    </div>
  );
}

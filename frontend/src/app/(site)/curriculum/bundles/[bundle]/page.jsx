import { notFound } from "next/navigation";
import { PATHWAY_BUNDLES, getPathwayBundle } from "@/data/pathwayBundles";
import CurriculumBundleDetail from "@/components/features/curriculum/CurriculumBundleDetail";

// Core, Pro and Flagship each get a page listing every pathway they open.
//
// The segment is static (`/curriculum/bundles/...`) rather than another value
// of `/curriculum/[slug]`, which is a *course's* page: a bundle id sitting in
// the same position as a course slug would be one admin-chosen title away
// from a collision.
//
// The three bundles are hand-authored data, so every page is known at build
// time.
export function generateStaticParams() {
  return PATHWAY_BUNDLES.map((bundle) => ({ bundle: bundle.id }));
}

export async function generateMetadata({ params }) {
  const { bundle: bundleId } = await params;
  const bundle = getPathwayBundle(bundleId);

  if (!bundle) {
    return { title: "Bundle Not Found | Cool Nerdz" };
  }

  return {
    title: `${bundle.name} pathways | Cool Nerdz`,
    description: bundle.includes,
  };
}

export default async function CurriculumBundleRoute({ params }) {
  const { bundle: bundleId } = await params;

  // A bundle page is only meaningful for one of the three; an unmapped id is
  // a 404 rather than an empty grid.
  if (!getPathwayBundle(bundleId)) notFound();

  // Keyed by id so switching bundles with the compare chips remounts the page
  // rather than revealing the new grid against the old one's scroll state.
  return <CurriculumBundleDetail key={bundleId} bundleId={bundleId} />;
}

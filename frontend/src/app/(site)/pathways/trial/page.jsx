"use client";

import { useQuery } from "@tanstack/react-query";
import Link from "next/link";
import { getTrialLesson } from "@/services/marketingService";
import { ROUTES } from "@/constants/routes";

export default function PathwayTrialPage() {
  const { data, isLoading, isError } = useQuery({
    queryKey: ["trial-lesson"],
    queryFn: async () => (await getTrialLesson())?.data || null,
  });

  return (
    <main className="mx-auto max-w-3xl px-6 py-16 text-cn-ink">
      <p className="text-sm text-cn-muted">1-lesson trial</p>
      {isLoading && <p className="mt-4">Loading the trial lesson…</p>}
      {isError && (
        <p className="mt-4">
          No trial lesson is open.{" "}
          <Link href={ROUTES.PATHWAYS} className="font-semibold text-cn-accent">
            Return to pathways
          </Link>
        </p>
      )}
      {data && (
        <article className="mt-4">
          <h1 className="text-3xl font-bold">{data.title}</h1>
          <p className="mt-2 text-sm text-cn-muted">
            {data.pathway} · {data.course}
          </p>
          {data.description && <p className="mt-4">{data.description}</p>}
          {data.content_data && (
            <div className="mt-6 whitespace-pre-wrap text-sm leading-6">{data.content_data}</div>
          )}
          <Link
            href={`${ROUTES.PATHWAYS}/${data.pathway_slug}`}
            className="mt-8 inline-block font-semibold text-cn-accent"
          >
            Open the full pathway
          </Link>
        </article>
      )}
    </main>
  );
}

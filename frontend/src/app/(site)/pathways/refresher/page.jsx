"use client";

import { useState } from "react";
import { useQuery } from "@tanstack/react-query";
import Link from "next/link";
import { getRefresher, submitRefresher } from "@/services/marketingService";
import { ROUTES } from "@/constants/routes";

export default function PathwayRefresherPage() {
  const [saved, setSaved] = useState(false);
  const [error, setError] = useState("");
  const { data, isLoading, isError } = useQuery({
    queryKey: ["dormant-refresher"],
    queryFn: async () => (await getRefresher())?.data || null,
  });

  return (
    <main className="mx-auto max-w-3xl px-6 py-16 text-cn-ink">
      <p className="text-sm text-cn-muted">10-minute refresher drill</p>
      {isLoading && <p className="mt-4">Loading the refresher…</p>}
      {(isError || (!isLoading && !data?.id)) && (
        <p className="mt-4">
          Sign in to open the refresher drill.{" "}
          <Link href={ROUTES.LOGIN} className="font-semibold text-cn-accent">
            Sign in
          </Link>
        </p>
      )}
      {data?.id && (
        <article className="mt-4">
          <h1 className="text-3xl font-bold">Refresher drill</h1>
          <p className="mt-2 text-sm text-cn-muted">{data.minutes} minutes</p>
          <p className="mt-4">{data.scenario}</p>
          {data.guidelines && <p className="mt-2 text-sm text-cn-muted">{data.guidelines}</p>}
          <div className="mt-6 flex flex-col gap-3">
            {(data.options || []).map((option) => (
              <button
                key={option.id}
                type="button"
                className="rounded-lg border border-cn-line px-4 py-3 text-left"
                onClick={async () => {
                  setError("");
                  try {
                    await submitRefresher(option.id);
                    setSaved(true);
                  } catch (submitError) {
                    setError(submitError?.message || "Could not save the refresher.");
                  }
                }}
              >
                {option.key}. {option.text}
              </button>
            ))}
          </div>
          {error && <p className="mt-4 text-sm">{error}</p>}
          {saved && <p className="mt-6">Refresher drill saved.</p>}
          {data.live_session && (
            <p className="mt-6">
              Next live session: {data.live_session.title}.{" "}
              <Link
                href={`${ROUTES.STUDENT_PORTAL}/warroom-live`}
                className="font-semibold text-cn-accent"
              >
                Join the live session
              </Link>
            </p>
          )}
        </article>
      )}
    </main>
  );
}

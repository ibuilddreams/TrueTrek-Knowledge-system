"use client";

import { useState } from "react";
import { useQuery } from "@tanstack/react-query";
import Link from "next/link";
import { getDiagnostic, submitDiagnostic } from "@/services/marketingService";
import { ROUTES } from "@/constants/routes";

export default function PathwayDiagnosticPage() {
  const [saved, setSaved] = useState(null);
  const [error, setError] = useState("");
  const { data, isLoading, isError } = useQuery({
    queryKey: ["activation-diagnostic"],
    queryFn: async () => (await getDiagnostic())?.data || null,
  });

  return (
    <main className="mx-auto max-w-3xl px-6 py-16 text-cn-ink">
      <p className="text-sm text-cn-muted">Days 0–7 diagnostic</p>
      {isLoading && <p className="mt-4">Loading the diagnostic…</p>}
      {(isError || (!isLoading && !data)) && (
        <p className="mt-4">
          Sign in to take the diagnostic.{" "}
          <Link href={ROUTES.LOGIN} className="font-semibold text-cn-accent">
            Sign in
          </Link>
        </p>
      )}
      {data && (
        <article className="mt-4">
          <h1 className="text-3xl font-bold">Diagnostic quiz</h1>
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
                    const response = await submitDiagnostic(option.id);
                    setSaved(response?.data || null);
                  } catch (submitError) {
                    setError(submitError?.message || "Could not save the diagnostic.");
                  }
                }}
              >
                {option.key}. {option.text}
              </button>
            ))}
          </div>
          {error && <p className="mt-4 text-sm">{error}</p>}
          {saved && (
            <p className="mt-6">
              Day 1 Daily Drill is set for {saved.day1_drill_on}. Set your weekly hours on the dashboard.{" "}
              <Link href={`${ROUTES.STUDENT_PORTAL}/daily`} className="font-semibold text-cn-accent">
                Open today&apos;s drill
              </Link>
            </p>
          )}
        </article>
      )}
    </main>
  );
}

"use client";

import { useState } from "react";
import { useQuery, useQueryClient } from "@tanstack/react-query";
import Link from "next/link";
import { getDiagnostic, submitDiagnostic } from "@/services/marketingService";
import { ROUTES } from "@/constants/routes";

export default function PathwayDiagnosticPage() {
  const queryClient = useQueryClient();
  const [saved, setSaved] = useState(null);
  const [error, setError] = useState("");
  const [submitting, setSubmitting] = useState(false);
  const { data, isLoading, isError } = useQuery({
    queryKey: ["activation-diagnostic"],
    queryFn: async () => (await getDiagnostic())?.data || null,
  });

  const result = saved || data;
  const selectedId = result?.selected_option_id;
  const bestId = result?.best_option_id;
  const answered = Boolean(selectedId);

  async function choose(optionId) {
    if (answered || submitting) return;
    setError("");
    setSubmitting(true);
    try {
      const response = await submitDiagnostic(optionId);
      const payload = response?.data || null;
      setSaved(payload);
      queryClient.setQueryData(["activation-diagnostic"], payload);
    } catch (submitError) {
      setError(submitError?.message || "Could not save the diagnostic.");
    } finally {
      setSubmitting(false);
    }
  }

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
            {(data.options || []).map((option) => {
              const isChosen = answered && option.id === selectedId;
              const isBest = answered && option.id === bestId;
              return (
                <button
                  key={option.id}
                  type="button"
                  aria-pressed={isChosen}
                  disabled={answered || submitting}
                  onClick={() => choose(option.id)}
                  className={`flex w-full items-start gap-3 rounded-lg border px-4 py-3 text-left disabled:cursor-default ${
                    isBest
                      ? "border-cn-ok bg-cn-ok-bg"
                      : isChosen
                        ? "border-cn-live bg-cn-live/10"
                        : "border-cn-line"
                  }`}
                >
                  <span
                    className={`grid h-8 w-8 flex-none place-items-center rounded-md text-sm font-bold ${
                      isBest
                        ? "bg-cn-ok text-white"
                        : isChosen
                          ? "bg-cn-live text-white"
                          : "bg-cn-paper-2 text-cn-ink"
                    }`}
                  >
                    {option.key}
                  </span>
                  <span className="pt-1">
                    {option.text}
                    {isChosen && result?.selected_rationale ? (
                      <span className="mt-2 block text-sm text-cn-ink-2">
                        {result.selected_rationale}
                      </span>
                    ) : null}
                  </span>
                </button>
              );
            })}
          </div>
          {error && <p className="mt-4 text-sm">{error}</p>}
          {answered && (
            <p className="mt-6">
              Day 1 Daily Drill is set for {result.day1_drill_on}. Set your weekly hours on the dashboard.{" "}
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

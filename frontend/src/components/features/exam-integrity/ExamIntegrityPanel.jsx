"use client";

import { useEffect, useState } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { Check, Loader2, ShieldCheck } from "lucide-react";
import {
  getExamIntegrityPolicy,
  saveExamIntegrityPolicy,
} from "@/services/examIntegrityService";
import { getApiErrorMessage } from "@/lib/apiErrors";
import { toastError, toastSuccess } from "@/lib/toast";
import {
  DEFAULT_EXAM_POLICY,
  EXAM_POLICY_FIELDS,
} from "./examPolicyFields";

/**
 * Turns one quiz into a supervised exam, and says what that means.
 *
 * **One component for both portals**, rendered by the admin's
 * `AddQuizModal` and the teacher's `TeacherQuizFormModal` — the
 * `FinalExamPanel` convention rather than the mirrored admin/teacher copies
 * the rest of those screens use, and for the same reason: there is one
 * server rule behind this form and two copies of it would drift.
 *
 * **Edit mode only.** The policy hangs off a quiz id, so there is nothing
 * to attach one to until the quiz exists; the caller renders this only when
 * it does.
 *
 * It **saves itself** rather than joining the quiz form's payload, because
 * it is a different endpoint on a different model. That is why every
 * control here is `type="button"`: this panel is rendered *inside* the quiz
 * form's `<form>`, and a bare button there would submit the quiz.
 */
export default function ExamIntegrityPanel({ quizId }) {
  const queryClient = useQueryClient();
  const [draft, setDraft] = useState(null);

  const { data: policy, isLoading } = useQuery({
    queryKey: ["examIntegrityPolicy", quizId],
    queryFn: async () => {
      const response = await getExamIntegrityPolicy(quizId);
      // `null` is a real answer here — a quiz that has never been
      // supervised — and distinct from "not loaded yet", so it is kept
      // rather than coerced.
      return response?.data ?? null;
    },
    enabled: Boolean(quizId),
  });

  useEffect(() => {
    if (isLoading) return;
    setDraft(policy ?? { ...DEFAULT_EXAM_POLICY, is_enabled: false });
  }, [isLoading, policy]);

  const saveMutation = useMutation({
    mutationFn: (payload) => saveExamIntegrityPolicy(quizId, payload),
    onSuccess: (response) => {
      toastSuccess(response?.message || "Exam conditions saved");
      queryClient.invalidateQueries({ queryKey: ["examIntegrityPolicy", quizId] });
    },
    onError: (error) => {
      toastError(getApiErrorMessage(error, "Unable to save the exam conditions."));
    },
  });

  if (!quizId) return null;

  if (isLoading || !draft) {
    return (
      <div className="flex justify-center py-4" aria-busy="true">
        <Loader2 aria-hidden="true" className="h-4 w-4 animate-spin text-cn-p-muted" />
      </div>
    );
  }

  const setField = (name, value) =>
    setDraft((current) => ({ ...current, [name]: value }));

  const warning = Number(draft.warning_threshold) || 0;
  const autoSubmit = Number(draft.auto_submit_threshold) || 0;
  // Mirrors `ExamIntegrityPolicySerializer.validate`, so the form says what
  // the server would say rather than letting somebody press Save to find
  // out. The server is still the one that refuses it.
  const thresholdsConflict = Boolean(autoSubmit && warning && autoSubmit < warning);

  return (
    <div className="rounded-xl border border-cn-p-line bg-cn-p-page p-4">
      <label className="flex cursor-pointer items-start gap-2.5">
        <input
          type="checkbox"
          checked={Boolean(draft.is_enabled)}
          onChange={(event) => setField("is_enabled", event.target.checked)}
          className="mt-0.5 h-4 w-4 flex-none accent-cn-p-accent"
        />
        <span className="min-w-0">
          <span className="flex items-center gap-1.5 text-sm font-bold text-cn-p-ink">
            <ShieldCheck aria-hidden="true" className="h-4 w-4" />
            Sit this under exam conditions
          </span>
          <span className="mt-0.5 block text-xs leading-[1.5] text-cn-p-ink-2">
            Students agree before it opens, the browser is locked down, and
            anything it notices is logged against the attempt for you to read.
          </span>
        </span>
      </label>

      {draft.is_enabled && (
        <div className="mt-4 flex flex-col gap-3 border-t border-cn-p-line pt-4">
          {EXAM_POLICY_FIELDS.map((field) => (
            <label key={field.name} className="flex cursor-pointer items-start gap-2.5">
              <input
                type="checkbox"
                checked={Boolean(draft[field.name])}
                onChange={(event) => setField(field.name, event.target.checked)}
                className="mt-0.5 h-4 w-4 flex-none accent-cn-p-accent"
              />
              <span className="min-w-0">
                <span className="block text-xs font-semibold text-cn-p-ink">
                  {field.label}
                </span>
                <span className="block text-[11px] leading-[1.5] text-cn-p-ink-2">
                  {field.hint}
                </span>
              </span>
            </label>
          ))}

          <div className="grid gap-3 sm:grid-cols-2">
            <div>
              <label
                htmlFor={`warning-${quizId}`}
                className="mb-1.5 block text-xs font-medium text-cn-p-ink-2"
              >
                Warn and notify after
              </label>
              <input
                id={`warning-${quizId}`}
                type="number"
                min="0"
                value={draft.warning_threshold ?? 0}
                onChange={(event) => setField("warning_threshold", event.target.value)}
                className="w-full rounded-cn-p-sm border border-cn-p-line-2 bg-cn-p-card px-3 py-2.5 text-sm text-cn-p-ink"
              />
              <p className="mt-1 text-[11px] text-cn-p-ink-2">
                Violations before anybody is told. 0 never tells.
              </p>
            </div>
            <div>
              <label
                htmlFor={`auto-${quizId}`}
                className="mb-1.5 block text-xs font-medium text-cn-p-ink-2"
              >
                End the paper after
              </label>
              <input
                id={`auto-${quizId}`}
                type="number"
                min="0"
                value={draft.auto_submit_threshold ?? 0}
                onChange={(event) =>
                  setField("auto_submit_threshold", event.target.value)
                }
                className="w-full rounded-cn-p-sm border border-cn-p-line-2 bg-cn-p-card px-3 py-2.5 text-sm text-cn-p-ink"
              />
              <p className="mt-1 text-[11px] text-cn-p-ink-2">
                0 never ends it, which is the recommended setting — this
                can&apos;t tell a cheat from a flaky laptop.
              </p>
            </div>
          </div>

          {thresholdsConflict && (
            <p className="m-0 text-[11px] text-cn-p-bad">
              Ending the paper has to come after the warning, not before it —
              otherwise the student is never told.
            </p>
          )}
        </div>
      )}

      <button
        type="button"
        onClick={() => saveMutation.mutate(draft)}
        disabled={saveMutation.isPending || thresholdsConflict}
        className="mt-4 flex w-full cursor-pointer items-center justify-center gap-2 rounded-cn-p-sm border border-cn-p-line bg-cn-p-card px-4 py-2.5 text-xs font-semibold text-cn-p-ink transition hover:border-cn-p-accent hover:text-cn-p-accent disabled:cursor-not-allowed disabled:opacity-60"
      >
        {saveMutation.isPending ? (
          <Loader2 aria-hidden="true" className="h-3.5 w-3.5 animate-spin" />
        ) : (
          <Check aria-hidden="true" className="h-3.5 w-3.5" />
        )}
        Save exam conditions
      </button>
    </div>
  );
}

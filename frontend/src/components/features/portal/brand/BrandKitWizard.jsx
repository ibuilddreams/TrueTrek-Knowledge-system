"use client";

import { useEffect, useMemo, useState } from "react";
import { useQuery } from "@tanstack/react-query";
import { AlertCircle, ArrowLeft, ArrowRight, Sparkles } from "lucide-react";
import { getBrandKitQuestions } from "@/services/brandValidatorService";
import { getApiErrorMessage } from "@/lib/apiErrors";
import Loader from "@/components/ui/Loader";
import PortalCard from "../shell/PortalCard";
import { PortalButton } from "../shell/PortalUI";
import BrandKitStepFields from "./BrandKitStepFields";
import BrandKitWizardSummary from "./BrandKitWizardSummary";

/** The frontend-only closing step. The server defines the questions; this is
 *  the "check it before you send it" page every wizard in the app ends on. */
const REVIEW_STEP = { id: "__review", title: "Review", description: "" };

function emptyAnswers(steps) {
  return Object.fromEntries(
    steps.flatMap((step) =>
      step.fields.map((field) => [field.key, field.type === "social_accounts" ? [] : ""]),
    ),
  );
}

/**
 * The guided questionnaire that writes a media kit.
 *
 * It renders whatever `GET /brand-kits/questions/` returns and knows nothing
 * about any individual question — that is the point of serving them (see
 * `brand_validator/questionnaire.py`). What lives here is the wizard's own
 * behaviour: one step at a time, a required field checked before the step is
 * left rather than at the end, and a closing summary.
 *
 * `serverErrors` are the server's own per-field rejections handed back in.
 * They are merged with the local ones rather than replacing them, and the
 * parent moves the wizard to the step holding the first of them — a validation
 * message on a step nobody can see is a form that silently refuses to submit.
 */
export default function BrandKitWizard({
  initialAnswers,
  serverErrors = {},
  activeStepId,
  onActiveStepChange,
  onClearServerError,
  onSubmit,
  isSubmitting,
}) {
  const { data, isLoading, isError, error, refetch } = useQuery({
    queryKey: ["brand-kit-questions"],
    queryFn: async () => {
      const response = await getBrandKitQuestions();
      return response?.data || { steps: [], social_platforms: [] };
    },
    // The questionnaire is a deployment constant, so a student stepping
    // through it is never refetching it between steps.
    staleTime: Infinity,
  });

  const steps = useMemo(() => data?.steps || [], [data]);
  const platforms = data?.social_platforms || [];
  const maxSocialAccounts = data?.max_social_accounts || 8;

  const [answers, setAnswers] = useState(null);
  const [localErrors, setLocalErrors] = useState({});
  const [stepId, setStepId] = useState(null);

  // Seeded once the questions land, from the previous kit's answers when there
  // is one — rebuilding after a review is an edit of what you said, not a
  // blank form.
  useEffect(() => {
    if (answers || steps.length === 0) return;
    setAnswers({ ...emptyAnswers(steps), ...(initialAnswers || {}) });
    setStepId((current) => current || steps[0].id);
  }, [answers, initialAnswers, steps]);

  // The parent asks for a step when the server rejected a field on it.
  useEffect(() => {
    if (activeStepId) setStepId(activeStepId);
  }, [activeStepId]);

  const order = useMemo(() => [...steps, REVIEW_STEP], [steps]);
  const index = Math.max(0, order.findIndex((step) => step.id === stepId));
  const step = order[index] || order[0];
  const isReview = step?.id === REVIEW_STEP.id;

  const errors = { ...serverErrors, ...localErrors };

  const goTo = (nextId) => {
    setStepId(nextId);
    onActiveStepChange?.(nextId);
  };

  const handleChange = (key, value) => {
    setAnswers((current) => ({ ...current, [key]: value }));
    // Cleared as they type, so a message cannot outlive the answer it was
    // about. The server's copy of the same error is owned by the parent and
    // has to be cleared there — held locally it would either mask a repeat of
    // the same rejection or need resetting on every submit.
    setLocalErrors((current) => {
      if (!current[key]) return current;
      const { [key]: _removed, ...rest } = current;
      return rest;
    });
    if (serverErrors[key]) onClearServerError?.(key);
  };

  const validateStep = () => {
    const missing = {};
    for (const field of step.fields || []) {
      if (!field.required) continue;
      const value = answers[field.key];
      const isEmpty = Array.isArray(value) ? value.length === 0 : !String(value || "").trim();
      if (isEmpty) missing[field.key] = `${field.label} is required.`;
    }
    setLocalErrors(missing);
    return Object.keys(missing).length === 0;
  };

  const handleNext = () => {
    if (!validateStep()) return;
    goTo(order[Math.min(index + 1, order.length - 1)].id);
  };

  const handleBack = () => goTo(order[Math.max(index - 1, 0)].id);

  if (isLoading || !answers) {
    return (
      <PortalCard className="p-10">
        <Loader fullScreen={false} tone="cobalt" label="Loading the questions..." />
      </PortalCard>
    );
  }

  if (isError) {
    return (
      <PortalCard className="flex flex-col items-center gap-3 p-10 text-center">
        <span className="grid h-10 w-10 place-items-center rounded-cn-p-sm bg-cn-p-bad-bg text-cn-p-bad">
          <AlertCircle className="h-5 w-5" />
        </span>
        <p className="text-sm text-cn-p-ink-2">
          {getApiErrorMessage(error, "We couldn't load the questions.")}
        </p>
        <PortalButton size="sm" onClick={() => refetch()}>
          Retry
        </PortalButton>
      </PortalCard>
    );
  }

  return (
    <PortalCard className="overflow-hidden">
      <ol className="flex flex-wrap gap-x-1 gap-y-2 border-b border-cn-p-line px-5 py-4">
        {order.map((entry, position) => {
          const isActive = position === index;
          const isDone = position < index;
          return (
            <li key={entry.id} className="flex items-center gap-1">
              <button
                type="button"
                // Only backwards: a step ahead may depend on a required answer
                // this one has not given yet.
                onClick={() => (position < index ? goTo(entry.id) : null)}
                disabled={position > index}
                className={`inline-flex items-center gap-2 rounded-cn-p-sm px-2.5 py-1.5 text-[12px] font-semibold transition ${
                  isActive
                    ? "bg-cn-p-soft text-cn-p-accent"
                    : isDone
                      ? "text-cn-p-ink-2 hover:text-cn-p-ink"
                      : "text-cn-p-muted"
                }`}
              >
                <span
                  className={`grid h-5 w-5 place-items-center rounded-full text-[10px] tabular-nums ${
                    isActive || isDone
                      ? "bg-cn-p-accent text-white"
                      : "bg-cn-p-neutral-bg text-cn-p-ink-2"
                  }`}
                >
                  {position + 1}
                </span>
                <span className="hidden sm:inline">{entry.title}</span>
              </button>
            </li>
          );
        })}
      </ol>

      <div className="p-5 sm:p-6">
        <h3 className="text-base font-bold text-cn-p-ink">{step.title}</h3>
        {step.description && (
          <p className="mt-1.5 mb-5 text-[13px] leading-relaxed text-cn-p-ink-2">
            {step.description}
          </p>
        )}
        {!step.description && <div className="mb-5" />}

        {isReview ? (
          <BrandKitWizardSummary steps={steps} answers={answers} onJumpToStep={goTo} />
        ) : (
          <BrandKitStepFields
            step={step}
            answers={answers}
            errors={errors}
            platforms={platforms}
            maxSocialAccounts={maxSocialAccounts}
            onChange={handleChange}
            disabled={isSubmitting}
          />
        )}
      </div>

      <div className="flex items-center justify-between gap-3 border-t border-cn-p-line px-5 py-4">
        <PortalButton
          variant="ghost"
          size="sm"
          onClick={handleBack}
          disabled={index === 0 || isSubmitting}
        >
          <ArrowLeft className="h-3.5 w-3.5" />
          Back
        </PortalButton>

        <span className="text-[11px] font-semibold text-cn-p-ink-2">
          Step {index + 1} of {order.length}
        </span>

        {isReview ? (
          <PortalButton size="sm" onClick={() => onSubmit(answers)} disabled={isSubmitting}>
            <Sparkles className="h-3.5 w-3.5" />
            {isSubmitting ? "Building..." : "Build my kit"}
          </PortalButton>
        ) : (
          <PortalButton size="sm" onClick={handleNext} disabled={isSubmitting}>
            Continue
            <ArrowRight className="h-3.5 w-3.5" />
          </PortalButton>
        )}
      </div>
    </PortalCard>
  );
}

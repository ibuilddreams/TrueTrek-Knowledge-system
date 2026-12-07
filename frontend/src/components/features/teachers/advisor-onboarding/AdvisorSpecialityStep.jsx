"use client";

import { useQuery } from "@tanstack/react-query";
import { getAdvisoryCategories } from "@/services/advisorOnboardingService";
import SkillsTagInput from "@/components/features/teachers/SkillsTagInput";
import {
  ERROR_CLASS,
  FIELD_CLASS,
  HINT_CLASS,
  LABEL_CLASS,
} from "../onboarding/fieldStyles";
import {
  AVAILABILITY_OPTIONS,
  MAX_ADVISORY_STATEMENT_LENGTH,
  MIN_ADVISORY_STATEMENT_LENGTH,
} from "@/constants/advisorOnboarding";
import { ADVISORY_CATEGORIES_QUERY_KEY } from "./queryKeys";

/**
 * Step 2 — the seat they are applying for, and what they can answer.
 *
 * **The specialities are fetched, not listed here.** They are derived
 * server-side from the live council roster
 * (`advisor_onboarding/categories.py` ← `advisor/council.py`), because a
 * student picks an advisor by topic on the homepage rail and an applicant is
 * choosing one of those seats — a second copy in the browser would be the one
 * that fell behind. While the list is loading the field holds whatever the
 * application already carries, so a draft reopened on a slow connection never
 * looks as though the answer was lost.
 *
 * `availability` is asked because a seat nobody can get a meeting with is
 * worse than an empty one: an admin approving somebody is deciding whether a
 * real calendar will appear behind the name.
 */
export default function AdvisorSpecialityStep({ form, errors, onChange, disabled }) {
  const statementLength = form.advisory_statement.trim().length;

  const {
    data: categories = [],
    isLoading: isLoadingCategories,
    isError: categoriesFailed,
    refetch: refetchCategories,
  } = useQuery({
    queryKey: ADVISORY_CATEGORIES_QUERY_KEY,
    queryFn: async () => (await getAdvisoryCategories())?.data?.categories || [],
    // The council changes rarely and this list is the same for everybody, so
    // it is not worth re-fetching between steps.
    staleTime: 10 * 60 * 1000,
  });

  // A saved answer is always offered, even before the list lands and even if
  // it has since left the roster — the alternative is a select that silently
  // shows nothing selected over a value the application really holds.
  const options = categories.includes(form.advisory_category)
    ? categories
    : [form.advisory_category, ...categories].filter(Boolean);

  return (
    <div className="space-y-5">
      <div>
        <label htmlFor="advisor-onboarding-category" className={LABEL_CLASS}>
          The speciality you are applying for <span className="text-cn-p-warn">*</span>
        </label>
        <select
          id="advisor-onboarding-category"
          value={form.advisory_category}
          onChange={(event) => onChange("advisory_category", event.target.value)}
          disabled={disabled || isLoadingCategories}
          className={`${FIELD_CLASS} cn-p-select`}
        >
          <option value="">
            {isLoadingCategories ? "Loading specialities..." : "Choose a speciality"}
          </option>
          {options.map((category) => (
            <option key={category} value={category}>
              {category}
            </option>
          ))}
        </select>
        {/* A failed fetch leaves an applicant with an empty dropdown and no
            way to finish the step, so it says so and offers the retry rather
            than looking like a list with nothing in it. The step's own
            refusal still applies underneath. */}
        {categoriesFailed && (
          <p className="mt-1.5 flex flex-wrap items-center gap-x-2 gap-y-1 text-xs text-cn-p-bad">
            We couldn&apos;t load the list of specialities.
            <button
              type="button"
              onClick={() => refetchCategories()}
              className="font-semibold text-cn-p-accent underline transition hover:text-cn-p-accent-hover"
            >
              Try again
            </button>
          </p>
        )}
        {errors.advisory_category ? (
          <p className={ERROR_CLASS}>{errors.advisory_category}</p>
        ) : (
          <p className={HINT_CLASS}>
            This is the seat students find you under. If none of them fits, pick
            &ldquo;Something else&rdquo; and describe it below.
          </p>
        )}
      </div>

      <div>
        <span className={LABEL_CLASS}>
          Topics you can take <span className="text-cn-p-warn">*</span>
        </span>
        <SkillsTagInput
          values={form.expertise}
          onChange={(values) => onChange("expertise", values)}
          disabled={disabled}
          error={errors.expertise}
        />
        <p className={HINT_CLASS}>
          The specific questions you can answer — &ldquo;NIL contracts&rdquo;,
          &ldquo;first tax return&rdquo;, &ldquo;coming back from a knee injury&rdquo;.
        </p>
      </div>

      <div>
        <label htmlFor="advisor-onboarding-statement" className={LABEL_CLASS}>
          How you would advise a young person <span className="text-cn-p-warn">*</span>
        </label>
        <textarea
          id="advisor-onboarding-statement"
          rows={7}
          maxLength={MAX_ADVISORY_STATEMENT_LENGTH}
          value={form.advisory_statement}
          onChange={(event) => onChange("advisory_statement", event.target.value)}
          disabled={disabled}
          placeholder="A sixteen-year-old brings you a contract they have been asked to sign this week. What do you actually say to them, and what do you send them away to do?"
          className={`${FIELD_CLASS} resize-none`}
        />
        <div className="flex items-start justify-between gap-3">
          {errors.advisory_statement ? (
            <p className={ERROR_CLASS}>{errors.advisory_statement}</p>
          ) : (
            <p className={HINT_CLASS}>
              At least {MIN_ADVISORY_STATEMENT_LENGTH} characters. This is the part
              reviewers read most closely.
            </p>
          )}
          <p
            className={`mt-1.5 shrink-0 text-[11px] ${statementLength >= MIN_ADVISORY_STATEMENT_LENGTH ? "text-cn-p-accent" : "text-cn-p-ink-2"}`}
          >
            {statementLength}/{MIN_ADVISORY_STATEMENT_LENGTH}
          </p>
        </div>
      </div>

      <div>
        <label htmlFor="advisor-onboarding-availability" className={LABEL_CLASS}>
          How much time you can give <span className="text-cn-p-warn">*</span>
        </label>
        <select
          id="advisor-onboarding-availability"
          value={form.availability}
          onChange={(event) => onChange("availability", event.target.value)}
          disabled={disabled}
          className={`${FIELD_CLASS} cn-p-select`}
        >
          <option value="">Choose roughly how much</option>
          {AVAILABILITY_OPTIONS.map((option) => (
            <option key={option.value} value={option.value}>
              {option.label}
            </option>
          ))}
        </select>
        {errors.availability ? (
          <p className={ERROR_CLASS}>{errors.availability}</p>
        ) : (
          <p className={HINT_CLASS}>
            A rough band, not a promise. You set your actual bookable hours in your
            portal once you are approved, and you can change them whenever you like.
          </p>
        )}
      </div>
    </div>
  );
}

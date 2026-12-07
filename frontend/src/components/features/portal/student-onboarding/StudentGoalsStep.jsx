"use client";

import { useStudentOnboardingOptions } from "@/hooks/useStudentOnboardingOptions";
import SkillsTagInput from "@/components/features/teachers/SkillsTagInput";
import {
  ERROR_CLASS,
  FIELD_CLASS,
  HINT_CLASS,
  LABEL_CLASS,
} from "@/components/features/teachers/onboarding/fieldStyles";
import {
  COMMITMENT_OPTIONS,
  MAX_GOALS,
  MAX_PERSONAL_STATEMENT_LENGTH,
  MIN_PERSONAL_STATEMENT_LENGTH,
} from "@/constants/studentOnboarding";
import OptionsLoadError from "./OptionsLoadError";

/**
 * Step 3 — why the applicant is here.
 *
 * **The pathways are fetched, not listed here.** They are the published
 * catalog's own names, served by `/student-onboarding/options/`, because a
 * pathway the client publishes has to become applicable without a frontend
 * release — a second copy in the browser would be the one that fell behind.
 *
 * **"I'm not sure yet" is a real answer and it is the last option on purpose.**
 * A ten-year-old applying to the Cool Nerdz academy has no view on which of
 * nine bundles they want, and an application that forced one would collect a
 * guess and then recommend against it. The questionnaire that actually picks a
 * pathway runs after approval; this question is only ever context for the
 * person reading.
 *
 * `weekly_commitment` is read as context rather than as a bar — a student with
 * an hour a week is not a worse applicant, and nothing on the server compares
 * the answer against anything. The hint says so, because a question about time
 * with no reassurance beside it invites somebody to overpromise.
 */
export default function StudentGoalsStep({ form, errors, onChange, disabled }) {
  const { interests, isLoading, isError, refetch } = useStudentOnboardingOptions();

  const statementLength = form.personal_statement.trim().length;

  // A saved answer is always offered, even before the list lands and even if
  // the pathway has since been unpublished — the alternative is a select that
  // silently shows nothing selected over a value the application really holds.
  const options = interests.includes(form.interest_pathway)
    ? interests
    : [form.interest_pathway, ...interests].filter(Boolean);

  return (
    <div className="space-y-5">
      <div>
        <label htmlFor="student-onboarding-interest" className={LABEL_CLASS}>
          What you&apos;re hoping to work on <span className="text-cn-p-warn">*</span>
        </label>
        <select
          id="student-onboarding-interest"
          value={form.interest_pathway}
          onChange={(event) => onChange("interest_pathway", event.target.value)}
          disabled={disabled || isLoading}
          className={`${FIELD_CLASS} cn-p-select`}
        >
          <option value="">
            {isLoading ? "Loading pathways..." : "Choose a pathway"}
          </option>
          {options.map((interest) => (
            <option key={interest} value={interest}>
              {interest}
            </option>
          ))}
        </select>
        {isError && <OptionsLoadError label="pathways" onRetry={refetch} />}
        {errors.interest_pathway ? (
          <p className={ERROR_CLASS}>{errors.interest_pathway}</p>
        ) : (
          <p className={HINT_CLASS}>
            Not sure? Pick the last option. You&apos;ll be asked properly once
            you&apos;re in, and nothing here locks you to one pathway.
          </p>
        )}
      </div>

      <div>
        <span className={LABEL_CLASS}>
          Your goals <span className="text-cn-p-warn">*</span>
        </span>
        <SkillsTagInput
          values={form.goals}
          onChange={(values) => onChange("goals", values)}
          disabled={disabled}
          error={errors.goals}
          max={MAX_GOALS}
          noun="goals"
          placeholder="e.g. Get recruited, Start a business, Handle my own money"
          ariaLabel="Add a goal"
        />
        <p className={HINT_CLASS}>
          A few words each. What you&apos;d like to be able to do by the end of
          this year.
        </p>
      </div>

      <div>
        <label htmlFor="student-onboarding-statement" className={LABEL_CLASS}>
          Why you&apos;re applying <span className="text-cn-p-warn">*</span>
        </label>
        <textarea
          id="student-onboarding-statement"
          rows={7}
          maxLength={MAX_PERSONAL_STATEMENT_LENGTH}
          value={form.personal_statement}
          onChange={(event) => onChange("personal_statement", event.target.value)}
          disabled={disabled}
          placeholder="What made you want to join? What's something you've run into that you'd like to be better at handling?"
          className={`${FIELD_CLASS} resize-none`}
        />
        <div className="flex items-start justify-between gap-3">
          {errors.personal_statement ? (
            <p className={ERROR_CLASS}>{errors.personal_statement}</p>
          ) : (
            <p className={HINT_CLASS}>
              At least {MIN_PERSONAL_STATEMENT_LENGTH} characters. This is the
              part we read most closely — write it yourself, in your own words.
            </p>
          )}
          <p
            className={`mt-1.5 shrink-0 text-[11px] ${statementLength >= MIN_PERSONAL_STATEMENT_LENGTH ? "text-cn-p-accent" : "text-cn-p-ink-2"}`}
          >
            {statementLength}/{MIN_PERSONAL_STATEMENT_LENGTH}
          </p>
        </div>
      </div>

      <div>
        <label htmlFor="student-onboarding-commitment" className={LABEL_CLASS}>
          How much time you can give each week{" "}
          <span className="text-cn-p-warn">*</span>
        </label>
        <select
          id="student-onboarding-commitment"
          value={form.weekly_commitment}
          onChange={(event) => onChange("weekly_commitment", event.target.value)}
          disabled={disabled}
          className={`${FIELD_CLASS} cn-p-select`}
        >
          <option value="">Choose roughly how much</option>
          {COMMITMENT_OPTIONS.map((option) => (
            <option key={option.value} value={option.value}>
              {option.label}
            </option>
          ))}
        </select>
        {errors.weekly_commitment ? (
          <p className={ERROR_CLASS}>{errors.weekly_commitment}</p>
        ) : (
          <p className={HINT_CLASS}>
            A rough idea, not a promise — and an hour a week is a perfectly
            good answer. Nobody is turned down for this.
          </p>
        )}
      </div>
    </div>
  );
}

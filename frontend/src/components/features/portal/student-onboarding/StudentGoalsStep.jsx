"use client";

import { useStudentOnboardingOptions } from "@/hooks/useStudentOnboardingOptions";
import {
  ERROR_CLASS,
  FIELD_CLASS,
  HINT_CLASS,
  LABEL_CLASS,
} from "@/components/features/teachers/onboarding/fieldStyles";
import {
  APPLICATION_REASON_OPTIONS,
  COMMITMENT_OPTIONS,
  GOAL_OPTIONS,
  MAX_GOALS,
} from "@/constants/studentOnboarding";
import OptionsLoadError from "./OptionsLoadError";
import StudentGoalsPicker from "./StudentGoalsPicker";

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
 * **The goals and the reason are both picked from a list** (Dec 2026). The
 * goals were a free-text tag input, which collected one spelling of the same
 * goal per applicant and nothing a reviewer could read across; the reason was
 * a hundred-character essay, which is the right question for an adult
 * professional and the wrong one for a nine-year-old on a phone — it turned
 * "why are you here" into a writing test that selected for applicants who are
 * already good at writing. `about` on step one is still where somebody writes
 * in their own words. Both lists still offer a saved answer that is no longer
 * on them, for the same reason the pathway select does.
 *
 * `weekly_commitment` is read as context rather than as a bar — a student with
 * an hour a week is not a worse applicant, and nothing on the server compares
 * the answer against anything. The hint says so, because a question about time
 * with no reassurance beside it invites somebody to overpromise.
 */
export default function StudentGoalsStep({ form, errors, onChange, disabled }) {
  const { interests, isLoading, isError, refetch } = useStudentOnboardingOptions();

  // A saved answer is always offered, even before the list lands and even if
  // the pathway has since been unpublished — the alternative is a select that
  // silently shows nothing selected over a value the application really holds.
  const options = interests.includes(form.interest_pathway)
    ? interests
    : [form.interest_pathway, ...interests].filter(Boolean);

  // The same rule for the reason. An application drafted before this was a
  // dropdown holds a paragraph, which is offered as its own option rather
  // than thrown away — truncated in the list only, never in what is saved.
  const savedReason = form.personal_statement.trim();
  const reasonOptions = APPLICATION_REASON_OPTIONS.includes(savedReason)
    ? APPLICATION_REASON_OPTIONS.map((reason) => ({ value: reason, label: reason }))
    : [
        ...(savedReason
          ? [
              {
                value: savedReason,
                label:
                  savedReason.length > 80
                    ? `${savedReason.slice(0, 80)}…`
                    : savedReason,
              },
            ]
          : []),
        ...APPLICATION_REASON_OPTIONS.map((reason) => ({
          value: reason,
          label: reason,
        })),
      ];

  // And for the goals, so a goal typed into the old tag input survives.
  const goalOptions = [
    ...GOAL_OPTIONS,
    ...form.goals.filter((goal) => !GOAL_OPTIONS.includes(goal)),
  ];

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
        <span id="student-onboarding-goals-label" className={LABEL_CLASS}>
          Your goals <span className="text-cn-p-warn">*</span>
        </span>
        <StudentGoalsPicker
          values={form.goals}
          options={goalOptions}
          onChange={(values) => onChange("goals", values)}
          disabled={disabled}
          error={errors.goals}
          max={MAX_GOALS}
          labelId="student-onboarding-goals-label"
        />
        <p className={HINT_CLASS}>
          Pick up to {MAX_GOALS} — what you&apos;d like to be able to do by the
          end of this year. You can take any of them back off.
        </p>
      </div>

      <div>
        <label htmlFor="student-onboarding-statement" className={LABEL_CLASS}>
          Why you&apos;re applying <span className="text-cn-p-warn">*</span>
        </label>
        <select
          id="student-onboarding-statement"
          value={form.personal_statement}
          onChange={(event) => onChange("personal_statement", event.target.value)}
          disabled={disabled}
          className={`${FIELD_CLASS} cn-p-select`}
        >
          <option value="">Choose the closest one</option>
          {reasonOptions.map((reason) => (
            <option key={reason.value} value={reason.value}>
              {reason.label}
            </option>
          ))}
        </select>
        {errors.personal_statement ? (
          <p className={ERROR_CLASS}>{errors.personal_statement}</p>
        ) : (
          <p className={HINT_CLASS}>
            Pick whichever is nearest. If none of them is quite it, the
            &ldquo;About you&rdquo; box on the first step is where to say so in
            your own words.
          </p>
        )}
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

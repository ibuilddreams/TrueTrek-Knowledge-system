"use client";

import { X } from "lucide-react";
import {
  ERROR_CLASS,
  FIELD_CLASS,
} from "@/components/features/teachers/onboarding/fieldStyles";

/**
 * Picking goals from a list, rather than typing them.
 *
 * **This replaced `SkillsTagInput` on the student application** (Dec 2026),
 * and the reason is what free text produced: one spelling of the same goal
 * per applicant ("get recruited", "Recruiting", "D1 offer"), nothing a
 * reviewer could read across a queue with, and nothing the catalog could ever
 * match a pathway against. The list is `GOAL_OPTIONS`, which spans the six
 * audiences this catalog is written for.
 *
 * A dropdown that *adds* rather than a multi-select, because what the
 * applicant ends up with is an ordered handful they can see and take back —
 * a native multiple-select on a phone is a scroll list with no record of
 * what is chosen, and this question's answer is read back on the review step.
 *
 * **A goal already saved that is no longer on the list is kept and still
 * removable**, the rule every other select on this wizard follows: an
 * application filled in before this change must not quietly lose what it was
 * given.
 */
export default function StudentGoalsPicker({
  values = [],
  options = [],
  onChange,
  disabled = false,
  error,
  max,
  labelId,
}) {
  const isFull = values.length >= max;
  const available = options.filter((option) => !values.includes(option));

  const add = (goal) => {
    if (!goal || isFull || values.includes(goal)) return;
    onChange([...values, goal]);
  };

  const remove = (goal) => onChange(values.filter((entry) => entry !== goal));

  return (
    <div className="space-y-3">
      {values.length > 0 && (
        <ul className="m-0 flex list-none flex-wrap gap-2 p-0">
          {values.map((goal) => (
            <li key={goal}>
              <span className="inline-flex items-center gap-1.5 rounded-full border border-cn-p-accent-soft bg-cn-p-soft py-1 pr-1 pl-3 text-xs text-cn-p-soft-ink">
                {goal}
                <button
                  type="button"
                  onClick={() => remove(goal)}
                  disabled={disabled}
                  aria-label={`Remove ${goal}`}
                  title={`Remove ${goal}`}
                  className="grid h-5 w-5 place-items-center rounded-full text-cn-p-soft-ink transition hover:bg-cn-p-card hover:text-cn-p-warn disabled:opacity-60"
                >
                  <X className="h-3 w-3" />
                </button>
              </span>
            </li>
          ))}
        </ul>
      )}

      <label htmlFor="student-onboarding-goal-add" className="sr-only">
        Add a goal
      </label>
      <select
        id="student-onboarding-goal-add"
        aria-labelledby={labelId}
        // Always back to the prompt: this select is an "add" control rather
        // than a field holding a value, and leaving the last pick showing
        // would read as one more selected goal than there are.
        value=""
        onChange={(event) => {
          add(event.target.value);
          event.target.value = "";
        }}
        disabled={disabled || isFull || available.length === 0}
        className={`${FIELD_CLASS} cn-p-select`}
      >
        <option value="">
          {isFull
            ? `That's ${max} — remove one to add another`
            : available.length === 0
              ? "You've picked them all"
              : "Add a goal..."}
        </option>
        {available.map((option) => (
          <option key={option} value={option}>
            {option}
          </option>
        ))}
      </select>

      {error && <p className={ERROR_CLASS}>{error}</p>}
    </div>
  );
}

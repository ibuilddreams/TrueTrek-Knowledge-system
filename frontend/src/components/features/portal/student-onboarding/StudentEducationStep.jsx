"use client";

import { useStudentOnboardingOptions } from "@/hooks/useStudentOnboardingOptions";
import {
  ERROR_CLASS,
  FIELD_CLASS,
  HINT_CLASS,
  LABEL_CLASS,
} from "@/components/features/teachers/onboarding/fieldStyles";
import {
  FOCUS_OPTIONS,
  NOT_IN_SCHOOL,
  SCHOOL_TYPE_OPTIONS,
  graduationYearOptions,
} from "@/constants/studentOnboarding";
import OptionsLoadError from "./OptionsLoadError";

/**
 * Step 2 — where the applicant studies.
 *
 * **The grades are fetched, not listed here.** They are `courses/grades.py`'
 * own axis, served by `/student-onboarding/options/`, so a student's answer
 * and a course's `grade_min`/`grade_max` are the same integers — a reviewer
 * reading "Grade 7" and the curriculum filter offering "Grade 7" mean the same
 * thing, and nothing has to be translated between them later. It is also why
 * the list runs past school: Undergraduate, Graduate School and Adult are
 * grade *levels* as this catalog means the word, and the Cool Nerdz academy
 * really does publish for all three.
 *
 * **The finishing year and the focus are dropdowns** (Dec 2026) rather than a
 * number field and a free-text box. The year had to be typed into a `number`
 * input, which on a phone is a keypad and four chances to mistype a decade;
 * the focus collected one spelling of "basketball" per applicant and nothing
 * anybody could read across. Both still accept an answer that is not on their
 * list — an application filled in before this change keeps what it was given,
 * for the same reason the grade select offers a saved grade.
 *
 * **"Not in school right now" is a real answer and it changes the step.** A
 * catalog whose Adult band is career pivots, redundancy and retirement
 * (CN-601…) has applicants for whom "which school?" has no honest answer, so
 * choosing it hides the question rather than leaving somebody to invent one —
 * and the wizard clears any name already typed, so a reviewer never reads a
 * school beside "not in school".
 */
export default function StudentEducationStep({ form, errors, onChange, disabled }) {
  const { grades, isLoading, isError, refetch } = useStudentOnboardingOptions();

  const notInSchool = form.school_type === NOT_IN_SCHOOL;

  // A saved answer is always offered, even before the list lands — the
  // alternative is a select that silently shows nothing selected over a value
  // the application really holds.
  const savedGrade = form.grade_level === "" ? null : Number(form.grade_level);
  const options =
    savedGrade === null || grades.some((entry) => entry.value === savedGrade)
      ? grades
      : [{ value: savedGrade, label: `Grade ${savedGrade}` }, ...grades];

  // The same rule for the two new dropdowns: a saved answer is always
  // offered, so an application filled in before either existed never shows a
  // select with nothing selected over a value it really holds.
  const savedYear = Number(form.expected_graduation_year);
  const yearList = graduationYearOptions();
  const years =
    form.expected_graduation_year && !yearList.includes(savedYear)
      ? [savedYear, ...yearList]
      : yearList;

  const focusOptions = FOCUS_OPTIONS.includes(form.current_focus)
    ? FOCUS_OPTIONS
    : [form.current_focus, ...FOCUS_OPTIONS].filter(Boolean);

  return (
    <div className="space-y-5">
      <div>
        <label htmlFor="student-onboarding-school-type" className={LABEL_CLASS}>
          What kind of school <span className="text-cn-p-warn">*</span>
        </label>
        <select
          id="student-onboarding-school-type"
          value={form.school_type}
          onChange={(event) => onChange("school_type", event.target.value)}
          disabled={disabled}
          className={`${FIELD_CLASS} cn-p-select`}
        >
          <option value="">Choose one</option>
          {SCHOOL_TYPE_OPTIONS.map((option) => (
            <option key={option.value} value={option.value}>
              {option.label}
            </option>
          ))}
        </select>
        {errors.school_type ? (
          <p className={ERROR_CLASS}>{errors.school_type}</p>
        ) : (
          <p className={HINT_CLASS}>
            Homeschooled and &ldquo;not in school right now&rdquo; are both
            fine answers — plenty of people here are one or the other.
          </p>
        )}
      </div>

      {!notInSchool && (
        <div>
          <label htmlFor="student-onboarding-school-name" className={LABEL_CLASS}>
            School name <span className="text-cn-p-warn">*</span>
          </label>
          <input
            id="student-onboarding-school-name"
            type="text"
            maxLength={200}
            value={form.school_name}
            onChange={(event) => onChange("school_name", event.target.value)}
            disabled={disabled}
            placeholder="e.g. Westview High School"
            className={FIELD_CLASS}
          />
          {errors.school_name ? (
            <p className={ERROR_CLASS}>{errors.school_name}</p>
          ) : (
            <p className={HINT_CLASS}>
              Whatever it says on your report card. If you&apos;re
              homeschooled, your program&apos;s name is fine.
            </p>
          )}
        </div>
      )}

      <div className="grid gap-5 sm:grid-cols-2">
        <div>
          <label htmlFor="student-onboarding-grade" className={LABEL_CLASS}>
            Grade or level <span className="text-cn-p-warn">*</span>
          </label>
          <select
            id="student-onboarding-grade"
            value={form.grade_level}
            onChange={(event) => onChange("grade_level", event.target.value)}
            disabled={disabled || isLoading}
            className={`${FIELD_CLASS} cn-p-select`}
          >
            <option value="">
              {isLoading ? "Loading levels..." : "Choose your level"}
            </option>
            {options.map((option) => (
              <option key={option.value} value={option.value}>
                {option.label}
              </option>
            ))}
          </select>
          {isError && <OptionsLoadError label="levels" onRetry={refetch} />}
          {errors.grade_level ? (
            <p className={ERROR_CLASS}>{errors.grade_level}</p>
          ) : (
            <p className={HINT_CLASS}>
              This is how courses are matched to you, so pick the level
              you&apos;re at now.
            </p>
          )}
        </div>

        <div>
          <label htmlFor="student-onboarding-graduation" className={LABEL_CLASS}>
            When you expect to finish
          </label>
          <select
            id="student-onboarding-graduation"
            value={form.expected_graduation_year}
            onChange={(event) =>
              onChange("expected_graduation_year", event.target.value)
            }
            disabled={disabled}
            className={`${FIELD_CLASS} cn-p-select`}
          >
            <option value="">Not sure yet</option>
            {years.map((year) => (
              <option key={year} value={String(year)}>
                {year}
              </option>
            ))}
          </select>
          {errors.expected_graduation_year ? (
            <p className={ERROR_CLASS}>{errors.expected_graduation_year}</p>
          ) : (
            <p className={HINT_CLASS}>
              The year, if you know it. &ldquo;Not sure yet&rdquo; is fine.
            </p>
          )}
        </div>
      </div>

      <div>
        <label htmlFor="student-onboarding-focus" className={LABEL_CLASS}>
          What you&apos;re focused on
        </label>
        <select
          id="student-onboarding-focus"
          value={form.current_focus}
          onChange={(event) => onChange("current_focus", event.target.value)}
          disabled={disabled}
          className={`${FIELD_CLASS} cn-p-select`}
        >
          <option value="">Choose what fits best</option>
          {focusOptions.map((option) => (
            <option key={option} value={option}>
              {option}
            </option>
          ))}
        </select>
        {errors.current_focus ? (
          <p className={ERROR_CLASS}>{errors.current_focus}</p>
        ) : (
          <p className={HINT_CLASS}>
            Optional. Pick the closest one — &ldquo;Something else&rdquo; is at
            the bottom and is a real answer.
          </p>
        )}
      </div>
    </div>
  );
}

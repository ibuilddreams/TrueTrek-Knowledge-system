"use client";

import { Info } from "lucide-react";
import {
  ERROR_CLASS,
  FIELD_CLASS,
  HINT_CLASS,
  LABEL_CLASS,
} from "@/components/features/teachers/onboarding/fieldStyles";
import {
  AGE_OF_MAJORITY,
  COUNTRY_OPTIONS,
  MAX_ABOUT_LENGTH,
  MIN_ABOUT_LENGTH,
  stateOptions,
} from "@/constants/studentOnboarding";
import PhoneNumberField from "@/components/ui/PhoneNumberField";

/**
 * Step 1 — who the applicant is.
 *
 * **The date of birth is the load-bearing field on the whole application**,
 * and that is why it leads rather than sitting among the contact details:
 * `missing_requirements` asks for a parent or guardian on the strength of the
 * answer, and the rest of the application reads differently depending on it.
 * The note underneath says so plainly rather than letting the guardian step
 * surprise somebody three screens later — and it updates as soon as a date is
 * typed, so an applicant can see which of the two answers they are giving.
 *
 * A phone number is optional throughout. Plenty of the applicants this catalog
 * is written for do not have one of their own, and the guardian's number on
 * step four is the one the team would actually ring. What is checked is only
 * the shape of one somebody did type — see `PhoneNumberField`, which renders
 * the `+1` rather than asking for it, takes ten digits and no more, and
 * groups them as they are typed.
 *
 * The country is a dropdown rather than free text (Dec 2026) and currently
 * offers one answer: this programme licenses to US schools, and every surface
 * around it — the clock, the phone rule, the licensing page — is written for
 * that country. The state beside it is the same list the store checkout
 * offers (`data/usStates.js`), and it is asked for the reason the country is:
 * what a young person is pointed at about school, work and money turns on
 * where they are, and "Georgia" typed into a free-text box is not something a
 * reviewer can read a queue by. It is optional, unlike the country — a state
 * narrows the answer rather than deciding it, and nobody's application should
 * stop being submittable because a field appeared underneath it.
 *
 * A saved answer that is not on either list is still offered, so an
 * application filled in before the dropdowns existed never silently shows
 * nothing selected.
 */
export default function StudentProfileStep({
  form,
  errors,
  onChange,
  disabled,
  isMinor,
}) {
  const aboutLength = form.about.trim().length;

  // A saved answer is always offered, even one no longer on the list — the
  // alternative is a select that silently shows nothing selected over a
  // country the application really holds. The same rule the grade and pathway
  // selects follow.
  const countries = COUNTRY_OPTIONS.includes(form.country)
    ? COUNTRY_OPTIONS
    : [form.country, ...COUNTRY_OPTIONS].filter(Boolean);

  return (
    <div className="space-y-5">
      <div>
        <label htmlFor="student-onboarding-dob" className={LABEL_CLASS}>
          Date of birth <span className="text-cn-p-warn">*</span>
        </label>
        <input
          id="student-onboarding-dob"
          type="date"
          value={form.date_of_birth}
          onChange={(event) => onChange("date_of_birth", event.target.value)}
          disabled={disabled}
          className={FIELD_CLASS}
        />
        {errors.date_of_birth ? (
          <p className={ERROR_CLASS}>{errors.date_of_birth}</p>
        ) : (
          <p className={HINT_CLASS}>
            This decides whether we need a parent or guardian on your
            application.
          </p>
        )}
      </div>

      {form.date_of_birth && !errors.date_of_birth && (
        <div className="flex items-start gap-3 rounded-xl border border-cn-p-line bg-cn-p-page p-4">
          <Info className="mt-0.5 h-4 w-4 shrink-0 text-cn-p-accent" />
          <p className="text-[13px] leading-relaxed font-light text-cn-p-ink-2">
            {isMinor ? (
              <>
                You&apos;re under {AGE_OF_MAJORITY}, so step four will ask for a
                parent or guardian we can reach. Everyone under{" "}
                {AGE_OF_MAJORITY} needs one — it isn&apos;t a sign anything is
                wrong with your application.
              </>
            ) : (
              <>
                You&apos;re {AGE_OF_MAJORITY} or over, so step four is optional
                for you. You can still add somebody if you&apos;d like them kept
                in the loop.
              </>
            )}
          </p>
        </div>
      )}

      <div>
        <label htmlFor="student-onboarding-about" className={LABEL_CLASS}>
          About you <span className="text-cn-p-warn">*</span>
        </label>
        <textarea
          id="student-onboarding-about"
          rows={5}
          maxLength={MAX_ABOUT_LENGTH}
          value={form.about}
          onChange={(event) => onChange("about", event.target.value)}
          disabled={disabled}
          placeholder="What you're into, what you spend your time on, anything you want us to know about you."
          className={`${FIELD_CLASS} resize-none`}
        />
        <div className="flex items-start justify-between gap-3">
          {errors.about ? (
            <p className={ERROR_CLASS}>{errors.about}</p>
          ) : (
            <p className={HINT_CLASS}>
              A couple of sentences is plenty — at least {MIN_ABOUT_LENGTH}{" "}
              characters.
            </p>
          )}
          <p
            className={`mt-1.5 shrink-0 text-[11px] ${aboutLength >= MIN_ABOUT_LENGTH ? "text-cn-p-accent" : "text-cn-p-ink-2"}`}
          >
            {aboutLength}/{MIN_ABOUT_LENGTH}
          </p>
        </div>
      </div>

      <div className="grid gap-5 sm:grid-cols-2">
        <div>
          <label htmlFor="student-onboarding-country" className={LABEL_CLASS}>
            Country <span className="text-cn-p-warn">*</span>
          </label>
          <select
            id="student-onboarding-country"
            value={form.country}
            onChange={(event) => onChange("country", event.target.value)}
            disabled={disabled}
            className={`${FIELD_CLASS} cn-p-select`}
          >
            <option value="">Choose your country</option>
            {countries.map((country) => (
              <option key={country} value={country}>
                {country}
              </option>
            ))}
          </select>
          {errors.country ? (
            <p className={ERROR_CLASS}>{errors.country}</p>
          ) : (
            <p className={HINT_CLASS}>
              Rules about money, school and work differ by country, so this
              changes what you&apos;re pointed at.
            </p>
          )}
        </div>

        <div>
          <label htmlFor="student-onboarding-state" className={LABEL_CLASS}>
            State
          </label>
          <select
            id="student-onboarding-state"
            value={form.state}
            onChange={(event) => onChange("state", event.target.value)}
            disabled={disabled}
            className={`${FIELD_CLASS} cn-p-select`}
          >
            <option value="">Choose your state</option>
            {stateOptions(form.state).map((option) => (
              <option key={option.value} value={option.value}>
                {option.label}
              </option>
            ))}
          </select>
          {errors.state && <p className={ERROR_CLASS}>{errors.state}</p>}
        </div>

        <div>
          <label htmlFor="student-onboarding-city" className={LABEL_CLASS}>
            City or town
          </label>
          <input
            id="student-onboarding-city"
            type="text"
            maxLength={100}
            value={form.city}
            onChange={(event) => onChange("city", event.target.value)}
            disabled={disabled}
            placeholder="e.g. Atlanta"
            className={FIELD_CLASS}
          />
          {errors.city && <p className={ERROR_CLASS}>{errors.city}</p>}
        </div>
      </div>

      <PhoneNumberField
        id="student-onboarding-phone"
        label="Your phone number"
        value={form.phone_number}
        onChange={(next) => onChange("phone_number", next)}
        disabled={disabled}
        error={errors.phone_number}
        hint="Optional, and fine to leave blank if you don't have your own. If you add a parent or guardian, theirs is the number we'd use."
      />
    </div>
  );
}

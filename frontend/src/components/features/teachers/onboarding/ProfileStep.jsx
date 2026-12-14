"use client";

import { APP_TIME_ZONE_LABEL } from "@/lib/datetime";
import {
  ERROR_CLASS,
  FIELD_CLASS,
  HINT_CLASS,
  LABEL_CLASS,
} from "./fieldStyles";
import {
  COUNTRY_OPTIONS,
  MAX_BIO_LENGTH,
  MIN_BIO_LENGTH,
  QUALIFICATION_OPTIONS,
  stateOptions,
} from "@/constants/teacherOnboarding";

/**
 * Step 1 — who the applicant is professionally. These are the fields an admin
 * reads first, and the ones that pre-fill the public instructor profile once
 * the application is approved.
 *
 * The country and state are asked here exactly as the student application
 * asks them, from the same list (`data/usStates.js`): the country is required
 * and currently offers one answer, since this programme licenses to US
 * schools; the state narrows it and is optional. A saved answer that is no
 * longer on either list is still offered, so an application drafted before
 * these fields existed never shows nothing selected over an answer it holds.
 *
 * **Neither of them is a timezone**, and the note under the country says so.
 * Every time this platform shows — live classes, deadlines and an advisor's
 * availability windows — is written on one clock, US Eastern
 * (`lib/datetime.js`), so a teacher in Karachi and a student in Atlanta read
 * the same "5:00 PM ET". A per-person zone is what would put the two of them
 * on different numbers for the same hour.
 */
export default function ProfileStep({ form, errors, onChange, disabled }) {
  const bioLength = form.bio.trim().length;

  // A saved answer is always offered, even one no longer on the list — the
  // alternative is a select silently showing nothing over a country the
  // application really holds.
  const countries = COUNTRY_OPTIONS.includes(form.country)
    ? COUNTRY_OPTIONS
    : [form.country, ...COUNTRY_OPTIONS].filter(Boolean);

  return (
    <div className="space-y-5">
      <div>
        <label htmlFor="onboarding-headline" className={LABEL_CLASS}>
          Professional headline <span className="text-cn-p-warn">*</span>
        </label>
        <input
          id="onboarding-headline"
          type="text"
          maxLength={120}
          value={form.headline}
          onChange={(event) => onChange("headline", event.target.value)}
          disabled={disabled}
          placeholder="e.g. Secondary mathematics teacher and exam coach"
          className={FIELD_CLASS}
        />
        {errors.headline ? (
          <p className={ERROR_CLASS}>{errors.headline}</p>
        ) : (
          <p className={HINT_CLASS}>One line students see under your name.</p>
        )}
      </div>

      <div>
        <label htmlFor="onboarding-bio" className={LABEL_CLASS}>
          About you <span className="text-cn-p-warn">*</span>
        </label>
        <textarea
          id="onboarding-bio"
          rows={6}
          maxLength={MAX_BIO_LENGTH}
          value={form.bio}
          onChange={(event) => onChange("bio", event.target.value)}
          disabled={disabled}
          placeholder="Where you have taught, what you have taught, and who you have taught it to."
          className={`${FIELD_CLASS} resize-none`}
        />
        <div className="flex items-start justify-between gap-3">
          {errors.bio ? (
            <p className={ERROR_CLASS}>{errors.bio}</p>
          ) : (
            <p className={HINT_CLASS}>At least {MIN_BIO_LENGTH} characters.</p>
          )}
          <p
            className={`text-[11px] mt-1.5 shrink-0 ${ bioLength >= MIN_BIO_LENGTH ? "text-cn-p-accent" : "text-cn-p-ink-2" }`}
          >
            {bioLength}/{MIN_BIO_LENGTH}
          </p>
        </div>
      </div>

      <div className="grid gap-5 sm:grid-cols-2">
        <div>
          <label htmlFor="onboarding-country" className={LABEL_CLASS}>
            Country <span className="text-cn-p-warn">*</span>
          </label>
          <select
            id="onboarding-country"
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
              So the team knows where you are. Class and meeting times are
              always Eastern ({APP_TIME_ZONE_LABEL}) whatever you answer here.
            </p>
          )}
        </div>

        <div>
          <label htmlFor="onboarding-state" className={LABEL_CLASS}>
            State
          </label>
          <select
            id="onboarding-state"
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
          {errors.state ? (
            <p className={ERROR_CLASS}>{errors.state}</p>
          ) : (
            <p className={HINT_CLASS}>Optional.</p>
          )}
        </div>
      </div>

      <div className="grid gap-5 sm:grid-cols-2">
        <div>
          <label htmlFor="onboarding-qualification" className={LABEL_CLASS}>
            Highest qualification <span className="text-cn-p-warn">*</span>
          </label>
          <select
            id="onboarding-qualification"
            value={form.highest_qualification}
            onChange={(event) => onChange("highest_qualification", event.target.value)}
            disabled={disabled}
            className={`${FIELD_CLASS} cn-p-select`}
          >
            <option value="">Select a qualification</option>
            {QUALIFICATION_OPTIONS.map((option) => (
              <option key={option.value} value={option.value}>
                {option.label}
              </option>
            ))}
          </select>
          {errors.highest_qualification && (
            <p className={ERROR_CLASS}>{errors.highest_qualification}</p>
          )}
        </div>

        <div>
          <label htmlFor="onboarding-experience" className={LABEL_CLASS}>
            Years of teaching experience <span className="text-cn-p-warn">*</span>
          </label>
          <input
            id="onboarding-experience"
            type="number"
            min={0}
            max={70}
            inputMode="numeric"
            value={form.years_of_experience}
            onChange={(event) => onChange("years_of_experience", event.target.value)}
            disabled={disabled}
            placeholder="0"
            className={FIELD_CLASS}
          />
          {errors.years_of_experience && (
            <p className={ERROR_CLASS}>{errors.years_of_experience}</p>
          )}
        </div>
      </div>

      <div className="grid gap-5 sm:grid-cols-2">
        <div>
          <label htmlFor="onboarding-linkedin" className={LABEL_CLASS}>
            LinkedIn
          </label>
          <input
            id="onboarding-linkedin"
            type="url"
            value={form.linkedin_url}
            onChange={(event) => onChange("linkedin_url", event.target.value)}
            disabled={disabled}
            placeholder="https://linkedin.com/in/you"
            className={FIELD_CLASS}
          />
          {errors.linkedin_url && <p className={ERROR_CLASS}>{errors.linkedin_url}</p>}
        </div>

        <div>
          <label htmlFor="onboarding-portfolio" className={LABEL_CLASS}>
            Website or portfolio
          </label>
          <input
            id="onboarding-portfolio"
            type="url"
            value={form.portfolio_url}
            onChange={(event) => onChange("portfolio_url", event.target.value)}
            disabled={disabled}
            placeholder="https://yoursite.com"
            className={FIELD_CLASS}
          />
          {errors.portfolio_url && <p className={ERROR_CLASS}>{errors.portfolio_url}</p>}
        </div>
      </div>

      <div>
        <label htmlFor="onboarding-public-video" className={LABEL_CLASS}>
          A video of you teaching
        </label>
        <input
          id="onboarding-public-video"
          type="url"
          value={form.public_video_url}
          onChange={(event) => onChange("public_video_url", event.target.value)}
          disabled={disabled}
          placeholder="https://youtu.be/a-lesson-you-taught"
          className={FIELD_CLASS}
        />
        {errors.public_video_url ? (
          <p className={ERROR_CLASS}>{errors.public_video_url}</p>
        ) : (
          <p className={HINT_CLASS}>
            Optional, and this one is public — it goes on your instructor profile once you
            are approved. The identity video you record later is for the review team only.
          </p>
        )}
      </div>
    </div>
  );
}

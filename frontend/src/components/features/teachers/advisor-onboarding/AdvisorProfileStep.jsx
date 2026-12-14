"use client";

import { APP_TIME_ZONE_LABEL } from "@/lib/datetime";
import {
  ERROR_CLASS,
  FIELD_CLASS,
  HINT_CLASS,
  LABEL_CLASS,
} from "../onboarding/fieldStyles";
import {
  COUNTRY_OPTIONS,
  MAX_BIO_LENGTH,
  MIN_BIO_LENGTH,
  QUALIFICATION_OPTIONS,
  stateOptions,
} from "@/constants/advisorOnboarding";

/**
 * Step 1 — who the applicant is professionally.
 *
 * Two fields here have no counterpart on the teacher application and are the
 * reason it is a separate step rather than a shared one: **what they do now**
 * and **where**. A reviewer reads those against the practice entries on step
 * three, and an applicant whose headline says "Partner" while no current
 * practice can be looked up is the application to read twice.
 *
 * The country and state come from the same list the student and teacher
 * applications use (`data/usStates.js`) — country required, state optional,
 * and a saved answer that is no longer on either list still offered.
 *
 * **Neither of them is a timezone**, which matters more on this application
 * than on the other two: an advisor sets availability windows, and those are
 * wall-clock times on the programme's one clock, US Eastern
 * (`lib/datetime.js`). An advisor and the student booking them always read
 * the same number for the same half hour, whatever country either is in — so
 * the hint under the country says plainly which clock their hours are in
 * rather than leaving them to assume it is their own.
 */
export default function AdvisorProfileStep({ form, errors, onChange, disabled }) {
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
        <label htmlFor="advisor-onboarding-headline" className={LABEL_CLASS}>
          Professional headline <span className="text-cn-p-warn">*</span>
        </label>
        <input
          id="advisor-onboarding-headline"
          type="text"
          maxLength={120}
          value={form.headline}
          onChange={(event) => onChange("headline", event.target.value)}
          disabled={disabled}
          placeholder="e.g. Sports lawyer advising athletes on NIL deals"
          className={FIELD_CLASS}
        />
        {errors.headline ? (
          <p className={ERROR_CLASS}>{errors.headline}</p>
        ) : (
          <p className={HINT_CLASS}>One line students see under your name.</p>
        )}
      </div>

      <div>
        <label htmlFor="advisor-onboarding-bio" className={LABEL_CLASS}>
          About you <span className="text-cn-p-warn">*</span>
        </label>
        <textarea
          id="advisor-onboarding-bio"
          rows={6}
          maxLength={MAX_BIO_LENGTH}
          value={form.bio}
          onChange={(event) => onChange("bio", event.target.value)}
          disabled={disabled}
          placeholder="What you do, who you have worked with, and the kind of question you are the right person to ask."
          className={`${FIELD_CLASS} resize-none`}
        />
        <div className="flex items-start justify-between gap-3">
          {errors.bio ? (
            <p className={ERROR_CLASS}>{errors.bio}</p>
          ) : (
            <p className={HINT_CLASS}>At least {MIN_BIO_LENGTH} characters.</p>
          )}
          <p
            className={`mt-1.5 shrink-0 text-[11px] ${bioLength >= MIN_BIO_LENGTH ? "text-cn-p-accent" : "text-cn-p-ink-2"}`}
          >
            {bioLength}/{MIN_BIO_LENGTH}
          </p>
        </div>
      </div>

      <div className="grid gap-5 sm:grid-cols-2">
        <div>
          <label htmlFor="advisor-onboarding-role" className={LABEL_CLASS}>
            Your current role <span className="text-cn-p-warn">*</span>
          </label>
          <input
            id="advisor-onboarding-role"
            type="text"
            maxLength={120}
            value={form.current_role}
            onChange={(event) => onChange("current_role", event.target.value)}
            disabled={disabled}
            placeholder="e.g. Partner, CFO, Head of Performance"
            className={FIELD_CLASS}
          />
          {errors.current_role && <p className={ERROR_CLASS}>{errors.current_role}</p>}
        </div>

        <div>
          <label htmlFor="advisor-onboarding-organization" className={LABEL_CLASS}>
            Where you are now <span className="text-cn-p-warn">*</span>
          </label>
          <input
            id="advisor-onboarding-organization"
            type="text"
            maxLength={200}
            value={form.current_organization}
            onChange={(event) => onChange("current_organization", event.target.value)}
            disabled={disabled}
            placeholder="The firm, company or practice"
            className={FIELD_CLASS}
          />
          {errors.current_organization && (
            <p className={ERROR_CLASS}>{errors.current_organization}</p>
          )}
        </div>
      </div>

      <div className="grid gap-5 sm:grid-cols-2">
        <div>
          <label htmlFor="advisor-onboarding-country" className={LABEL_CLASS}>
            Country <span className="text-cn-p-warn">*</span>
          </label>
          <select
            id="advisor-onboarding-country"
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
              So the team knows where you are. The hours you offer students are
              always Eastern ({APP_TIME_ZONE_LABEL}) whatever you answer here.
            </p>
          )}
        </div>

        <div>
          <label htmlFor="advisor-onboarding-state" className={LABEL_CLASS}>
            State
          </label>
          <select
            id="advisor-onboarding-state"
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
          <label htmlFor="advisor-onboarding-qualification" className={LABEL_CLASS}>
            Highest qualification
          </label>
          <select
            id="advisor-onboarding-qualification"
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
          {errors.highest_qualification ? (
            <p className={ERROR_CLASS}>{errors.highest_qualification}</p>
          ) : (
            <p className={HINT_CLASS}>
              Optional — your licence and your track record are what place you here.
            </p>
          )}
        </div>

        <div>
          <label htmlFor="advisor-onboarding-experience" className={LABEL_CLASS}>
            Years in your field <span className="text-cn-p-warn">*</span>
          </label>
          <input
            id="advisor-onboarding-experience"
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
          <label htmlFor="advisor-onboarding-linkedin" className={LABEL_CLASS}>
            LinkedIn
          </label>
          <input
            id="advisor-onboarding-linkedin"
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
          <label htmlFor="advisor-onboarding-portfolio" className={LABEL_CLASS}>
            Website
          </label>
          <input
            id="advisor-onboarding-portfolio"
            type="url"
            value={form.portfolio_url}
            onChange={(event) => onChange("portfolio_url", event.target.value)}
            disabled={disabled}
            placeholder="https://yourfirm.com"
            className={FIELD_CLASS}
          />
          {errors.portfolio_url && <p className={ERROR_CLASS}>{errors.portfolio_url}</p>}
        </div>
      </div>

      <div>
        <label htmlFor="advisor-onboarding-public-video" className={LABEL_CLASS}>
          A video of you speaking
        </label>
        <input
          id="advisor-onboarding-public-video"
          type="url"
          value={form.public_video_url}
          onChange={(event) => onChange("public_video_url", event.target.value)}
          disabled={disabled}
          placeholder="https://youtu.be/a-talk-you-gave"
          className={FIELD_CLASS}
        />
        {errors.public_video_url ? (
          <p className={ERROR_CLASS}>{errors.public_video_url}</p>
        ) : (
          <p className={HINT_CLASS}>
            Optional, and this one is public — a panel, a talk or an interview. It goes
            on your advisor profile once you are approved. The identity video you record
            later is for the review team only.
          </p>
        )}
      </div>
    </div>
  );
}

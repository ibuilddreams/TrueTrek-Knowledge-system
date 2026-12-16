"use client";

import { useState } from "react";
import { Loader2, Plus } from "lucide-react";
import {
  OTHER_PRACTICE_ROLE,
  PRACTICE_ROLE_OPTIONS,
  PRACTICE_TYPE_OPTIONS,
  credentialYearOptions,
} from "@/constants/advisorOnboarding";
import SearchableSelect from "@/components/ui/SearchableSelect";
import { ensureHttpsUrl, isHttpUrl } from "@/lib/urls";
import HttpsUrlInput from "@/components/ui/HttpsUrlInput";
import {
  ERROR_CLASS,
  FIELD_CLASS,
  HINT_CLASS,
  LABEL_CLASS,
  PRIMARY_BUTTON_CLASS,
} from "../onboarding/fieldStyles";

const EMPTY_FORM = {
  practice_type: PRACTICE_TYPE_OPTIONS[0].value,
  organization: "",
  role: "",
  // Only read when `role` is the sentinel; see `PRACTICE_ROLE_OPTIONS`.
  role_other: "",
  profile_url: "",
  registration_number: "",
  regulator: "",
  started_year: "",
  is_current: true,
};

const CURRENT_YEAR = new Date().getFullYear();

/**
 * The years "Since" offers, newest first. It stops at **this** year rather
 * than next, unlike the documents' list: a licence may be awarded this coming
 * summer, but nobody has started a job they have not started yet, and
 * `validate_started_year` on the server says the same.
 *
 * "Not sure" is a real entry with the empty value rather than the control's
 * placeholder, because it has to be reachable *back*: somebody who picked a
 * year and then thought better of it needs a way to unsay it, and a
 * placeholder only ever shows before the first choice.
 *
 * It is handed to `SearchableSelect` rather than a native `<select>` for the
 * length of it. Seventy-odd `<option>`s is a list the browser draws down most
 * of the window on a laptop and as a full-screen picker on a phone, which is
 * a lot of furniture for an optional field; the portalled popup caps itself
 * at a few rows, scrolls, and carries a search box — so the usual answer, a
 * year in the last decade, is one keystroke away.
 */
const STARTED_YEAR_OPTIONS = [
  { value: "", label: "Not sure" },
  ...credentialYearOptions({ latest: CURRENT_YEAR }).map((year) => ({
    value: String(year),
    label: String(year),
  })),
];

/**
 * Adds one place the applicant practises.
 *
 * **The rule this form exists to enforce is that the entry has to be
 * checkable**: either a link a reviewer can open, or a registration number
 * they can look up on the register that issued it. The server refuses an
 * entry carrying neither (`AdvisorPracticeWriteSerializer`), and the same
 * check is made here so an applicant is told before the request rather than
 * after it.
 *
 * Both are offered side by side rather than one being chosen by the practice
 * type, because which of the two a person has does not follow from where they
 * work: a partner at a firm may have a bar number and no page, and a founder
 * usually has the page and no register. Asking the wrong one of a whole
 * profession is how an application gets refused for the wrong reason.
 *
 * Everything here that *can* be picked rather than typed is: the kind of
 * place, the role (`PRACTICE_ROLE_OPTIONS`, with the "Something else" field
 * behind it for a job no list spells) and the year. What is left as free text
 * is the three answers no list could hold — the organisation's name, the
 * registration number and the body that issued it.
 */
export default function AdvisorPracticeForm({ onAdd, isAdding, disabled }) {
  const [form, setForm] = useState(EMPTY_FORM);
  const [errors, setErrors] = useState({});

  const setField = (field, value) => {
    setForm((previous) => ({ ...previous, [field]: value }));
    setErrors((previous) => ({ ...previous, [field]: undefined, checkable: undefined }));
  };

  const updateField = (field) => (event) => {
    const value =
      event.target.type === "checkbox" ? event.target.checked : event.target.value;
    setField(field, value);
  };

  const isOtherRole = form.role === OTHER_PRACTICE_ROLE;

  const handleSubmit = async (event) => {
    event.preventDefault();

    const nextErrors = {};
    const organization = form.organization.trim();
    // The sentinel is a question, not an answer: what is sent is whatever was
    // typed in the field it revealed.
    const role = (isOtherRole ? form.role_other : form.role).trim();
    const profileUrl = ensureHttpsUrl(form.profile_url);
    const registrationNumber = form.registration_number.trim();
    const regulator = form.regulator.trim();
    if (profileUrl !== form.profile_url.trim()) {
      setForm((previous) => ({ ...previous, profile_url: profileUrl }));
    }

    if (!organization) nextErrors.organization = "Name the firm, company or practice.";
    if (!role) {
      if (isOtherRole) {
        nextErrors.role_other = "Type the role you hold there.";
      } else {
        nextErrors.role = "Say what you do there.";
      }
    }
    if (profileUrl && !isHttpUrl(profileUrl)) {
      nextErrors.profile_url = "Enter a valid link, for example yourfirm.com/people/you";
    }
    if (!profileUrl && !registrationNumber) {
      nextErrors.checkable =
        "Add a link a reviewer can open, or the registration number they can look you up by. One of the two is needed — it is how we check this against something you don't control.";
    }
    if (registrationNumber && !regulator) {
      nextErrors.regulator = "Name the body that issued that number.";
    }

    if (Object.keys(nextErrors).length > 0) {
      setErrors(nextErrors);
      return;
    }

    const added = await onAdd({
      practiceType: form.practice_type,
      organization,
      role,
      profileUrl,
      registrationNumber,
      regulator,
      startedYear: form.started_year,
      isCurrent: form.is_current,
    });
    // Only clear on success — a failed add should leave the typing where it
    // was so it can be retried without re-entering everything.
    if (added) {
      setForm(EMPTY_FORM);
      setErrors({});
    }
  };

  const isBusy = disabled || isAdding;

  return (
    <form
      onSubmit={handleSubmit}
      className="space-y-4 rounded-cn-p border border-cn-p-line bg-cn-p-card p-5"
    >
      <div className="grid gap-4 sm:grid-cols-2">
        <div>
          <label htmlFor="advisor-practice-type" className={LABEL_CLASS}>
            What kind of place
          </label>
          <select
            id="advisor-practice-type"
            value={form.practice_type}
            onChange={updateField("practice_type")}
            disabled={isBusy}
            className={`${FIELD_CLASS} cn-p-select`}
          >
            {PRACTICE_TYPE_OPTIONS.map((option) => (
              <option key={option.value} value={option.value}>
                {option.label}
              </option>
            ))}
          </select>
        </div>

        <div>
          <label htmlFor="advisor-practice-organization" className={LABEL_CLASS}>
            Name <span className="text-cn-p-warn">*</span>
          </label>
          <input
            id="advisor-practice-organization"
            type="text"
            maxLength={200}
            value={form.organization}
            onChange={updateField("organization")}
            disabled={isBusy}
            placeholder="e.g. Hill &amp; Reyes LLP"
            className={FIELD_CLASS}
          />
          {errors.organization && <p className={ERROR_CLASS}>{errors.organization}</p>}
        </div>

        <div>
          <label htmlFor="advisor-practice-role" className={LABEL_CLASS}>
            Your role there <span className="text-cn-p-warn">*</span>
          </label>
          <select
            id="advisor-practice-role"
            value={form.role}
            onChange={updateField("role")}
            disabled={isBusy}
            className={`${FIELD_CLASS} cn-p-select`}
          >
            <option value="">Select your role</option>
            {PRACTICE_ROLE_OPTIONS.map((option) => (
              <option key={option.value} value={option.value}>
                {option.label}
              </option>
            ))}
            <option value={OTHER_PRACTICE_ROLE}>Something else</option>
          </select>
          {errors.role && <p className={ERROR_CLASS}>{errors.role}</p>}

          {isOtherRole && (
            <div className="mt-2">
              <label htmlFor="advisor-practice-role-other" className="sr-only">
                The role you hold there
              </label>
              <input
                id="advisor-practice-role-other"
                type="text"
                maxLength={120}
                value={form.role_other}
                onChange={updateField("role_other")}
                disabled={isBusy}
                placeholder="e.g. Pediatric sports medicine physician"
                className={FIELD_CLASS}
              />
              {errors.role_other && <p className={ERROR_CLASS}>{errors.role_other}</p>}
            </div>
          )}
        </div>

        <div>
          <SearchableSelect
            tone="cobalt"
            size="lg"
            label="Since"
            options={STARTED_YEAR_OPTIONS}
            value={form.started_year}
            onChange={(value) => setField("started_year", value)}
            disabled={isBusy}
            searchPlaceholder="Type a year..."
          />
        </div>
      </div>

      <div className="space-y-4 rounded-xl border border-cn-p-line bg-cn-p-page p-4">
        <p className="text-[13px] font-semibold text-cn-p-ink">
          How a reviewer can check this <span className="text-cn-p-warn">*</span>
        </p>
        <div className="grid gap-4 sm:grid-cols-2">
          <div className="sm:col-span-2">
            <label htmlFor="advisor-practice-url" className={LABEL_CLASS}>
              A page about you there
            </label>
            <HttpsUrlInput
              id="advisor-practice-url"
              value={form.profile_url}
              onChange={(next) => {
                setForm((previous) => ({ ...previous, profile_url: next }));
                setErrors((previous) => ({ ...previous, profile_url: undefined }));
              }}
              disabled={isBusy}
              placeholder="https://yourfirm.com/people/you"
              className={FIELD_CLASS}
            />
            {errors.profile_url && <p className={ERROR_CLASS}>{errors.profile_url}</p>}
          </div>

          <div>
            <label htmlFor="advisor-practice-registration" className={LABEL_CLASS}>
              Or a registration number
            </label>
            <input
              id="advisor-practice-registration"
              type="text"
              maxLength={120}
              value={form.registration_number}
              onChange={updateField("registration_number")}
              disabled={isBusy}
              placeholder="e.g. your bar or licence number"
              className={FIELD_CLASS}
            />
          </div>

          <div>
            <label htmlFor="advisor-practice-regulator" className={LABEL_CLASS}>
              Issued by
            </label>
            <input
              id="advisor-practice-regulator"
              type="text"
              maxLength={200}
              value={form.regulator}
              onChange={updateField("regulator")}
              disabled={isBusy}
              placeholder="The register or regulator"
              className={FIELD_CLASS}
            />
            {errors.regulator && <p className={ERROR_CLASS}>{errors.regulator}</p>}
          </div>
        </div>

        {errors.checkable ? (
          <p className={ERROR_CLASS}>{errors.checkable}</p>
        ) : (
          <p className={HINT_CLASS}>
            One of the two is enough. A link if there is a page about you; a
            registration number if your profession keeps a public register
            instead.
          </p>
        )}
      </div>

      <label className="flex cursor-pointer items-center gap-2.5 text-sm font-light text-cn-p-ink">
        <input
          type="checkbox"
          checked={form.is_current}
          onChange={updateField("is_current")}
          disabled={isBusy}
          className="h-4 w-4 shrink-0 accent-cn-p-accent"
        />
        I am there now
      </label>

      <div className="flex justify-end">
        <button type="submit" disabled={isBusy} className={PRIMARY_BUTTON_CLASS}>
          {isAdding ? (
            <>
              <Loader2 className="h-3.5 w-3.5 animate-spin" />
              Adding...
            </>
          ) : (
            <>
              <Plus className="h-3.5 w-3.5" />
              Add this place
            </>
          )}
        </button>
      </div>
    </form>
  );
}

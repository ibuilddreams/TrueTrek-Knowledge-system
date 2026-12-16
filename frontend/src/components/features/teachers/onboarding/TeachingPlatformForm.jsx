"use client";

import { useState } from "react";
import { Loader2, Plus } from "lucide-react";
import {
  TEACHING_PLATFORM_OPTIONS,
  isOnlineTeachingPlatform,
} from "@/constants/teacherOnboarding";
import { ensureHttpsUrl, isHttpUrl } from "@/lib/urls";
import HttpsUrlInput from "@/components/ui/HttpsUrlInput";
import {
  ERROR_CLASS,
  FIELD_CLASS,
  HINT_CLASS,
  LABEL_CLASS,
  PRIMARY_BUTTON_CLASS,
} from "./fieldStyles";

const EMPTY_FORM = {
  platform: TEACHING_PLATFORM_OPTIONS[0].value,
  organization: "",
  profile_url: "",
  role: "",
  learners_taught: "",
  is_current: true,
};

/**
  * Adds one place the applicant teaches.
   *
   * Which fields are required changes with the platform, and the same rule is
   * enforced in `TeachingPlatformWriteSerializer.validate`: an **online**
   * platform must carry a profile link, because opening it is how a reviewer
   * checks the claim against something outside the application, while a
   * school or a tutoring practice rarely has a profile page and is identified
   * by its name instead. Checking it here as well is what keeps the form from
   * offering a save the server refuses.
   */
export default function TeachingPlatformForm({ onAdd, isAdding, disabled }) {
  const [form, setForm] = useState(EMPTY_FORM);
  const [errors, setErrors] = useState({});

  const isOnline = isOnlineTeachingPlatform(form.platform);
  const needsName = !isOnline || form.platform === "ONLINE_OTHER";

  const updateField = (field) => (event) => {
    const value = event.target.type === "checkbox" ? event.target.checked : event.target.value;
    setForm((previous) => ({ ...previous, [field]: value }));
    setErrors((previous) => ({ ...previous, [field]: undefined }));
  };

  const handleSubmit = async (event) => {
    event.preventDefault();

    const nextErrors = {};
    const url = ensureHttpsUrl(form.profile_url);
    const organization = form.organization.trim();
    if (url !== form.profile_url.trim()) {
      setForm((previous) => ({ ...previous, profile_url: url }));
    }

    if (isOnline && !url) {
      nextErrors.profile_url = "Paste the link to your profile there.";
    } else if (url && !isHttpUrl(url)) {
      nextErrors.profile_url = "Enter a valid link, for example udemy.com/user/you";
    }
    if (needsName && !organization) {
      nextErrors.organization = isOnline
        ? "Name the platform you teach on."
        : "Name the school, college or service you teach at.";
    }
    if (form.learners_taught) {
      const learners = Number(form.learners_taught);
      if (!Number.isInteger(learners) || learners < 0) {
        nextErrors.learners_taught = "Enter a whole number.";
      }
    }

    if (Object.keys(nextErrors).length > 0) {
      setErrors(nextErrors);
      return;
    }

    const added = await onAdd({
      platform: form.platform,
      organization,
      profileUrl: url,
      role: form.role.trim(),
      learnersTaught: form.learners_taught,
      isCurrent: form.is_current,
    });
    // Only clear on success, so a refused save leaves the typing where it was.
    if (added) {
      setForm(EMPTY_FORM);
      setErrors({});
    }
  };

  const busy = disabled || isAdding;

  return (
    <form
      onSubmit={handleSubmit}
      className="p-5 bg-cn-p-card border border-cn-p-line rounded-cn-p space-y-4"
    >
      <div className="grid gap-4 sm:grid-cols-2">
        <div>
          <label htmlFor="teaching-platform" className={LABEL_CLASS}>
            Where <span className="text-cn-p-warn">*</span>
          </label>
          <select
            id="teaching-platform"
            value={form.platform}
            onChange={updateField("platform")}
            disabled={busy}
            className={`${FIELD_CLASS} cn-p-select`}
          >
            {TEACHING_PLATFORM_OPTIONS.map((option) => (
              <option key={option.value} value={option.value}>
                {option.label}
              </option>
            ))}
          </select>
        </div>

        <div>
          <label htmlFor="teaching-organization" className={LABEL_CLASS}>
            {isOnline ? "Platform name" : "School, college or service"}{" "}
            {needsName && <span className="text-cn-p-warn">*</span>}
          </label>
          <input
            id="teaching-organization"
            type="text"
            maxLength={200}
            value={form.organization}
            onChange={updateField("organization")}
            disabled={busy}
            placeholder={isOnline ? "e.g. Thinkific" : "e.g. Lincoln High School"}
            className={FIELD_CLASS}
          />
          {errors.organization && <p className={ERROR_CLASS}>{errors.organization}</p>}
        </div>
      </div>

      <div>
        <label htmlFor="teaching-url" className={LABEL_CLASS}>
          Profile link {isOnline && <span className="text-cn-p-warn">*</span>}
        </label>
        <HttpsUrlInput
          id="teaching-url"
          value={form.profile_url}
          onChange={(next) => {
            setForm((previous) => ({ ...previous, profile_url: next }));
            setErrors((previous) => ({ ...previous, profile_url: undefined }));
          }}
          disabled={busy}
          placeholder="https://www.udemy.com/user/your-name/"
          className={FIELD_CLASS}
        />
        {errors.profile_url ? (
          <p className={ERROR_CLASS}>{errors.profile_url}</p>
        ) : (
          <p className={HINT_CLASS}>
            {isOnline
              ? "Your instructor page, so the review team can see your courses and reviews."
              : "Optional — a staff page or your tutoring listing, if there is one."}
          </p>
        )}
      </div>

      <div className="grid gap-4 sm:grid-cols-2">
        <div>
          <label htmlFor="teaching-role" className={LABEL_CLASS}>
            Your role there
          </label>
          <input
            id="teaching-role"
            type="text"
            maxLength={120}
            value={form.role}
            onChange={updateField("role")}
            disabled={busy}
            placeholder="e.g. Instructor, Head of Mathematics"
            className={FIELD_CLASS}
          />
        </div>

        <div>
          <label htmlFor="teaching-learners" className={LABEL_CLASS}>
            Learners taught there
          </label>
          <input
            id="teaching-learners"
            type="number"
            min={0}
            inputMode="numeric"
            value={form.learners_taught}
            onChange={updateField("learners_taught")}
            disabled={busy}
            placeholder="Optional"
            className={FIELD_CLASS}
          />
          {errors.learners_taught && <p className={ERROR_CLASS}>{errors.learners_taught}</p>}
        </div>
      </div>

      <label className="flex items-start gap-3 text-sm text-cn-p-ink font-light cursor-pointer">
        <input
          type="checkbox"
          checked={form.is_current}
          onChange={updateField("is_current")}
          disabled={busy}
          className="mt-0.5 w-4 h-4 accent-cn-p-accent shrink-0"
        />
        <span>
          I am teaching here right now
          <span className="block text-[11px] text-cn-p-ink-2">
            Leave this unticked for somewhere you used to teach.
          </span>
        </span>
      </label>

      <div className="flex justify-end">
        <button type="submit" disabled={busy} className={PRIMARY_BUTTON_CLASS}>
          {isAdding ? (
            <>
              <Loader2 className="w-3.5 h-3.5 animate-spin" />
              Adding...
            </>
          ) : (
            <>
              <Plus className="w-3.5 h-3.5" />
              Add this place
            </>
          )}
        </button>
      </div>
    </form>
  );
}

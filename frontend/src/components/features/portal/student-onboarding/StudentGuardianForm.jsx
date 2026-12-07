"use client";

import { useState } from "react";
import { Loader2, Plus } from "lucide-react";
import { RELATIONSHIP_OPTIONS } from "@/constants/studentOnboarding";
import {
  ERROR_CLASS,
  FIELD_CLASS,
  HINT_CLASS,
  LABEL_CLASS,
  PRIMARY_BUTTON_CLASS,
} from "@/components/features/teachers/onboarding/fieldStyles";

const EMPTY_FORM = {
  full_name: "",
  relationship: RELATIONSHIP_OPTIONS[0].value,
  email: "",
  phone_number: "",
  lives_with_student: true,
};

const isEmail = (value) => /^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(value);

/**
 * Adds one parent or guardian.
 *
 * **The rule this form exists to enforce is that the email is not the
 * applicant's own.** A guardian's inbox is the only thing on a student's
 * application that the applicant does not control, so a "parent" reachable at
 * the applicant's own address is the one piece of this flow that is trivially
 * faked — and trivially caught. The server refuses it
 * (`StudentGuardianWriteSerializer`), and the same check is made here so
 * somebody is told before the request rather than after it.
 *
 * `relationship` is asked rather than assumed because the adult responsible
 * for a young person is very often not a parent — the catalog's own CN-618 and
 * CN-620 are written against exactly that assumption — and a reviewer reading
 * "Grandparent" or "Carer" is reading a fact rather than an irregularity.
 */
export default function StudentGuardianForm({
  onAdd,
  isAdding,
  disabled,
  studentEmail,
}) {
  const [form, setForm] = useState(EMPTY_FORM);
  const [errors, setErrors] = useState({});

  const updateField = (field) => (event) => {
    const value =
      event.target.type === "checkbox" ? event.target.checked : event.target.value;
    setForm((previous) => ({ ...previous, [field]: value }));
    setErrors((previous) => ({ ...previous, [field]: undefined }));
  };

  const handleSubmit = async (event) => {
    event.preventDefault();

    const nextErrors = {};
    const fullName = form.full_name.trim();
    const email = form.email.trim();
    const phoneNumber = form.phone_number.trim();

    if (!fullName) {
      nextErrors.full_name = "Enter their full name.";
    }
    if (!email) {
      nextErrors.email = "Enter an email address we can reach them on.";
    } else if (!isEmail(email)) {
      nextErrors.email = "That doesn't look like an email address.";
    } else if (
      studentEmail &&
      email.toLowerCase() === studentEmail.trim().toLowerCase()
    ) {
      nextErrors.email =
        "That's your own email address. Your parent or guardian needs to give us theirs, so we can reach them rather than you.";
    }

    if (Object.keys(nextErrors).length > 0) {
      setErrors(nextErrors);
      return;
    }

    const added = await onAdd({
      fullName,
      relationship: form.relationship,
      email,
      phoneNumber,
      livesWithStudent: form.lives_with_student,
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
          <label htmlFor="student-guardian-name" className={LABEL_CLASS}>
            Their full name <span className="text-cn-p-warn">*</span>
          </label>
          <input
            id="student-guardian-name"
            type="text"
            maxLength={200}
            value={form.full_name}
            onChange={updateField("full_name")}
            disabled={isBusy}
            placeholder="e.g. Dana Rivers"
            className={FIELD_CLASS}
          />
          {errors.full_name && <p className={ERROR_CLASS}>{errors.full_name}</p>}
        </div>

        <div>
          <label htmlFor="student-guardian-relationship" className={LABEL_CLASS}>
            Who they are to you
          </label>
          <select
            id="student-guardian-relationship"
            value={form.relationship}
            onChange={updateField("relationship")}
            disabled={isBusy}
            className={`${FIELD_CLASS} cn-p-select`}
          >
            {RELATIONSHIP_OPTIONS.map((option) => (
              <option key={option.value} value={option.value}>
                {option.label}
              </option>
            ))}
          </select>
        </div>

        <div>
          <label htmlFor="student-guardian-email" className={LABEL_CLASS}>
            Their email <span className="text-cn-p-warn">*</span>
          </label>
          <input
            id="student-guardian-email"
            type="email"
            value={form.email}
            onChange={updateField("email")}
            disabled={isBusy}
            placeholder="their.name@example.com"
            className={FIELD_CLASS}
          />
          {errors.email ? (
            <p className={ERROR_CLASS}>{errors.email}</p>
          ) : (
            <p className={HINT_CLASS}>
              It has to be their own address, not yours — we email them about
              your application.
            </p>
          )}
        </div>

        <div>
          <label htmlFor="student-guardian-phone" className={LABEL_CLASS}>
            Their phone number
          </label>
          <input
            id="student-guardian-phone"
            type="tel"
            maxLength={20}
            value={form.phone_number}
            onChange={updateField("phone_number")}
            disabled={isBusy}
            placeholder="Optional"
            className={FIELD_CLASS}
          />
        </div>
      </div>

      <label className="flex cursor-pointer items-center gap-2.5 text-sm font-light text-cn-p-ink">
        <input
          type="checkbox"
          checked={form.lives_with_student}
          onChange={updateField("lives_with_student")}
          disabled={isBusy}
          className="h-4 w-4 shrink-0 accent-cn-p-accent"
        />
        I live with them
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
              Add this person
            </>
          )}
        </button>
      </div>
    </form>
  );
}

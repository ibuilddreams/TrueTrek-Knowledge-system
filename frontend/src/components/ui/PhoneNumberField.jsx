"use client";

import { useLayoutEffect, useRef } from "react";
import {
  MAX_NATIONAL_INPUT_LENGTH,
  US_DIALING_CODE,
  formatNationalNumber,
  toStoredPhoneNumber,
} from "@/lib/phone";
import {
  ERROR_CLASS,
  FIELD_CLASS,
  HINT_CLASS,
  LABEL_CLASS,
} from "@/components/features/teachers/onboarding/fieldStyles";

/**
 * The one phone field in the product — the student application's two (the
 * applicant's own and their parent or guardian's) and the store checkout's.
 *
 * It lives in `ui/` rather than beside the application it was written for
 * because the rule it enforces is the product's and not one screen's: a US
 * number, ten national digits, `+1` supplied rather than asked for. The
 * checkout used to take a plain `<input>` that accepted letters and as many
 * digits as somebody cared to type, which meant two fields on one site
 * disagreeing about what a phone number is — and the one attached to a parcel
 * was the laxer of the two.
 *
 * **The skin is the caller's**, through the four `*ClassName` props, exactly
 * as `AddressAutocompleteField` takes its own: the portal's forms are
 * porcelain and the storefront is cobalt, and a field that carried one of
 * those palettes into the other would look like a component borrowed from
 * somewhere else. The defaults are the student application's own styling, so
 * its call sites read as they did before this moved.
 *
 * It replaced a plain `<input type="tel" maxLength={20}>` that would happily
 * hold `33212312312312312312`, told nobody anything until the step was
 * saved, and left the one question it needed to answer unanswered: *do I
 * include the country code?* Half the applicants did and half did not, and
 * either way the only feedback was a refusal after the fact.
 *
 * Three things fix that, and they work together:
 *
 * * **`+1` is rendered beside the box rather than typed into it.** The
 *   country code is not a decision anybody on a US-only programme should be
 *   asked to make, and a fixed prefix is the one way of saying so that cannot
 *   be misread. `lib/phone.js` puts it back on the stored value, so what
 *   reaches the server is still the eleven digits
 *   `services._validated_phone` counts.
 * * **Only ten digits can be typed at all**, because `lib/phone.js` discards
 *   the rest — the difference between a number that cannot be entered wrong
 *   and a hint nobody reads. `maxLength` is belt and braces over that.
 * * **It formats as it goes**, `404-555-0137`, so a half-typed number reads
 *   as a half-typed number rather than as a long string of digits nobody can
 *   count.
 *
 * **The caret is restored by digit position, not by character position.**
 * Re-formatting on every keystroke rewrites the string, which would otherwise
 * throw the caret to the end the moment somebody went back to fix a typo in
 * the middle — the single worst thing a formatting field does. Counting the
 * digits before the caret and putting it back after the same number of digits
 * survives a separator being inserted or removed underneath it, and
 * `useLayoutEffect` applies it before the browser paints, so nothing flickers.
 */
export default function PhoneNumberField({
  id,
  label,
  value,
  onChange,
  disabled = false,
  error = null,
  hint = null,
  required = false,
  placeholder = "404-555-0137",
  /** When false, `+1` is only in the placeholder — not a separate prefix box. */
  showPrefix = true,
  fieldClassName = FIELD_CLASS,
  prefixClassName = "border-cn-p-line text-cn-p-ink-2",
  labelClassName = LABEL_CLASS,
  errorClassName = ERROR_CLASS,
  hintClassName = HINT_CLASS,
}) {
  const inputRef = useRef(null);
  // Set by a keystroke, consumed by the layout effect below, then cleared —
  // so a re-render caused by anything else never moves somebody's caret.
  const caretRef = useRef(null);

  useLayoutEffect(() => {
    if (caretRef.current === null) return;
    const node = inputRef.current;
    if (node) node.setSelectionRange(caretRef.current, caretRef.current);
    caretRef.current = null;
  });

  const handleChange = (event) => {
    const raw = event.target.value;
    const caret = event.target.selectionStart ?? raw.length;
    const digitsBeforeCaret = (raw.slice(0, caret).match(/\d/g) || []).length;

    const formatted = formatNationalNumber(raw);

    // Walk the formatted string to the same digit the caret was sitting
    // after. A separator the reformat added or dropped shifts every
    // character index, which is why this cannot count characters.
    let position = 0;
    let seen = 0;
    while (position < formatted.length && seen < digitsBeforeCaret) {
      if (/\d/.test(formatted[position])) seen += 1;
      position += 1;
    }
    caretRef.current = position;

    // The parent holds the stored shape (`+1 404-555-0137`), which is what
    // the server keeps and what the step's own validation counts digits in.
    onChange(toStoredPhoneNumber(raw));
  };

  const resolvedPlaceholder = showPrefix
    ? placeholder
    : placeholder.startsWith(US_DIALING_CODE)
      ? placeholder
      : `${US_DIALING_CODE} ${placeholder}`;

  return (
    <div>
      <label htmlFor={id} className={labelClassName}>
        {label} {required && <span className="text-cn-p-warn">*</span>}
      </label>
      <div className="relative">
        {showPrefix && (
          <span
            // Decoration: the accessible name comes from the label and the hint
            // below, and a screen reader reading "+1" between them would be
            // reading a character, not a fact.
            aria-hidden="true"
            // Dimmed with the input rather than left bright beside a greyed-out
            // field — every skin's field class carries `disabled:opacity-60`,
            // and a prefix that ignored it would read as the one live part of a
            // dead field.
            className={`pointer-events-none absolute inset-y-0 left-0 flex w-11 items-center justify-center border-r text-sm font-medium transition-opacity ${prefixClassName} ${
              disabled ? "opacity-60" : ""
            }`}
          >
            {US_DIALING_CODE}
          </span>
        )}
        <input
          ref={inputRef}
          id={id}
          type="tel"
          inputMode="numeric"
          autoComplete="tel-national"
          maxLength={MAX_NATIONAL_INPUT_LENGTH}
          // Derived from the stored value on every render, so a number loaded
          // from the server and one just typed render identically.
          value={formatNationalNumber(value)}
          onChange={handleChange}
          disabled={disabled}
          placeholder={resolvedPlaceholder}
          aria-invalid={error ? "true" : undefined}
          className={`${fieldClassName}${showPrefix ? " pl-14" : ""}`}
        />
      </div>
      {error ? (
        <p className={errorClassName}>{error}</p>
      ) : (
        hint && <p className={hintClassName}>{hint}</p>
      )}
    </div>
  );
}

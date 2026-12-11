/**
 * US phone numbers, as this product collects them.
 *
 * **One country, on purpose.** Everything around this field is written for a
 * US programme — the clock (`lib/datetime.js`), the licensing page, the
 * single entry in `COUNTRY_OPTIONS` — so the field takes a US number and says
 * so, rather than accepting anything and leaving a team member to discover at
 * dialling time that a number cannot be rung. The server's rule is the same
 * one counted from the other end: `student_onboarding.services`'
 * `PHONE_NUMBER_DIGITS` (11) is the ten national digits plus the `1` that
 * `US_DIALING_CODE` carries.
 *
 * The two halves of the stored value are deliberately separate here. What the
 * person types and sees is the **national number** — ten digits, grouped —
 * while `+1` is a fixed prefix the field renders beside the box and this
 * module puts back when the value is stored. That removes the question the
 * old free-text field could not answer for anybody: *am I supposed to include
 * the country code?* Half the applicants did, half did not, and the only
 * feedback either got was a refusal after the fact.
 */

/** Digits in a US national number: area code, exchange, line. */
export const US_NATIONAL_DIGITS = 10;

/** The prefix the field shows and the stored value carries. */
export const US_DIALING_CODE = "+1";

/** The longest the grouped national number can render: `404-555-0137`. */
export const MAX_NATIONAL_INPUT_LENGTH = US_NATIONAL_DIGITS + 2;

/**
 * The ten national digits in `value`, whatever shape it arrived in.
 *
 * **The stored dial code is removed as a prefix, before any digit is
 * counted.** That ordering is the whole of this function's correctness, and
 * getting it wrong is what broke the field once: `toStoredPhoneNumber` writes
 * `+1 404`, the input re-renders from that stored string on every keystroke,
 * and a parser that merely counted digits read it as the national number
 * `1404`. Each keystroke then grew the number by one — typing `1` showed
 * `11` — and the only reason a *finished* number looked right is that eleven
 * digits tripped the fallback below. Strip the prefix and both cases agree.
 *
 * **The fallback is for digits typed or pasted inline**, where there is no
 * `+1` prefix to find: a leading `1` is dropped only once there are more
 * digits than a national number holds, so `14045550137` and `1-404-555-0137`
 * both land on the same ten. Dropping it sooner would mean somebody whose
 * first keystroke is `1` watching the field eat it — and no US area code
 * begins with 1 (the NANP reserves 0 and 1), so an eleventh digit in front is
 * unambiguously the country code.
 *
 * Anything past ten digits is discarded rather than refused later: the field
 * simply stops accepting them, which is the difference between a number that
 * cannot be typed wrong and a hint nobody reads.
 */
export function nationalDigits(value) {
  let text = String(value ?? "").trim();
  if (text.startsWith(US_DIALING_CODE)) {
    text = text.slice(US_DIALING_CODE.length);
  }

  let digits = text.replace(/\D/g, "");
  if (digits.length > US_NATIONAL_DIGITS && digits.startsWith("1")) {
    digits = digits.slice(1);
  }
  return digits.slice(0, US_NATIONAL_DIGITS);
}

/**
 * The national number, grouped as it is typed: `404`, `404-555`,
 * `404-555-0137`.
 *
 * **A separator is only ever written between two groups, never trailing.**
 * That is what keeps backspace honest: with a trailing `-` or `)` the field
 * would re-add the character the person just deleted, and the key would look
 * dead until they pressed it twice. Dashes rather than `(404)` for the same
 * reason — one separator shape, no closing bracket to fight over.
 */
export function formatNationalNumber(value) {
  const digits = nationalDigits(value);
  if (digits.length <= 3) return digits;
  if (digits.length <= 6) return `${digits.slice(0, 3)}-${digits.slice(3)}`;
  return `${digits.slice(0, 3)}-${digits.slice(3, 6)}-${digits.slice(6)}`;
}

/**
 * What goes to the server: `+1 404-555-0137`, or `""` for no number at all.
 *
 * Eleven digits, which is exactly what `services._validated_phone` counts —
 * and it is stored formatted rather than bare, because the server keeps the
 * string as written and a reviewer reading `+1 404-555-0137` off a queue is
 * reading a number they can dial.
 */
export function toStoredPhoneNumber(value) {
  const formatted = formatNationalNumber(value);
  return formatted ? `${US_DIALING_CODE} ${formatted}` : "";
}

/** Whether `value` holds a whole US number. An empty field is not "complete"
 *  and is not meant to be — every caller asks this only of a field somebody
 *  actually typed in, because the number itself is optional throughout. */
export function isCompleteUsPhoneNumber(value) {
  return nationalDigits(value).length === US_NATIONAL_DIGITS;
}

/** Whether somebody has started a number without finishing it — the one
 *  state worth an error message, since blank is fine and complete is fine. */
export function isPartialUsPhoneNumber(value) {
  const length = nationalDigits(value).length;
  return length > 0 && length < US_NATIONAL_DIGITS;
}

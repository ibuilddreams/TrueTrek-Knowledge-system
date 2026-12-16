"use client";

import { useRef } from "react";
import { autofillHttpsWhileTyping, ensureHttpsUrl } from "@/lib/urls";

/**
 * A URL field that fills in `https://` as soon as the person starts typing
 * without a scheme — so they never have to remember the prefix, and the
 * browser's native `type="url"` bubble never blocks Save.
 *
 * Cursor is kept where they were typing after the eight-character prefix is
 * inserted, otherwise every keystroke would throw the caret to the end.
 *
 * `onChange` receives the string value (not the event), matching how the
 * phone field hands a normalised value back to its form.
 */
export default function HttpsUrlInput({
  value,
  onChange,
  onBlur,
  className,
  ...props
}) {
  const inputRef = useRef(null);

  const handleChange = (event) => {
    const el = event.target;
    const caret = el.selectionStart ?? el.value.length;
    const before = el.value;
    // Pass the previous controlled value so a backspace through `https://`
    // is not immediately undone by the autofill.
    const next = autofillHttpsWhileTyping(before, value);
    const inserted = next.length - before.length;
    onChange(next);

    if (inserted > 0) {
      const pos = caret + inserted;
      requestAnimationFrame(() => {
        const node = inputRef.current;
        if (!node) return;
        node.setSelectionRange(pos, pos);
      });
    }
  };

  const handleBlur = (event) => {
    const next = ensureHttpsUrl(value);
    if (next !== value) onChange(next);
    onBlur?.(event);
  };

  return (
    <input
      ref={inputRef}
      type="text"
      inputMode="url"
      autoCapitalize="none"
      autoCorrect="off"
      spellCheck={false}
      autoComplete="off"
      value={value}
      onChange={handleChange}
      onBlur={handleBlur}
      className={className}
      {...props}
    />
  );
}

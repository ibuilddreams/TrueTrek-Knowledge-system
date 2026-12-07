"use client";

import { useState } from "react";
import { X } from "lucide-react";

export const MAX_SKILLS = 12;
export const MAX_SKILL_LENGTH = 40;

/**
 * Chip input for a short list of short phrases: Enter or comma adds one,
 * Backspace on an empty field removes the last. Duplicates (ignoring case)
 * and blanks are ignored.
 *
 * **Every label and limit is a prop, and the defaults are the "Skills I
 * teach" list this was written for.** The advisor application's topics and
 * the student application's goals are the same control over different words
 * and a different cap, so they pass their own rather than carrying a second
 * copy of the chip behaviour — and a caller that passes nothing renders
 * exactly what it always did. The cap matters: a field that let somebody add
 * twelve when the server accepts eight is a 400 at the end of the step.
 */
export default function SkillsTagInput({
  values,
  onChange,
  disabled = false,
  error,
  max = MAX_SKILLS,
  maxLength = MAX_SKILL_LENGTH,
  noun = "skills",
  placeholder = "e.g. Algebra, Latin, Public speaking",
  ariaLabel = "Add a skill",
}) {
  const [draft, setDraft] = useState("");

  const commit = () => {
    const text = draft.replace(/\s+/g, " ").trim();
    setDraft("");
    if (!text) return;
    if (values.some((value) => value.toLowerCase() === text.toLowerCase())) return;
    if (values.length >= max) return;
    onChange([...values, text.slice(0, maxLength)]);
  };

  const handleKeyDown = (event) => {
    if (event.key === "Enter" || event.key === ",") {
      event.preventDefault();
      commit();
    } else if (event.key === "Backspace" && !draft && values.length > 0) {
      onChange(values.slice(0, -1));
    }
  };

  const isFull = values.length >= max;

  return (
    <div>
      <div
        className={`flex flex-wrap items-center gap-2 px-3 py-2.5 bg-cn-p-page border rounded-xl transition focus-within:border-cn-p-accent focus-within:bg-cn-p-card ${ error ? "border-cn-p-bad" : "border-cn-p-line" } ${disabled ? "opacity-60" : ""}`}
      >
        {values.map((skill) => (
          <span
            key={skill}
            className="inline-flex items-center gap-1.5 rounded-full bg-cn-p-card border border-cn-p-line pl-3 pr-1.5 py-1 text-xs font-sans text-cn-p-ink"
          >
            {skill}
            <button
              type="button"
              onClick={() => onChange(values.filter((value) => value !== skill))}
              disabled={disabled}
              aria-label={`Remove ${skill}`}
              className="w-5 h-5 rounded-full flex items-center justify-center text-cn-p-ink-2 hover:bg-cn-p-page hover:text-cn-p-warn transition"
            >
              <X className="w-3 h-3" />
            </button>
          </span>
        ))}
        <input
          type="text"
          value={draft}
          onChange={(event) => setDraft(event.target.value)}
          onKeyDown={handleKeyDown}
          onBlur={commit}
          disabled={disabled || isFull}
          maxLength={maxLength}
          placeholder={isFull ? "Maximum reached" : values.length ? "Add another…" : placeholder}
          aria-label={ariaLabel}
          className="flex-1 min-w-32 bg-transparent text-sm text-cn-p-ink placeholder:text-cn-p-muted focus:outline-none"
        />
      </div>
      <p className="mt-1.5 text-[11px] text-cn-p-ink-2">
        Press Enter or comma to add. Up to {max} {noun}.
      </p>
      {error && <p className="text-xs text-cn-p-bad mt-1">{error}</p>}
    </div>
  );
}

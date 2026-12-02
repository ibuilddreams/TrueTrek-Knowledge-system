"use client";

/**
 * One question of the Brand Kit questionnaire.
 *
 * Driven entirely by the field definition the server sent
 * (`brand_validator/questionnaire.py`) rather than by a hard-coded form, so a
 * question added there appears here without a frontend edit. The repeatable
 * social-accounts row is the one type this does not draw — it has its own
 * component, and `BrandKitStepFields` routes to it.
 */
export default function BrandKitField({ field, value, error, onChange, disabled }) {
  const id = `brand-kit-${field.key}`;
  const isTextarea = field.type === "textarea";

  const inputType = { email: "email", url: "url" }[field.type] || "text";
  const base =
    "w-full rounded-cn-p-sm border bg-cn-p-card px-3.5 py-2.5 text-sm text-cn-p-ink placeholder:text-cn-p-muted transition focus:outline-none focus:ring-2 focus:ring-cn-p-accent/30 disabled:opacity-60";
  const tone = error
    ? "border-cn-p-bad focus:border-cn-p-bad"
    : "border-cn-p-line focus:border-cn-p-accent";

  return (
    <div>
      <label htmlFor={id} className="mb-1.5 block text-[13px] font-semibold text-cn-p-ink">
        {field.label}
        {!field.required && (
          <span className="ml-1.5 text-[11px] font-light text-cn-p-muted">optional</span>
        )}
      </label>

      {isTextarea ? (
        <textarea
          id={id}
          rows={field.rows || 3}
          maxLength={field.max_length || undefined}
          value={value || ""}
          disabled={disabled}
          placeholder={field.placeholder || ""}
          onChange={(event) => onChange(field.key, event.target.value)}
          className={`${base} ${tone} resize-none leading-relaxed`}
        />
      ) : (
        <input
          id={id}
          type={inputType}
          maxLength={field.max_length || undefined}
          value={value || ""}
          disabled={disabled}
          placeholder={field.placeholder || ""}
          onChange={(event) => onChange(field.key, event.target.value)}
          className={`${base} ${tone}`}
        />
      )}

      {error ? (
        <p className="mt-1.5 text-[11px] font-semibold text-cn-p-bad">{error}</p>
      ) : (
        field.help && <p className="mt-1.5 text-[11px] text-cn-p-ink-2">{field.help}</p>
      )}
    </div>
  );
}

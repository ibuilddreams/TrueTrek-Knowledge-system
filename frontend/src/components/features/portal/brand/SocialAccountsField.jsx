"use client";

import { Plus, Trash2 } from "lucide-react";

/**
 * The repeatable platform / handle / followers / engagement row.
 *
 * These four numbers are the first thing a sponsor looks for, and they are
 * also the only numbers in the whole kit the generator is forbidden to invent
 * — the server copies these rows onto the finished kit verbatim rather than
 * taking the model's word for them (`kit_validators._social_platforms_from_answers`).
 * So the form says so, in words, rather than leaving the student to guess why
 * it is asking.
 */
export default function SocialAccountsField({
  field,
  rows = [],
  platforms = [],
  error,
  onChange,
  disabled,
  max = 8,
}) {
  const update = (index, key, nextValue) => {
    const next = rows.map((row, position) =>
      position === index ? { ...row, [key]: nextValue } : row,
    );
    onChange(field.key, next);
  };

  const addRow = () =>
    onChange(field.key, [
      ...rows,
      { platform: platforms[0] || "", handle: "", followers: "", engagement: "" },
    ]);

  const removeRow = (index) =>
    onChange(
      field.key,
      rows.filter((_, position) => position !== index),
    );

  const cell =
    "w-full rounded-cn-p-sm border border-cn-p-line bg-cn-p-card px-3 py-2 text-sm text-cn-p-ink placeholder:text-cn-p-muted focus:border-cn-p-accent focus:outline-none focus:ring-2 focus:ring-cn-p-accent/30 disabled:opacity-60";

  return (
    <div>
      <p className="mb-1.5 text-[13px] font-semibold text-cn-p-ink">
        {field.label}
        <span className="ml-1.5 text-[11px] font-light text-cn-p-muted">optional</span>
      </p>

      {rows.length === 0 ? (
        <p className="rounded-cn-p-sm border border-dashed border-cn-p-line px-4 py-5 text-center text-xs text-cn-p-ink-2">
          No platforms added yet. A kit without follower numbers can still be built — it just
          has less for a sponsor to go on.
        </p>
      ) : (
        <ul className="space-y-2.5">
          {rows.map((row, index) => (
            // Keyed by position: these rows have no id of their own, and the
            // only operations are append and remove-at-index.
            <li
              key={`social-row-${index}`}
              className="grid gap-2 rounded-cn-p-sm border border-cn-p-line bg-cn-p-page p-3 sm:grid-cols-[minmax(0,1.1fr)_minmax(0,1.2fr)_minmax(0,0.9fr)_minmax(0,1fr)_auto]"
            >
              <select
                aria-label="Platform"
                value={row.platform || ""}
                disabled={disabled}
                onChange={(event) => update(index, "platform", event.target.value)}
                className={cell}
              >
                <option value="">Platform</option>
                {platforms.map((platform) => (
                  <option key={platform} value={platform}>
                    {platform}
                  </option>
                ))}
              </select>
              <input
                aria-label="Handle"
                value={row.handle || ""}
                disabled={disabled}
                placeholder="@yourhandle"
                onChange={(event) => update(index, "handle", event.target.value)}
                className={cell}
              />
              <input
                aria-label="Followers"
                value={row.followers || ""}
                disabled={disabled}
                placeholder="4,200"
                onChange={(event) => update(index, "followers", event.target.value)}
                className={cell}
              />
              <input
                aria-label="Average likes or views per post"
                value={row.engagement || ""}
                disabled={disabled}
                placeholder="~300 likes"
                onChange={(event) => update(index, "engagement", event.target.value)}
                className={cell}
              />
              <button
                type="button"
                onClick={() => removeRow(index)}
                disabled={disabled}
                aria-label={`Remove ${row.platform || "platform"}`}
                className="grid h-9 w-9 place-items-center justify-self-end rounded-cn-p-sm border border-cn-p-line text-cn-p-ink-2 transition hover:bg-cn-p-bad-bg hover:text-cn-p-bad disabled:opacity-50"
              >
                <Trash2 className="h-4 w-4" />
              </button>
            </li>
          ))}
        </ul>
      )}

      {rows.length < max && (
        <button
          type="button"
          onClick={addRow}
          disabled={disabled}
          className="mt-2.5 inline-flex items-center gap-1.5 rounded-cn-p-sm border border-cn-p-line px-3 py-2 text-[13px] font-semibold text-cn-p-ink-2 transition hover:text-cn-p-ink disabled:opacity-50"
        >
          <Plus className="h-3.5 w-3.5" />
          Add a platform
        </button>
      )}

      {error ? (
        <p className="mt-1.5 text-[11px] font-semibold text-cn-p-bad">{error}</p>
      ) : (
        field.help && <p className="mt-2 text-[11px] text-cn-p-ink-2">{field.help}</p>
      )}
    </div>
  );
}

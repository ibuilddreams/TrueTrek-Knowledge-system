"use client";

import { Plus, Trash2 } from "lucide-react";
import { MAX_SOCIAL_LINKS } from "@/data/joinTeam";

const FIELD =
  "h-[50px] w-full rounded-cn-sm border border-cn-muted bg-white px-4 text-cn-ink transition-colors duration-150 hover:border-cn-ink-2 focus-visible:outline-2 focus-visible:outline-offset-1 focus-visible:outline-cn-accent";

/**
 * "Other profiles" — the repeater for everywhere else somebody publishes.
 *
 * Three things about it are deliberate.
 *
 * **Each row names where it goes.** A column of bare URLs makes a reviewer
 * open every one to tell a YouTube channel from a personal blog, which is the
 * work this form exists to save; the platform travels with the link all the
 * way into the admin's email.
 *
 * **A row carries its own `id`, assigned by the caller and never the array
 * index.** Keying on the index makes React reuse the wrong `<input>` when a
 * row in the middle is removed, so the row below it inherits the deleted
 * row's text — on a form of free-typed URLs that is a silently wrong answer
 * rather than a visual glitch.
 *
 * **Nothing here is the authority on which platforms are allowed.** The
 * options are served by `GET /join-team/options/` and refused server-side;
 * `data/joinTeam.js` only holds a fallback so the picker still renders when
 * that request fails.
 */
export default function SocialLinksField({
  links,
  platforms,
  onChange,
  onAdd,
  onRemove,
  disabled = false,
}) {
  const atLimit = links.length >= MAX_SOCIAL_LINKS;

  return (
    <fieldset className="m-0 grid min-w-0 gap-3 border-0 p-0">
      {/* The group's own label and description, spaced to the same 1.5 rule
          `JoinForm`'s `FieldShell` uses — it was a `-mt-1` pulling the line
          back under the legend, which is a third spacing rule on one form.
          The description sits above the rows rather than below them because
          it describes a repeater with no rows in it yet, and a note under
          nothing is a note nobody reads. */}
      <div className="grid gap-1.5">
        <legend className="text-cn-sm font-semibold text-cn-ink">
          Other profiles
        </legend>
        <p className="text-cn-xs leading-[1.5] text-cn-muted">
          Anywhere else you publish or teach — a channel, a blog, a portfolio.
          Optional, and up to {MAX_SOCIAL_LINKS}.
        </p>
      </div>

      {links.map((link, index) => {
        const platformId = `join-social-platform-${link.id}`;
        const urlId = `join-social-url-${link.id}`;
        return (
          <div
            key={link.id}
            className="grid gap-2 sm:grid-cols-[minmax(0,13rem)_minmax(0,1fr)_auto] sm:items-start"
          >
            <div className="grid gap-1">
              <label htmlFor={platformId} className="sr-only">
                {`Profile ${index + 1} — where it is`}
              </label>
              <select
                id={platformId}
                className={FIELD}
                disabled={disabled}
                value={link.platform}
                onChange={(event) =>
                  onChange(link.id, { platform: event.target.value })
                }
              >
                {platforms.map((platform) => (
                  <option key={platform.value} value={platform.value}>
                    {platform.label}
                  </option>
                ))}
              </select>
            </div>

            <div className="grid gap-1">
              <label htmlFor={urlId} className="sr-only">
                {`Profile ${index + 1} — link`}
              </label>
              <input
                id={urlId}
                type="url"
                inputMode="url"
                className={FIELD}
                disabled={disabled}
                placeholder="youtube.com/@yourchannel"
                value={link.url}
                onChange={(event) =>
                  onChange(link.id, { url: event.target.value })
                }
              />
            </div>

            <button
              type="button"
              disabled={disabled}
              onClick={() => onRemove(link.id)}
              // Full height on one line with the fields, so the row reads as
              // one control rather than a button floating beside two.
              className="inline-flex h-[50px] items-center justify-center gap-2 rounded-cn-sm border border-cn-rule-strong bg-white px-4 text-cn-sm font-semibold text-cn-ink-2 transition-[border-color,color] duration-150 hover:border-cn-ink hover:text-cn-ink disabled:opacity-60 sm:w-[50px] sm:px-0"
              aria-label={`Remove profile ${index + 1}`}
            >
              <Trash2 className="h-[18px] w-[18px]" />
              <span className="sm:hidden">Remove</span>
            </button>
          </div>
        );
      })}

      <div>
        <button
          type="button"
          onClick={onAdd}
          disabled={disabled || atLimit}
          className="inline-flex h-[42px] items-center gap-2 rounded-cn-sm border border-dashed border-cn-rule-strong bg-white px-4 text-cn-sm font-semibold text-cn-ink transition-[border-color,transform] duration-150 ease-cn-out enabled:hover:-translate-y-px enabled:hover:border-cn-accent enabled:hover:text-cn-accent disabled:opacity-60"
        >
          <Plus className="h-4 w-4" />
          {links.length ? "Add another profile" : "Add a profile"}
        </button>
        {atLimit && (
          <p className="mt-2 text-cn-xs text-cn-muted">
            That&apos;s the lot — {MAX_SOCIAL_LINKS} is plenty for us to get a
            picture of your work.
          </p>
        )}
      </div>
    </fieldset>
  );
}

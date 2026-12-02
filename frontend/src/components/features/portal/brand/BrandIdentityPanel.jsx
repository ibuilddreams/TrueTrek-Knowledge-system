"use client";

import { Palette } from "lucide-react";

/**
 * The brand half of the brand kit: how to sound, and what to use.
 *
 * Shown here and deliberately **not** on the PDF, for the same reason
 * `gaps_to_fill` is not: these are notes to the athlete about everything they
 * post from now on, and a sponsor reading a page about the athlete's own
 * posting voice is reading the wrong document.
 *
 * The palette is also the one piece of invention in a kit otherwise built
 * entirely from the athlete's answers — a colour is a design choice rather
 * than a claim about them — and the panel says so.
 */
export default function BrandIdentityPanel({ voice, palette = [] }) {
  if (!voice && palette.length === 0) return null;

  return (
    <div className="rounded-2xl border border-cn-p-line bg-cn-p-card p-5 shadow-sm">
      <div className="mb-3 flex items-center gap-3">
        <div className="flex h-9 w-9 shrink-0 items-center justify-center rounded-xl border border-cn-p-accent-soft bg-cn-p-soft text-cn-p-accent">
          <Palette className="h-4 w-4" />
        </div>
        <h3 className="text-sm font-bold text-cn-p-ink">Your brand, beyond this page</h3>
      </div>

      {voice && (
        <div className="mb-4">
          <p className="mb-1 text-[11px] font-semibold text-cn-p-ink-2">How you should sound</p>
          <p className="text-[13px] leading-relaxed text-cn-p-ink">{voice}</p>
        </div>
      )}

      {palette.length > 0 && (
        <div>
          <p className="mb-2 text-[11px] font-semibold text-cn-p-ink-2">
            Colours for your own graphics
          </p>
          <ul className="flex flex-wrap gap-2.5">
            {palette.map((color, index) => (
              <li
                key={`${color.hex}-${index}`}
                className="flex items-center gap-2.5 rounded-cn-p-sm border border-cn-p-line bg-cn-p-page py-1.5 pr-3 pl-1.5"
              >
                <span
                  className="h-7 w-7 rounded-lg border border-cn-p-line"
                  style={{ backgroundColor: color.hex }}
                  aria-hidden="true"
                />
                <span className="min-w-0">
                  <span className="block text-[12px] font-semibold text-cn-p-ink">
                    {color.name}
                  </span>
                  <span className="block text-[10px] tabular-nums text-cn-p-ink-2">
                    {color.hex}
                  </span>
                </span>
              </li>
            ))}
          </ul>
          <p className="mt-2.5 text-[11px] text-cn-p-muted">
            A suggestion, not a rule — the colours are the only part of your kit that was
            designed for you rather than taken from your answers.
          </p>
        </div>
      )}
    </div>
  );
}

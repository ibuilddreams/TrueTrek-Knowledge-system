"use client";

import { ListTodo } from "lucide-react";

/**
 * What the kit could not say, because the answers did not cover it.
 *
 * The honest alternative to inventing a number: the builder never fills a gap
 * for the athlete, so every hole it left is reported here as something to go
 * and get. Shown in the portal and deliberately kept off the PDF — it is
 * coaching for the athlete, and on the page it would read to a sponsor as a
 * list of admissions.
 */
export default function BrandKitGapsPanel({ gaps = [] }) {
  if (gaps.length === 0) return null;

  return (
    <div className="rounded-2xl border border-cn-p-line bg-cn-p-card p-5 shadow-sm">
      <div className="mb-3 flex items-center gap-3">
        <div className="flex h-9 w-9 shrink-0 items-center justify-center rounded-xl border border-transparent bg-cn-p-warn-bg text-cn-p-warn">
          <ListTodo className="h-4 w-4" />
        </div>
        <h3 className="text-sm font-bold text-cn-p-ink">Fill these in and rebuild</h3>
        <span className="ml-auto text-[11px] tabular-nums text-cn-p-ink-2">{gaps.length}</span>
      </div>

      <p className="mb-3 text-[11px] leading-relaxed text-cn-p-ink-2">
        Nothing here was guessed for you. These are the things a sponsor looks for that your
        answers did not cover — go and get them, then build your kit again.
      </p>

      <ol className="space-y-2.5">
        {gaps.map((gap, index) => (
          <li key={`${gap}-${index}`} className="flex gap-3">
            <span className="flex h-6 w-6 shrink-0 items-center justify-center rounded-lg bg-cn-p-accent text-[11px] font-bold tabular-nums text-white">
              {index + 1}
            </span>
            <p className="pt-0.5 text-[13px] leading-relaxed text-cn-p-ink">{gap}</p>
          </li>
        ))}
      </ol>
    </div>
  );
}

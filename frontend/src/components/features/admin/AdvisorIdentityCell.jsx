"use client";

import AdvisorAvatar from "@/components/ui/AdvisorAvatar";

/**
 * An advisor's face, name and speciality in one table cell.
 *
 * The photograph goes through `AdvisorAvatar` rather than a bare `<img>` for
 * the reason that component documents: the council is a hand-authored list
 * and a seat can be filled before its portrait arrives, so an advisor with no
 * photograph renders their initial in the same box instead of a broken frame.
 *
 * The headline is the advisor's own (`Cool Nerdz advisor · Money`), generated
 * from the roster rather than written per person, so this cell can never
 * claim a speciality the directory does not hold.
 */
export default function AdvisorIdentityCell({ advisor }) {
  return (
    <span className="flex items-center gap-3">
      <AdvisorAvatar
        name={advisor.name}
        src={advisor.avatar}
        className="h-9 w-9 flex-none rounded-full object-cover text-sm"
        fallbackClassName="bg-cn-p-soft text-cn-p-soft-ink"
      />
      <span className="min-w-0">
        <span className="block truncate font-semibold text-cn-p-ink">{advisor.name}</span>
        <span className="block truncate text-xs text-cn-p-ink-2">
          {advisor.headline || advisor.email}
        </span>
      </span>
    </span>
  );
}

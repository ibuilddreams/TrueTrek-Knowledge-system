"use client";

import { deliveryModeIcon, deliveryModeLabel } from "@/lib/courseDeliveryMode";

// The chip that says which of the three course types a course is — one
// component so the store card, the course page, the portal and the admin
// table can never drift into three spellings of the same thing.
//
// Deliberately *not* colour-coded the way the level pill is: a course type is
// a category, not a severity, and three more coloured chips beside the level
// would read as a ranking the types do not have. The icon is what tells them
// apart at a glance, and it comes from `lib/courseDeliveryMode` so it is the
// same icon everywhere.
//
// `tone="cobalt"` renders the portal skin's pill (the `cn-p-*` tokens, as
// `StatusBadge` does); the default renders the public site's paper chip.

const TONES = {
  paper:
    "inline-flex items-center gap-1.5 rounded-full bg-cn-paper-2 px-2.5 py-[3px] text-cn-xs font-semibold whitespace-nowrap text-cn-ink-2",
  cobalt:
    "inline-flex h-6 flex-none items-center gap-1.5 rounded-full bg-cn-p-neutral-bg px-2.5 text-xs font-semibold whitespace-nowrap text-cn-p-ink-2",
  ink: "inline-flex items-center gap-1.5 rounded-full bg-white/15 px-2.5 py-[3px] text-cn-xs font-semibold whitespace-nowrap text-cn-on-ink",
};

export default function DeliveryModeBadge({
  mode,
  tone = "paper",
  className = "",
}) {
  const label = deliveryModeLabel(mode);
  if (!label) return null;

  const Icon = deliveryModeIcon(mode);

  return (
    <span className={`${TONES[tone] || TONES.paper} ${className}`}>
      {Icon && <Icon aria-hidden="true" className="h-3.5 w-3.5 flex-none" />}
      {label}
    </span>
  );
}

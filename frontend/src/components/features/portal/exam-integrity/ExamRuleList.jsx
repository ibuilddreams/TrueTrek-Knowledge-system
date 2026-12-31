"use client";

import { EXAM_NON_COLLECTION, rulesFor } from "./examRules";

/**
 * What this exam does, and what it deliberately does not.
 *
 * Both halves are rendered together on purpose — see `examRules.js` for why
 * the second one is not decoration.
 */
export default function ExamRuleList({ policy, className = "" }) {
  const rules = rulesFor(policy);
  if (!rules.length) return null;

  return (
    <div className={`flex flex-col gap-3 ${className}`}>
      <ul className="m-0 flex list-none flex-col gap-2.5 p-0">
        {rules.map((rule) => {
          const Icon = rule.icon;
          return (
            <li key={rule.key} className="flex items-start gap-2.5">
              <span className="mt-0.5 grid h-7 w-7 flex-none place-items-center rounded-cn-p-sm bg-cn-p-soft text-cn-p-soft-ink">
                <Icon aria-hidden="true" className="h-4 w-4" />
              </span>
              <span className="min-w-0">
                <span className="block text-sm font-bold text-cn-p-ink">{rule.title}</span>
                <span className="block text-[13px] leading-[1.5] text-cn-p-ink-2">
                  {rule.detail}
                </span>
              </span>
            </li>
          );
        })}
      </ul>

      <ul className="m-0 flex list-none flex-col gap-1.5 rounded-xl bg-cn-p-page p-3 pl-3.5">
        {EXAM_NON_COLLECTION.map((item) => {
          const Icon = item.icon;
          return (
            <li
              key={item.text}
              className="flex items-start gap-2 text-[13px] leading-[1.5] text-cn-p-ink-2"
            >
              <Icon aria-hidden="true" className="mt-0.5 h-3.5 w-3.5 flex-none" />
              <span>{item.text}</span>
            </li>
          );
        })}
      </ul>
    </div>
  );
}

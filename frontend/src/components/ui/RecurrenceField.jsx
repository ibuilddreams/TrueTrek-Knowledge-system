"use client";

import { useId, useMemo } from "react";
import { Repeat } from "lucide-react";
import DateTimePicker from "@/components/ui/DateTimePicker";
import { formatTime, formatWeekdayDate } from "@/lib/datetime";
import {
  END_MODE,
  EMPTY_RECURRENCE,
  FREQUENCY,
  MAX_INTERVAL,
  MAX_OCCURRENCES,
  WEEKDAYS_SUNDAY_FIRST,
  buildOccurrences,
  repeats,
  validate,
} from "@/lib/recurrence";

/**
 * "Repeats weekly on Mon, Wed, Fri until…" — the repeat half of a scheduling
 * form.
 *
 * Its own component because the rule is worth showing rather than describing:
 * the preview underneath lists the dates the server is about to create, so a
 * teacher pressing Schedule on twelve classes has seen twelve dates. A repeat
 * built from a sentence alone is how somebody ends up with a class every day
 * for three months and no quick way back.
 *
 * `value` is the shape in `lib/recurrence.js::EMPTY_RECURRENCE`; the parent
 * converts it with `toPayload` on submit. `startValue` is the picker's
 * `YYYY-MM-DDTHH:mm` for the *first* class — the rule means nothing without
 * it, because "weekly" with no days chosen means "the day this one falls on".
 */

const TONES = {
  porcelain: {
    label: "font-sans text-muted uppercase tracking-widest font-medium text-[11px]",
    panel: "bg-porcelain border border-line rounded-xl",
    field:
      "bg-paper border border-line focus:border-pine rounded-lg text-ink focus:outline-none",
    chip: "border border-line text-muted hover:text-ink hover:border-pine/40",
    chipOn: "bg-pine border-pine text-paper hover:text-paper",
    radio: "accent-pine",
    muted: "text-muted",
    ink: "text-ink",
    previewPanel: "bg-paper border border-line rounded-lg",
    previewRow: "text-ink",
    warn: "text-red-600",
  },
  cobalt: {
    label: "text-[13px] font-semibold text-cn-p-ink",
    panel: "bg-cn-p-page border border-cn-p-line rounded-xl",
    field:
      "bg-cn-p-card border border-cn-p-line-2 focus:border-cn-p-accent rounded-cn-p-sm text-cn-p-ink focus:outline-none",
    chip: "border border-cn-p-line-2 text-cn-p-ink-2 hover:text-cn-p-ink hover:border-cn-p-accent-soft",
    chipOn: "bg-cn-p-accent border-cn-p-accent text-white hover:text-white",
    radio: "accent-cn-p-accent",
    muted: "text-cn-p-ink-2",
    ink: "text-cn-p-ink",
    previewPanel: "bg-cn-p-card border border-cn-p-line rounded-cn-p-sm",
    previewRow: "text-cn-p-ink",
    warn: "text-cn-p-bad",
  },
};

// How many of the generated dates the preview lists before folding the rest
// into a count. Enough to see the pattern — a fortnight of a daily class, or
// four weeks of a twice-weekly one — without a modal that has to be scrolled
// past to reach the Schedule button.
const PREVIEW_LIMIT = 8;

export default function RecurrenceField({
  value = EMPTY_RECURRENCE,
  onChange,
  startValue,
  tone = "porcelain",
  disabled = false,
  error,
}) {
  const T = TONES[tone] ?? TONES.porcelain;
  // Scoped so two of these on one page cannot share a radio group or an
  // id — the scheduler only ever shows one, but a global name is the kind
  // of thing that works until the day it doesn't.
  const groupId = useId();
  const isRepeating = repeats(value);
  const isWeekly = value.frequency === FREQUENCY.WEEKLY;

  const ruleError = useMemo(
    () => (isRepeating ? validate(value, startValue) : null),
    [value, startValue, isRepeating],
  );

  const occurrences = useMemo(
    () => (isRepeating && !ruleError ? buildOccurrences(startValue, value) : []),
    [isRepeating, ruleError, startValue, value],
  );

  const set = (patch) => onChange({ ...value, ...patch });

  const toggleWeekday = (day) => {
    const next = value.weekdays.includes(day)
      ? value.weekdays.filter((item) => item !== day)
      : [...value.weekdays, day];
    set({ weekdays: next.sort((a, b) => a - b) });
  };

  return (
    <div>
      <div className={`flex items-center gap-1.5 mb-1.5 ${T.label}`}>
        <Repeat className="h-3.5 w-3.5" />
        Repeats
      </div>

      <select
        value={value.frequency}
        disabled={disabled}
        onChange={(event) => {
          const frequency = event.target.value;
          // Switching to weekly with nothing ticked would mean "the day the
          // first class falls on" — true, but invisible. The day is ticked
          // for them so the chips say what is about to happen.
          const weekdays =
            frequency === FREQUENCY.WEEKLY && value.weekdays.length === 0
              ? defaultWeekdays(startValue)
              : value.weekdays;
          set({ frequency, weekdays });
        }}
        className={`w-full px-3 py-3 text-sm disabled:opacity-60 cursor-pointer ${T.field}`}
      >
        <option value={FREQUENCY.NONE}>Does not repeat</option>
        <option value={FREQUENCY.DAILY}>Daily</option>
        <option value={FREQUENCY.WEEKLY}>Weekly on chosen days</option>
      </select>

      {isRepeating && (
        <div className={`mt-2 p-3.5 space-y-3.5 ${T.panel}`}>
          {isWeekly && (
            <div>
              <p className={`mb-1.5 text-[11px] font-semibold uppercase tracking-wide ${T.muted}`}>
                On these days
              </p>
              <div className="flex flex-wrap gap-1.5">
                {WEEKDAYS_SUNDAY_FIRST.map((day) => {
                  const active = value.weekdays.includes(day.value);
                  return (
                    <button
                      key={day.value}
                      type="button"
                      disabled={disabled}
                      aria-pressed={active}
                      aria-label={day.short}
                      onClick={() => toggleWeekday(day.value)}
                      className={`h-9 w-9 grid place-items-center rounded-full text-xs font-semibold transition-colors disabled:opacity-60 cursor-pointer ${
                        active ? T.chipOn : T.chip
                      }`}
                    >
                      {day.initial}
                    </button>
                  );
                })}
              </div>
            </div>
          )}

          <div className="flex items-center gap-2 flex-wrap">
            <span className={`text-sm ${T.muted}`}>Every</span>
            <input
              type="number"
              min="1"
              max={MAX_INTERVAL}
              value={value.interval}
              disabled={disabled}
              onChange={(event) => set({ interval: event.target.value })}
              className={`w-16 px-2 py-2 text-sm text-center disabled:opacity-60 ${T.field}`}
            />
            <span className={`text-sm ${T.muted}`}>
              {value.frequency === FREQUENCY.DAILY
                ? Number(value.interval) === 1
                  ? "day"
                  : "days"
                : Number(value.interval) === 1
                  ? "week"
                  : "weeks"}
            </span>
          </div>

          <div className="space-y-2">
            <p className={`text-[11px] font-semibold uppercase tracking-wide ${T.muted}`}>Ends</p>

            <label className="flex items-center gap-2.5 cursor-pointer">
              <input
                type="radio"
                name={`${groupId}-end`}
                checked={value.endMode === END_MODE.COUNT}
                disabled={disabled}
                onChange={() => set({ endMode: END_MODE.COUNT })}
                className={`h-4 w-4 cursor-pointer ${T.radio}`}
              />
              <span className={`text-sm ${T.ink}`}>After</span>
              <input
                type="number"
                min="1"
                max={MAX_OCCURRENCES}
                value={value.count}
                disabled={disabled || value.endMode !== END_MODE.COUNT}
                onChange={(event) => set({ count: event.target.value })}
                className={`w-20 px-2 py-2 text-sm text-center disabled:opacity-50 ${T.field}`}
              />
              <span className={`text-sm ${T.muted}`}>classes</span>
            </label>

            {/* Not a <label> wrapping the whole row: it contains a date
                picker, and a label around an interactive control makes every
                click on the picker toggle the radio as well. The radio and
                its word are labelled together instead. */}
            <div className="flex items-center gap-2.5">
              <input
                id={`${groupId}-until`}
                type="radio"
                name={`${groupId}-end`}
                checked={value.endMode === END_MODE.UNTIL}
                disabled={disabled}
                onChange={() => set({ endMode: END_MODE.UNTIL })}
                className={`h-4 w-4 cursor-pointer ${T.radio}`}
              />
              <label
                htmlFor={`${groupId}-until`}
                className={`text-sm shrink-0 cursor-pointer ${T.ink}`}
              >
                On
              </label>
              <div className="flex-1 min-w-0">
                <DateTimePicker
                  mode="date"
                  tone={tone}
                  value={value.until}
                  onChange={(next) => set({ until: next, endMode: END_MODE.UNTIL })}
                  disabled={disabled || value.endMode !== END_MODE.UNTIL}
                  min={startValue ? startValue.slice(0, 10) : "today"}
                  placeholder="mm/dd/yyyy"
                />
              </div>
            </div>
          </div>

          {(ruleError || error) && (
            <p className={`text-xs ${T.warn}`}>{ruleError || error}</p>
          )}

          {occurrences.length > 1 && (
            <div className={`p-3 ${T.previewPanel}`}>
              <p className={`mb-2 text-[11px] font-semibold uppercase tracking-wide ${T.muted}`}>
                {occurrences.length} classes will be scheduled
              </p>
              <ul className="space-y-1">
                {occurrences.slice(0, PREVIEW_LIMIT).map((occurrence) => (
                  <li key={occurrence.toISOString()} className={`text-xs ${T.previewRow}`}>
                    {formatWeekdayDate(occurrence, { year: true })} ·{" "}
                    {formatTime(occurrence)}
                  </li>
                ))}
              </ul>
              {occurrences.length > PREVIEW_LIMIT && (
                <p className={`mt-1.5 text-xs ${T.muted}`}>
                  + {occurrences.length - PREVIEW_LIMIT} more, through{" "}
                  {formatWeekdayDate(occurrences[occurrences.length - 1], { year: true })}
                </p>
              )}
              <p className={`mt-2 text-[11px] ${T.muted}`}>
                Each one is its own class with its own room, recording and register.
                Students are notified once about the whole series.
              </p>
            </div>
          )}
        </div>
      )}
    </div>
  );
}

/** The weekday the first class already falls on — Monday = 0. */
function defaultWeekdays(startValue) {
  const match = String(startValue || "").match(/^(\d{4})-(\d{2})-(\d{2})/);
  if (!match) return [];
  const [, year, month, day] = match;
  const weekday = (new Date(Date.UTC(Number(year), Number(month) - 1, Number(day))).getUTCDay() + 6) % 7;
  return [weekday];
}

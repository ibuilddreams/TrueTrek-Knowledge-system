"use client";

import { useEffect, useLayoutEffect, useMemo, useRef, useState } from "react";
import { createPortal } from "react-dom";
import { Calendar, ChevronLeft, ChevronRight, Clock, X } from "lucide-react";
import {
  APP_TIME_ZONE_LABEL,
  daysInMonth,
  firstWeekdayOfMonth,
  formatDate,
  formatMonthYear,
  formatTime,
  fromZonedParts,
  todayZoned,
  toZonedParts,
} from "@/lib/datetime";

/**
 * A date (and optionally time) field written the American way.
 *
 * This exists because `<input type="datetime-local">` cannot be made to do
 * either half of what this platform needs. Its display format is the
 * *browser's* locale — which is why the same form reads `dd/mm/yyyy` on one
 * machine and `mm/dd/yyyy` on another, with nothing in the app able to say
 * which — and the value it produces is a naive wall clock the surrounding code
 * then has to read on the browser's own timezone. A teacher scheduling from
 * outside the United States therefore set classes for an hour nobody on the
 * course expected.
 *
 * So the control owns both: it always renders MM/DD/YYYY on a 12-hour clock,
 * and every value it reads or writes is on the programme's own clock
 * (`lib/datetime.js`), with the zone named on the face of it rather than
 * assumed. The popup is portalled to `document.body` for the same reason
 * `SearchableSelect`'s is — these fields live inside modals, and a calendar
 * rendered in flow is clipped by the first scroll container above it.
 *
 * ## Value contract
 *
 * `value` and `onChange` speak `YYYY-MM-DDTHH:mm` (or `YYYY-MM-DD` in date
 * mode), **read as Eastern time**. That is deliberately the same string shape
 * the native input used, so a form swapping to this control changes one import
 * and one line — but it is no longer the browser's clock talking, so the
 * conversion on submit must go through `dateTimeInputValueToIso` rather than
 * `new Date(...)`.
 */

const PALETTES = {
  porcelain: {
    label: "font-sans text-muted block uppercase tracking-widest mb-1.5 font-medium text-[11px]",
    trigger:
      "px-4 py-3 bg-porcelain border border-line hover:border-pine/40 rounded-xl text-ink",
    triggerOpen: "border-pine bg-paper",
    placeholder: "text-muted",
    icon: "text-muted",
    popup: "bg-paper border border-line rounded-xl shadow-elevated",
    navButton: "text-muted hover:text-ink hover:bg-porcelain",
    monthLabel: "font-sans font-semibold text-ink",
    weekday: "text-muted",
    day: "text-ink hover:bg-porcelain",
    dayMuted: "text-muted/50",
    daySelected: "bg-pine text-paper hover:bg-pine",
    dayToday: "ring-1 ring-pine/40",
    dayDisabled: "text-muted/30 cursor-not-allowed hover:bg-transparent",
    divider: "border-line",
    timeLabel: "text-muted",
    timeField:
      "bg-porcelain border border-line focus:border-pine rounded-lg text-ink",
    meridiem: "border border-line text-muted hover:text-ink",
    meridiemOn: "bg-pine border-pine text-paper hover:text-paper",
    footerButton: "text-muted hover:text-ink",
    zone: "text-muted",
  },
  cobalt: {
    label: "block mb-1.5 text-[13px] font-semibold text-cn-p-ink",
    trigger:
      "px-3 py-3 bg-cn-p-card border border-cn-p-line-2 hover:border-cn-p-accent-soft rounded-cn-p-sm text-cn-p-ink",
    triggerOpen: "border-cn-p-accent",
    placeholder: "text-cn-p-muted",
    icon: "text-cn-p-ink-2",
    popup: "bg-cn-p-card border border-cn-p-line rounded-cn-p-sm shadow-cn-p",
    navButton: "text-cn-p-ink-2 hover:text-cn-p-ink hover:bg-cn-p-page",
    monthLabel: "font-semibold text-cn-p-ink",
    weekday: "text-cn-p-muted",
    day: "text-cn-p-ink hover:bg-cn-p-page",
    dayMuted: "text-cn-p-muted/60",
    daySelected: "bg-cn-p-accent text-white hover:bg-cn-p-accent",
    dayToday: "ring-1 ring-cn-p-accent/40",
    dayDisabled: "text-cn-p-muted/40 cursor-not-allowed hover:bg-transparent",
    divider: "border-cn-p-line",
    timeLabel: "text-cn-p-ink-2",
    timeField:
      "bg-cn-p-page border border-cn-p-line-2 focus:border-cn-p-accent rounded-cn-p-sm text-cn-p-ink",
    meridiem: "border border-cn-p-line-2 text-cn-p-ink-2 hover:text-cn-p-ink",
    meridiemOn: "bg-cn-p-accent border-cn-p-accent text-white hover:text-white",
    footerButton: "text-cn-p-ink-2 hover:text-cn-p-ink",
    zone: "text-cn-p-muted",
  },
};

// US weeks start on Sunday. `lib/datetime` counts weekdays from Monday
// (Python's convention, which is what the repeat rule sends to the server), so
// the grid rotates them here rather than the shared module picking a side.
const WEEKDAY_HEADS = ["S", "M", "T", "W", "T", "F", "S"];
const POPUP_ESTIMATED_HEIGHT = 420;
const POPUP_WIDTH = 300;

const pad = (number) => String(number).padStart(2, "0");

/** `YYYY-MM-DDTHH:mm` → the numbers behind it, without a timezone in sight. */
function parseValue(value, { withTime }) {
  const match = String(value || "").match(
    /^(\d{4})-(\d{2})-(\d{2})(?:[T ](\d{2}):(\d{2}))?/,
  );
  if (!match) return null;
  const [, year, month, day, hour, minute] = match;
  return {
    year: Number(year),
    month: Number(month),
    day: Number(day),
    hour: withTime ? Number(hour ?? 0) : 0,
    minute: withTime ? Number(minute ?? 0) : 0,
  };
}

function serialise(parts, { withTime }) {
  const date = `${parts.year}-${pad(parts.month)}-${pad(parts.day)}`;
  return withTime ? `${date}T${pad(parts.hour)}:${pad(parts.minute)}` : date;
}

/** A day, as the inclusive floor a `min` prop describes. */
function floorFromProp(min) {
  if (!min) return null;
  if (min === "today") return todayZoned();
  const parsed = parseValue(min, { withTime: false });
  if (parsed) return { year: parsed.year, month: parsed.month, day: parsed.day };
  const zoned = toZonedParts(min);
  return zoned ? { year: zoned.year, month: zoned.month, day: zoned.day } : null;
}

const asNumber = ({ year, month, day }) => year * 10000 + month * 100 + day;

export default function DateTimePicker({
  label,
  value,
  onChange,
  mode = "datetime",
  tone = "porcelain",
  disabled = false,
  // "today", a `YYYY-MM-DD`, or anything `toZonedParts` reads. The earliest
  // day that can be picked — a class in the past is the mistake worth
  // catching, and greying the days out says so before the save button does.
  min,
  placeholder,
  hint,
  error,
  id,
  className = "",
}) {
  const P = PALETTES[tone] ?? PALETTES.porcelain;
  const withTime = mode === "datetime";

  const [isOpen, setIsOpen] = useState(false);
  const [popupStyle, setPopupStyle] = useState(null);
  const containerRef = useRef(null);
  const triggerRef = useRef(null);
  const popupRef = useRef(null);

  const selected = useMemo(() => parseValue(value, { withTime }), [value, withTime]);
  const today = useMemo(() => todayZoned(), []);
  const floor = useMemo(() => floorFromProp(min), [min]);

  // Which month the grid is showing. Its own state, because paging through
  // months must not change the chosen date — and it re-centres on the value
  // whenever the popup is opened, so reopening never leaves the user looking
  // at a month they wandered to last time.
  const [view, setView] = useState(() => ({
    year: selected?.year ?? today.year,
    month: selected?.month ?? today.month,
  }));

  useEffect(() => {
    if (!isOpen) return;
    setView({
      year: selected?.year ?? today.year,
      month: selected?.month ?? today.month,
    });
  }, [isOpen]); // eslint-disable-line react-hooks/exhaustive-deps

  // Same two listeners, and the same reason, as `SearchableSelect`: these
  // fields sit inside a Modal whose backdrop closes the dialog, so the click
  // that dismisses the calendar is swallowed before it reaches the backdrop —
  // otherwise one click shuts the calendar *and* throws the form away.
  const isOpenRef = useRef(false);
  const swallowNextClickRef = useRef(false);
  useEffect(() => {
    isOpenRef.current = isOpen;
  }, [isOpen]);

  useEffect(() => {
    const handleMouseDown = (event) => {
      swallowNextClickRef.current = false;
      if (!isOpenRef.current) return;
      if (containerRef.current?.contains(event.target)) return;
      if (popupRef.current?.contains(event.target)) return;
      setIsOpen(false);
      swallowNextClickRef.current = true;
    };
    const handleClickCapture = (event) => {
      if (!swallowNextClickRef.current) return;
      swallowNextClickRef.current = false;
      event.stopPropagation();
    };
    const handleKeyDown = (event) => {
      if (event.key === "Escape" && isOpenRef.current) {
        event.stopPropagation();
        setIsOpen(false);
      }
    };
    document.addEventListener("mousedown", handleMouseDown);
    document.addEventListener("click", handleClickCapture, true);
    document.addEventListener("keydown", handleKeyDown, true);
    return () => {
      document.removeEventListener("mousedown", handleMouseDown);
      document.removeEventListener("click", handleClickCapture, true);
      document.removeEventListener("keydown", handleKeyDown, true);
    };
  }, []);

  useLayoutEffect(() => {
    if (!isOpen || !triggerRef.current) return;
    const updatePosition = () => {
      const rect = triggerRef.current.getBoundingClientRect();
      const spaceBelow = window.innerHeight - rect.bottom;
      const spaceAbove = rect.top;
      const openUpward = spaceBelow < POPUP_ESTIMATED_HEIGHT && spaceAbove > spaceBelow;
      const width = Math.max(POPUP_WIDTH, Math.min(rect.width, 360));
      // Kept on screen horizontally as well as vertically: these fields are
      // often half-width in a two-column grid near the right edge.
      const left = Math.min(Math.max(8, rect.left), window.innerWidth - width - 8);
      setPopupStyle({
        position: "fixed",
        left,
        width,
        ...(openUpward
          ? { bottom: window.innerHeight - rect.top + 8, maxHeight: spaceAbove - 16 }
          : { top: rect.bottom + 8, maxHeight: spaceBelow - 16 }),
      });
    };
    updatePosition();
    window.addEventListener("scroll", updatePosition, true);
    window.addEventListener("resize", updatePosition);
    return () => {
      window.removeEventListener("scroll", updatePosition, true);
      window.removeEventListener("resize", updatePosition);
    };
  }, [isOpen]);

  const emit = (parts) => onChange(serialise(parts, { withTime }));

  const handlePickDay = (day) => {
    const base = selected || {
      // A first pick with no time yet lands on the next whole hour rather
      // than on midnight — 12:00 AM is almost never the class anybody meant,
      // and a date that silently carries one is the mistake this avoids.
      ...nextWholeHour(),
    };
    emit({ ...base, year: view.year, month: view.month, day });
    if (!withTime) setIsOpen(false);
  };

  const handleTimeChange = (next) => {
    const base = selected || { ...today, hour: 9, minute: 0 };
    emit({ ...base, ...next });
  };

  const handleClear = () => {
    onChange("");
    setIsOpen(false);
  };

  const handleToday = () => {
    const base = selected || nextWholeHour();
    setView({ year: today.year, month: today.month });
    emit({ ...base, ...today });
    if (!withTime) setIsOpen(false);
  };

  const shiftMonth = (delta) => {
    setView((prev) => {
      const index = prev.year * 12 + (prev.month - 1) + delta;
      return { year: Math.floor(index / 12), month: (index % 12) + 1 };
    });
  };

  const grid = useMemo(() => buildGrid(view.year, view.month), [view.year, view.month]);

  const displayText = useMemo(() => {
    if (!selected) return "";
    const instant = fromZonedParts(selected);
    if (!instant) return "";
    return withTime
      ? `${formatDate(instant)}, ${formatTime(instant)}`
      : formatDate(instant);
  }, [selected, withTime]);

  const hour12 = selected ? to12Hour(selected.hour) : null;

  const popup = isOpen && popupStyle && (
    <div
      ref={popupRef}
      style={popupStyle}
      className={`z-[200] overflow-auto p-3 ${P.popup}`}
      role="dialog"
      aria-label={label || "Choose a date"}
    >
      <div className="flex items-center justify-between mb-2">
        <button
          type="button"
          onClick={() => shiftMonth(-1)}
          aria-label="Previous month"
          className={`h-8 w-8 grid place-items-center rounded-lg transition-colors cursor-pointer ${P.navButton}`}
        >
          <ChevronLeft className="h-4 w-4" />
        </button>
        <span className={`text-sm ${P.monthLabel}`}>
          {formatMonthYear(fromZonedParts({ year: view.year, month: view.month, day: 1, hour: 12 }))}
        </span>
        <button
          type="button"
          onClick={() => shiftMonth(1)}
          aria-label="Next month"
          className={`h-8 w-8 grid place-items-center rounded-lg transition-colors cursor-pointer ${P.navButton}`}
        >
          <ChevronRight className="h-4 w-4" />
        </button>
      </div>

      <div className="grid grid-cols-7 gap-0.5 mb-1">
        {WEEKDAY_HEADS.map((head, index) => (
          <span
            key={`${head}-${index}`}
            className={`h-7 grid place-items-center text-[11px] font-semibold uppercase ${P.weekday}`}
          >
            {head}
          </span>
        ))}
      </div>

      <div className="grid grid-cols-7 gap-0.5">
        {grid.map((cell, index) => {
          if (cell === null) return <span key={`blank-${index}`} className="h-9" />;
          const cellDate = { year: view.year, month: view.month, day: cell };
          const selectedHere =
            selected &&
            selected.year === view.year &&
            selected.month === view.month &&
            selected.day === cell;
          const isToday =
            today.year === view.year && today.month === view.month && today.day === cell;
          const isBlocked = floor ? asNumber(cellDate) < asNumber(floor) : false;
          return (
            <button
              key={cell}
              type="button"
              disabled={isBlocked}
              onClick={() => handlePickDay(cell)}
              aria-current={selectedHere ? "date" : undefined}
              className={`h-9 grid place-items-center rounded-lg text-sm transition-colors cursor-pointer disabled:cursor-not-allowed ${
                isBlocked
                  ? P.dayDisabled
                  : selectedHere
                    ? P.daySelected
                    : `${P.day} ${isToday ? P.dayToday : ""}`
              }`}
            >
              {cell}
            </button>
          );
        })}
      </div>

      {withTime && (
        <div className={`mt-3 pt-3 border-t ${P.divider}`}>
          <div className={`flex items-center gap-1.5 mb-2 text-[11px] font-semibold uppercase tracking-wide ${P.timeLabel}`}>
            <Clock className="h-3.5 w-3.5" />
            Time
            <span className={`ml-auto normal-case tracking-normal font-normal ${P.zone}`}>
              {APP_TIME_ZONE_LABEL}
            </span>
          </div>
          <div className="flex items-center gap-2">
            <select
              aria-label="Hour"
              value={hour12 ? hour12.hour : 9}
              onChange={(event) =>
                handleTimeChange({
                  hour: to24Hour(Number(event.target.value), hour12?.meridiem || "AM"),
                })
              }
              className={`flex-1 min-w-0 px-2 py-2 text-sm focus:outline-none cursor-pointer ${P.timeField}`}
            >
              {Array.from({ length: 12 }, (_, index) => index + 1).map((hour) => (
                <option key={hour} value={hour}>
                  {pad(hour)}
                </option>
              ))}
            </select>
            <span className={`text-sm ${P.timeLabel}`}>:</span>
            <select
              aria-label="Minute"
              value={selected ? selected.minute : 0}
              onChange={(event) => handleTimeChange({ minute: Number(event.target.value) })}
              className={`flex-1 min-w-0 px-2 py-2 text-sm focus:outline-none cursor-pointer ${P.timeField}`}
            >
              {Array.from({ length: 60 }, (_, index) => index).map((minute) => (
                <option key={minute} value={minute}>
                  {pad(minute)}
                </option>
              ))}
            </select>
            <div className="flex rounded-lg overflow-hidden">
              {["AM", "PM"].map((meridiem) => {
                const active = (hour12?.meridiem || "AM") === meridiem;
                return (
                  <button
                    key={meridiem}
                    type="button"
                    onClick={() =>
                      handleTimeChange({
                        hour: to24Hour(hour12?.hour || 9, meridiem),
                      })
                    }
                    className={`px-2.5 py-2 text-xs font-semibold transition-colors cursor-pointer ${
                      active ? P.meridiemOn : P.meridiem
                    }`}
                  >
                    {meridiem}
                  </button>
                );
              })}
            </div>
          </div>
        </div>
      )}

      <div className={`mt-3 pt-3 border-t flex items-center justify-between ${P.divider}`}>
        <button
          type="button"
          onClick={handleClear}
          className={`text-xs font-semibold transition-colors cursor-pointer ${P.footerButton}`}
        >
          Clear
        </button>
        <div className="flex items-center gap-3">
          <button
            type="button"
            onClick={handleToday}
            className={`text-xs font-semibold transition-colors cursor-pointer ${P.footerButton}`}
          >
            Today
          </button>
          {withTime && (
            <button
              type="button"
              onClick={() => setIsOpen(false)}
              className={`text-xs font-semibold transition-colors cursor-pointer ${P.footerButton}`}
            >
              Done
            </button>
          )}
        </div>
      </div>
    </div>
  );

  return (
    <div ref={containerRef} className={className}>
      {label && (
        <label htmlFor={id} className={P.label}>
          {label}
        </label>
      )}
      {/* The clear control is a sibling of the trigger rather than a child of
          it: one button inside another is what a nested interactive element
          means to a screen reader, and "clear" and "open the calendar" are two
          different actions. It is laid over the trigger's right-hand padding,
          which is what makes them read as one field. */}
      <div className="relative">
        <button
          id={id}
          ref={triggerRef}
          type="button"
          disabled={disabled}
          onClick={() => setIsOpen((open) => !open)}
          aria-haspopup="dialog"
          aria-expanded={isOpen}
          className={`w-full flex items-center gap-2 text-left text-sm transition-colors disabled:opacity-60 disabled:cursor-not-allowed cursor-pointer ${
            P.trigger
          } ${isOpen ? P.triggerOpen : ""} ${displayText && !disabled ? "pr-9" : ""}`}
        >
          <Calendar className={`h-4 w-4 shrink-0 ${P.icon}`} />
          <span className={`flex-1 min-w-0 truncate ${displayText ? "" : P.placeholder}`}>
            {displayText ||
              placeholder ||
              (withTime ? "mm/dd/yyyy, --:-- --" : "mm/dd/yyyy")}
          </span>
        </button>
        {displayText && !disabled && (
          <button
            type="button"
            aria-label="Clear date"
            onClick={() => onChange("")}
            className={`absolute inset-y-0 right-2.5 my-auto grid place-items-center h-5 w-5 rounded-full transition-opacity cursor-pointer ${P.icon} hover:opacity-70`}
          >
            <X className="h-3.5 w-3.5" />
          </button>
        )}
      </div>
      {hint && !error && <p className={`mt-1.5 text-[11px] ${P.zone}`}>{hint}</p>}
      {error && <p className="mt-1 text-xs text-red-600">{error}</p>}
      {typeof document !== "undefined" && popup ? createPortal(popup, document.body) : null}
    </div>
  );
}

/** The next whole hour on the programme's clock, as picker parts. */
function nextWholeHour() {
  const parts = toZonedParts(new Date(Date.now() + 60 * 60 * 1000));
  return { ...parts, minute: 0 };
}

function to12Hour(hour24) {
  const meridiem = hour24 >= 12 ? "PM" : "AM";
  const hour = hour24 % 12 === 0 ? 12 : hour24 % 12;
  return { hour, meridiem };
}

function to24Hour(hour12, meridiem) {
  const base = hour12 % 12;
  return meridiem === "PM" ? base + 12 : base;
}

/** A month as 7-column rows, Sunday first, with leading blanks. */
function buildGrid(year, month) {
  // `firstWeekdayOfMonth` counts from Monday; US calendars start on Sunday.
  const leading = (firstWeekdayOfMonth(year, month) + 1) % 7;
  const total = daysInMonth(year, month);
  return [
    ...Array.from({ length: leading }, () => null),
    ...Array.from({ length: total }, (_, index) => index + 1),
  ];
}

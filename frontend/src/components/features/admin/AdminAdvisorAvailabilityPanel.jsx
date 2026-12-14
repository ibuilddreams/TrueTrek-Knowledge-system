"use client";

import { useMemo } from "react";
import { CalendarCheck2 } from "lucide-react";
import { formatPlainTime } from "@/lib/adminFormatters";
import { APP_TIME_ZONE_LABEL } from "@/lib/datetime";
import {
  WEEKDAYS,
  trimTime,
} from "@/components/features/portal/advisor/advisorMeetingUtils";
import PortalCard from "@/components/features/portal/shell/PortalCard";
import {
  PortalEmpty,
  PortalKicker,
  PortalPill,
} from "@/components/features/portal/shell/PortalUI";

/**
 * The weekly pattern this advisor takes meetings in, read-only.
 *
 * Deliberately not `AvailabilityEditor`: that component writes to
 * `PUT /advisor/availability/`, which is scoped to `request.user` and has no
 * shape of request that edits somebody else's calendar. An advisor's
 * availability is also a statement about their own week — an admin changing
 * it would be committing a colleague to hours they never offered — so this
 * reports it and nothing more.
 *
 * The windows arrive with the advisor in one payload rather than from an
 * endpoint of their own, so there is no second spinner here.
 *
 * Times are the advisor's own wall-clock windows on the programme's clock
 * (`AdvisorAvailability` stores a weekday plus naive local times), which is
 * why they go through `formatPlainTime` — the plain-time formatter that
 * reads the string's digits — rather than through a datetime formatter that
 * would need an instant this value does not carry. The zone is **named in the
 * header** for the same reason the advisor's own editor names it: a bare
 * "9:00 AM" over a window is a right answer dressed as a wrong one for
 * anybody who assumes it is their own clock.
 */
export default function AdminAdvisorAvailabilityPanel({
  windows = [],
  slotMinutes,
  advisorName,
}) {
  const byWeekday = useMemo(
    () =>
      WEEKDAYS.map((day) => ({
        ...day,
        windows: windows
          .filter((window) => window.weekday === day.value)
          .sort((a, b) => trimTime(a.start_time).localeCompare(trimTime(b.start_time))),
      })),
    [windows],
  );

  const hasAny = windows.length > 0;

  if (!hasAny) {
    return (
      <PortalCard>
        <PortalEmpty
          icon={CalendarCheck2}
          title="No availability set"
          text={`${advisorName || "This advisor"} has not said when they are free, so nobody can book a meeting with them yet. Only they can set it, from their own portal.`}
        />
      </PortalCard>
    );
  }

  return (
    <PortalCard className="p-5">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <PortalKicker>Weekly pattern</PortalKicker>
        <span className="text-[13px] text-cn-p-ink-2">
          {/*
            The zone is named beside the hours rather than left to the reader,
            for the reason the advisor's own editor names it: these are
            wall-clock times on the programme's one clock, and an admin
            checking why somebody is bookable at an odd hour needs to know
            which clock they are reading.
          */}
          {slotMinutes ? `Booked in ${slotMinutes}-minute slots · ` : ""}
          All times {APP_TIME_ZONE_LABEL}
        </span>
      </div>

      <div className="mt-4 grid gap-2">
        {byWeekday.map((day) => (
          <div
            key={day.value}
            className="flex flex-wrap items-center gap-3 rounded-cn-p-sm bg-cn-p-page px-3.5 py-3"
          >
            <span className="w-24 flex-none text-sm font-semibold text-cn-p-ink">
              {day.label}
            </span>
            {day.windows.length === 0 ? (
              <span className="text-[13px] text-cn-p-muted">Not available</span>
            ) : (
              <span className="flex flex-wrap gap-2">
                {day.windows.map((window) => (
                  <PortalPill
                    key={window.id}
                    tone={window.is_active ? "blue" : "neutral"}
                    title={window.is_active ? undefined : "Paused by the advisor"}
                  >
                    {formatPlainTime(window.start_time)} –{" "}
                    {formatPlainTime(window.end_time)}
                    {!window.is_active && " · paused"}
                  </PortalPill>
                ))}
              </span>
            )}
          </div>
        ))}
      </div>

      <p className="mt-4 text-[13px] text-cn-p-ink-2">
        Only the advisor can change this, from their own portal. Withdrawing a window
        frees future slots and never cancels meetings already in their diary.
      </p>
    </PortalCard>
  );
}

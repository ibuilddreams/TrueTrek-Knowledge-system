"use client";

import { useEffect, useState } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { Clock, Plus, Trash2 } from "lucide-react";
import {
  getMyAdvisorAvailability,
  saveMyAdvisorAvailability,
} from "@/services/advisorService";
import { getApiErrorMessage } from "@/lib/apiErrors";
import { toastError, toastSuccess } from "@/lib/toast";
import Loader from "@/components/ui/Loader";
import PortalCard from "../shell/PortalCard";
import { PortalButton, PortalKicker } from "../shell/PortalUI";
import { APP_TIME_ZONE_LABEL } from "@/lib/datetime";
import { WEEKDAYS, formatWindowRange, trimTime } from "./advisorMeetingUtils";

/**
 * The advisor's weekly pattern — "Tuesday afternoons", not two hundred
 * appointments.
 *
 * Saving replaces the whole pattern in one request
 * (`advisor/meetings.py::set_availability`), which is why this edits a local
 * draft and submits it as a list rather than issuing a call per row: a
 * half-applied pattern would leave a window the advisor deleted still taking
 * bookings.
 *
 * Withdrawing a window frees future slots and never touches meetings already
 * in the diary. That is stated on the screen, because the opposite guess —
 * that clearing your calendar cancels your appointments — is the dangerous
 * one for somebody who is expected to turn up.
 *
 * **Which clock these hours are on is said on the screen, not assumed.** They
 * are wall-clock times on the programme's single timezone (US Eastern,
 * `lib/datetime.js`; the server names it in the payload rather than letting
 * this file hard-code one), which is the same clock the student booking them
 * reads — so an advisor and a student can never be looking at two different
 * numbers for one half hour. An advisor who assumed these were their own
 * local hours would be offering a time they are nowhere near, and nothing on
 * the old screen said otherwise: this banner and the ET suffix on every row
 * are that gap closed.
 */
export default function AvailabilityEditor() {
  const queryClient = useQueryClient();
  const [draft, setDraft] = useState(null);

  const availabilityQuery = useQuery({
    queryKey: ["advisorAvailability"],
    queryFn: async () => {
      const response = await getMyAdvisorAvailability();
      return response?.data || { windows: [], slot_minutes: 30 };
    },
  });

  useEffect(() => {
    if (availabilityQuery.data && draft === null) {
      setDraft(
        (availabilityQuery.data.windows || []).map((window) => ({
          weekday: window.weekday,
          start_time: trimTime(window.start_time),
          end_time: trimTime(window.end_time),
        })),
      );
    }
  }, [availabilityQuery.data, draft]);

  const saveMutation = useMutation({
    mutationFn: () =>
      saveMyAdvisorAvailability(
        draft.map((window) => ({
          weekday: Number(window.weekday),
          start_time: window.start_time,
          end_time: window.end_time,
          is_active: true,
        })),
      ),
    onSuccess: () => {
      toastSuccess("Availability saved.");
      queryClient.invalidateQueries({ queryKey: ["advisorAvailability"] });
      queryClient.invalidateQueries({ queryKey: ["advisorSlots"] });
    },
    onError: (error) =>
      toastError(getApiErrorMessage(error, "That could not be saved. Check the times.")),
  });

  const zoneLabel = availabilityQuery.data?.time_zone?.label || APP_TIME_ZONE_LABEL;

  if (availabilityQuery.isLoading || draft === null) {
    return (
      <PortalCard className="p-10">
        <Loader fullScreen={false} tone="portal" label="Loading your availability..." />
      </PortalCard>
    );
  }

  const update = (index, patch) =>
    setDraft((current) =>
      current.map((window, i) => (i === index ? { ...window, ...patch } : window)),
    );

  const invalid = draft.some(
    (window) => !window.start_time || !window.end_time || window.end_time <= window.start_time,
  );

  return (
    <PortalCard className="grid gap-5 p-5">
      <div>
        <PortalKicker>When you take meetings</PortalKicker>
        <p className="mt-2 text-sm text-cn-p-ink-2">
          Students can only book inside these windows, cut into{" "}
          {availabilityQuery.data?.slot_minutes ?? 30}-minute slots. Removing a
          window frees future slots — it never cancels a meeting already in your
          diary.
        </p>
      </div>

      {/*
        Which clock these hours are on, said rather than assumed. Cool Nerds
        runs on one timezone for everybody — an advisor, a teacher and a
        student all read the same "9:00 AM ET" — so an advisor filling this in
        from another country is stating Eastern hours, not their own. Without
        this they had no way to know, and the times they set reached students
        looking nothing like what they typed.
      */}
      <div className="flex items-start gap-2.5 rounded-cn-p-sm border border-cn-p-line bg-cn-p-page p-3.5">
        <Clock className="mt-0.5 h-4 w-4 shrink-0 text-cn-p-accent" />
        <p className="text-sm text-cn-p-ink-2">
          <span className="font-bold text-cn-p-ink">
            All times here are Eastern time ({zoneLabel}).
          </span>{" "}
          Cool Nerds runs on one clock, so the hours you set are the hours your
          students see — wherever either of you is. If you are not in Eastern
          time, convert your own hours before entering them.
        </p>
      </div>

      {draft.length === 0 && (
        <p className="rounded-cn-p-sm bg-cn-p-warn-bg p-3.5 text-sm text-cn-p-warn">
          You have no availability set, so nobody can book you. Students can
          still send you questions.
        </p>
      )}

      <div className="grid gap-3">
        {draft.map((window, index) => (
          <div
            key={index}
            className="flex flex-wrap items-end gap-3 rounded-cn-p-sm border border-cn-p-line p-3.5"
          >
            <div className="grid gap-1.5">
              <label
                htmlFor={`weekday-${index}`}
                className="text-xs font-bold tracking-[0.1em] text-cn-p-muted uppercase"
              >
                Day
              </label>
              <select
                id={`weekday-${index}`}
                value={window.weekday}
                onChange={(event) => update(index, { weekday: Number(event.target.value) })}
                className="rounded-cn-p-sm border border-cn-p-line-2 bg-cn-p-card px-3 py-2 text-sm text-cn-p-ink focus-visible:outline-2 focus-visible:outline-offset-1 focus-visible:outline-cn-p-accent"
              >
                {WEEKDAYS.map((day) => (
                  <option key={day.value} value={day.value}>
                    {day.label}
                  </option>
                ))}
              </select>
            </div>

            <div className="grid gap-1.5">
              <label
                htmlFor={`start-${index}`}
                className="text-xs font-bold tracking-[0.1em] text-cn-p-muted uppercase"
              >
                From
              </label>
              <input
                id={`start-${index}`}
                type="time"
                value={window.start_time}
                onChange={(event) => update(index, { start_time: event.target.value })}
                className="rounded-cn-p-sm border border-cn-p-line-2 bg-cn-p-card px-3 py-2 text-sm text-cn-p-ink focus-visible:outline-2 focus-visible:outline-offset-1 focus-visible:outline-cn-p-accent"
              />
            </div>

            <div className="grid gap-1.5">
              <label
                htmlFor={`end-${index}`}
                className="text-xs font-bold tracking-[0.1em] text-cn-p-muted uppercase"
              >
                Until
              </label>
              <input
                id={`end-${index}`}
                type="time"
                value={window.end_time}
                onChange={(event) => update(index, { end_time: event.target.value })}
                className="rounded-cn-p-sm border border-cn-p-line-2 bg-cn-p-card px-3 py-2 text-sm text-cn-p-ink focus-visible:outline-2 focus-visible:outline-offset-1 focus-visible:outline-cn-p-accent"
              />
            </div>

            {window.end_time && window.start_time && window.end_time <= window.start_time ? (
              <p className="w-full text-xs text-cn-p-bad">
                This window has to end after it starts.
              </p>
            ) : (
              // The same window read back in the 12-hour style with its zone
              // on it, because the <input type="time"> above renders on the
              // browser's locale and says nothing about which clock it means.
              <p className="w-full text-xs text-cn-p-muted sm:w-auto">
                {formatWindowRange(window.start_time, window.end_time, zoneLabel)}
              </p>
            )}

            <button
              type="button"
              aria-label={`Remove the ${WEEKDAYS[window.weekday]?.label || ""} window`}
              onClick={() => setDraft((current) => current.filter((_, i) => i !== index))}
              className="ml-auto grid h-10 w-10 place-items-center rounded-cn-p-sm text-cn-p-muted transition-colors duration-150 hover:bg-cn-p-bad-bg hover:text-cn-p-bad"
            >
              <Trash2 className="h-4 w-4" />
            </button>
          </div>
        ))}
      </div>

      <div className="flex flex-wrap items-center gap-3">
        <PortalButton
          variant="sec"
          onClick={() =>
            setDraft((current) => [
              ...current,
              { weekday: 0, start_time: "09:00", end_time: "11:00" },
            ])
          }
        >
          <Plus className="h-4 w-4" />
          Add a window
        </PortalButton>
        <PortalButton
          disabled={invalid || saveMutation.isPending}
          onClick={() => saveMutation.mutate()}
        >
          {saveMutation.isPending ? "Saving…" : "Save availability"}
        </PortalButton>
      </div>
    </PortalCard>
  );
}

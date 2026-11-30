"use client";

import { useEffect, useState } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { Plus, Trash2 } from "lucide-react";
import {
  getMyAdvisorAvailability,
  saveMyAdvisorAvailability,
} from "@/services/advisorService";
import { getApiErrorMessage } from "@/lib/apiErrors";
import { toastError, toastSuccess } from "@/lib/toast";
import Loader from "@/components/ui/Loader";
import PortalCard from "../shell/PortalCard";
import { PortalButton, PortalKicker } from "../shell/PortalUI";
import { WEEKDAYS, trimTime } from "./advisorMeetingUtils";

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

            {window.end_time && window.start_time && window.end_time <= window.start_time && (
              <p className="w-full text-xs text-cn-p-bad">
                This window has to end after it starts.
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

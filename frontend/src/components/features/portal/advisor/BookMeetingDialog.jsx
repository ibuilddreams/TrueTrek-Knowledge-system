"use client";

import { useMemo, useState } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { CalendarDays } from "lucide-react";
import { getAdvisorSlots, requestAdvisorMeeting } from "@/services/advisorService";
import { getApiErrorMessage } from "@/lib/apiErrors";
import { toastError, toastSuccess } from "@/lib/toast";
import Modal from "@/components/ui/Modal";
import { PortalButton } from "../shell/PortalUI";
import { APP_TIME_ZONE_LABEL } from "@/lib/datetime";
import { formatMeetingTime, groupSlotsByDay } from "./advisorMeetingUtils";

/**
 * Picking a slot in one advisor's calendar.
 *
 * The slot list is the server's (`advisor/meetings.py::available_slots`) and
 * is never filtered or extended here: it already excludes everything booked,
 * everything inside the advisor's notice period and everything outside their
 * stated windows. A client that recomputed any of that would offer times the
 * server then refuses.
 *
 * Losing the race is an ordinary outcome, not a bug — two students can pick
 * the same half hour — so a 409 refetches the list and says so plainly
 * rather than showing a generic failure.
 *
 * **The times are Eastern, and the legend says so.** It used to say "your
 * local time", which was simply untrue: every slot here is rendered through
 * `advisorMeetingUtils`, which formats on the programme's clock
 * (`lib/datetime.js`) exactly as the advisor's own availability screen does.
 * A student west of Eastern who believed that label was reading a time three
 * hours out from the one their advisor had been shown.
 */
export default function BookMeetingDialog({ advisor, onClose, onBooked }) {
  const queryClient = useQueryClient();
  const [topic, setTopic] = useState("");
  const [details, setDetails] = useState("");
  const [slot, setSlot] = useState("");

  const slotsQuery = useQuery({
    queryKey: ["advisorSlots", advisor.id],
    queryFn: async () => {
      const response = await getAdvisorSlots(advisor.id);
      return response?.data || { slots: [], slot_minutes: 30 };
    },
  });

  const days = useMemo(
    () => groupSlotsByDay(slotsQuery.data?.slots || []),
    [slotsQuery.data],
  );

  const bookMutation = useMutation({
    mutationFn: () =>
      requestAdvisorMeeting({
        advisorId: advisor.id,
        topic: topic.trim(),
        details: details.trim(),
        scheduledAt: slot,
      }),
    onSuccess: (response) => {
      toastSuccess("Meeting requested. Your advisor will confirm it.");
      queryClient.invalidateQueries({ queryKey: ["advisorMeetings"] });
      queryClient.invalidateQueries({ queryKey: ["advisorSlots", advisor.id] });
      onBooked?.(response?.data);
      onClose();
    },
    onError: (error) => {
      // 409 means somebody took it between the list loading and this submit.
      slotsQuery.refetch();
      setSlot("");
      toastError(
        getApiErrorMessage(error, "That time could not be booked. Pick another slot."),
      );
    },
  });

  const canSubmit = Boolean(topic.trim() && slot) && !bookMutation.isPending;

  return (
    <Modal
      isOpen
      onClose={onClose}
      title={`Book a meeting with ${advisor.name}`}
      maxWidth="max-w-2xl"
    >
      <form
        onSubmit={(event) => {
          event.preventDefault();
          if (canSubmit) bookMutation.mutate();
        }}
        className="grid gap-5"
      >
        <div className="grid gap-1.5">
          <label htmlFor="meeting-topic" className="text-sm font-semibold text-cn-p-ink">
            What is it about?
          </label>
          <input
            id="meeting-topic"
            value={topic}
            onChange={(event) => setTopic(event.target.value)}
            maxLength={200}
            required
            placeholder="e.g. Choosing between two pathways"
            className="w-full rounded-cn-p-sm border border-cn-p-line-2 bg-cn-p-card px-3.5 py-2.5 text-sm text-cn-p-ink placeholder:text-cn-p-muted focus-visible:outline-2 focus-visible:outline-offset-1 focus-visible:outline-cn-p-accent"
          />
        </div>

        <div className="grid gap-1.5">
          <label htmlFor="meeting-details" className="text-sm font-semibold text-cn-p-ink">
            Anything they should know first? <span className="font-normal text-cn-p-muted">(optional)</span>
          </label>
          <textarea
            id="meeting-details"
            value={details}
            onChange={(event) => setDetails(event.target.value)}
            rows={3}
            maxLength={2000}
            className="w-full resize-none rounded-cn-p-sm border border-cn-p-line-2 bg-cn-p-card px-3.5 py-2.5 text-sm text-cn-p-ink placeholder:text-cn-p-muted focus-visible:outline-2 focus-visible:outline-offset-1 focus-visible:outline-cn-p-accent"
          />
        </div>

        <fieldset className="grid gap-3">
          <legend className="text-sm font-semibold text-cn-p-ink">
            Pick a time{" "}
            <span className="font-normal text-cn-p-muted">
              ({slotsQuery.data?.slot_minutes ?? 30} minutes, Eastern time{" "}
              {slotsQuery.data?.time_zone?.label || APP_TIME_ZONE_LABEL})
            </span>
          </legend>

          {slotsQuery.isLoading && (
            <p className="text-sm text-cn-p-ink-2">Loading their calendar…</p>
          )}

          {!slotsQuery.isLoading && days.length === 0 && (
            <div className="flex items-start gap-2.5 rounded-cn-p-sm bg-cn-p-warn-bg p-3.5 text-sm text-cn-p-warn">
              <CalendarDays className="mt-0.5 h-4 w-4 flex-none" />
              {/* `{" "}` — see AiAdvisorChat: JSX eats the space when the
                  text after an interpolation wraps onto another line. */}
              <span>
                {advisor.name}{" "}
                has no free times at the moment. You can still send them a
                question, and they will reply in the thread.
              </span>
            </div>
          )}

          <div className="grid max-h-72 gap-4 overflow-y-auto pr-1">
            {days.map((day) => (
              <div key={day.key} className="grid gap-2">
                <p className="text-xs font-bold tracking-[0.12em] text-cn-p-muted uppercase">
                  {day.label}
                </p>
                <div className="flex flex-wrap gap-2">
                  {day.slots.map((iso) => {
                    const selected = slot === iso;
                    return (
                      <button
                        key={iso}
                        type="button"
                        aria-pressed={selected}
                        onClick={() => setSlot(iso)}
                        className={`rounded-cn-p-sm border px-3 py-2 text-sm font-semibold transition-colors duration-150 ${
                          selected
                            ? "border-cn-p-accent bg-cn-p-accent text-white"
                            : "border-cn-p-line-2 bg-cn-p-card text-cn-p-ink hover:border-cn-p-accent"
                        }`}
                      >
                        {formatMeetingTime(iso)}
                      </button>
                    );
                  })}
                </div>
              </div>
            ))}
          </div>
        </fieldset>

        <div className="flex flex-wrap justify-end gap-3">
          <PortalButton type="button" variant="sec" onClick={onClose}>
            Cancel
          </PortalButton>
          <PortalButton type="submit" disabled={!canSubmit}>
            {bookMutation.isPending ? "Requesting…" : "Request meeting"}
          </PortalButton>
        </div>
      </form>
    </Modal>
  );
}

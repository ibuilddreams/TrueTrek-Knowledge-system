"use client";

import { useEffect, useState } from "react";
import { CalendarX } from "lucide-react";
import Modal from "@/components/ui/Modal";
import { willCancelRatherThanDelete } from "@/components/features/classroom/classSessionUtils";

/**
 * Calling off a class — one of them, or the rest of a repeat.
 *
 * Its own dialog rather than `ConfirmDialog` because a repeating class turns
 * a yes/no into a three-way question, and a shared yes/no dialog grown a
 * third branch is how it stops being shared. The wording also has to change
 * twice over: cancel or delete (the server keeps a class anybody joined, and
 * `willCancelRatherThanDelete` mirrors that rule so the button says which
 * before it happens), and one class or several.
 */
export default function CancelClassDialog({
  isOpen,
  session,
  onClose,
  onConfirm,
  isConfirming = false,
}) {
  const followingCount = Math.max(0, (session?.series_size || 0) - 1);
  const isSeries = followingCount > 0;
  const [scope, setScope] = useState("this");

  useEffect(() => {
    if (isOpen) setScope("this");
  }, [isOpen, session?.id]);

  // The verb for *this* class. A series mixes both — some of its classes were
  // taught and stay on the record, some were not and go — so the server
  // decides per class and its reply is what the teacher is shown afterwards.
  const willCancel = willCancelRatherThanDelete(session);
  const verb = willCancel ? "Cancel" : "Delete";

  const title = isSeries
    ? "Call off these classes?"
    : willCancel
      ? "Cancel this class?"
      : "Delete this class?";

  const message = willCancel
    ? "Students who were expecting it keep seeing it, marked cancelled. Everyone enrolled is notified."
    : "It will be removed from the timetable and everyone enrolled is notified it's off.";

  return (
    <Modal
      isOpen={isOpen}
      onClose={isConfirming ? undefined : onClose}
      icon={CalendarX}
      title={title}
      subtitle={isSeries ? undefined : message}
      maxWidth="max-w-md"
    >
      {isSeries && (
        <div className="mb-4">
          <p className="text-[13px] text-cn-p-ink-2">
            {session.recurrence_summary} — {followingCount} still to come after
            this one.
          </p>
          <div className="mt-3 space-y-1.5">
            {[
              { value: "this", label: "This class only" },
              {
                value: "series",
                label: `This class and the ${followingCount} after it`,
              },
            ].map((option) => (
              <label key={option.value} className="flex items-center gap-2.5 cursor-pointer">
                <input
                  type="radio"
                  name="class-cancel-scope"
                  value={option.value}
                  checked={scope === option.value}
                  disabled={isConfirming}
                  onChange={() => setScope(option.value)}
                  className="h-4 w-4 accent-cn-p-accent cursor-pointer"
                />
                <span className="text-sm text-cn-p-ink">{option.label}</span>
              </label>
            ))}
          </div>
          <p className="mt-3 text-[11px] font-light leading-relaxed text-cn-p-ink-2">
            {scope === "series"
              ? "Classes nobody joined are removed from the timetable; any that were already taught stay on the record marked cancelled, so the students who attended keep seeing them. Everyone enrolled is notified once."
              : message}
          </p>
        </div>
      )}

      <div className="flex flex-col-reverse sm:flex-row sm:justify-end gap-3 mt-2">
        <button
          type="button"
          onClick={onClose}
          disabled={isConfirming}
          className="inline-flex h-11 items-center justify-center gap-2 rounded-cn-p-sm border border-cn-p-line-2 bg-cn-p-card px-[18px] text-sm font-semibold text-cn-p-ink transition-colors hover:border-cn-p-ink disabled:cursor-not-allowed disabled:opacity-60 cursor-pointer"
        >
          Keep it
        </button>
        <button
          type="button"
          onClick={() => onConfirm({ scope })}
          disabled={isConfirming}
          className="inline-flex h-11 items-center justify-center gap-2 rounded-cn-p-sm bg-cn-p-bad px-[18px] text-sm font-semibold text-white transition-colors hover:bg-cn-p-bad/90 disabled:cursor-not-allowed disabled:opacity-60 cursor-pointer"
        >
          {isConfirming ? (
            <>
              <div className="w-3.5 h-3.5 border-2 border-white border-t-transparent rounded-full animate-spin" />
              Processing...
            </>
          ) : scope === "series" ? (
            `Call off ${followingCount + 1} classes`
          ) : (
            `${verb} class`
          )}
        </button>
      </div>
    </Modal>
  );
}

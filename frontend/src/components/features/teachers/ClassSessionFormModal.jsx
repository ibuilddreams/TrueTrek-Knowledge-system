"use client";

import { useEffect, useState } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { Check, ShieldCheck, Video, X } from "lucide-react";
import Modal from "@/components/ui/Modal";
import SearchableSelect from "@/components/ui/SearchableSelect";
import { getTeacherAssignedCourses } from "@/services/teacherCoursesService";
import {
  createClassSession,
  updateClassSession,
} from "@/services/classSessionsService";
import DateTimePicker from "@/components/ui/DateTimePicker";
import RecurrenceField from "@/components/ui/RecurrenceField";
import {
  APP_TIME_ZONE_LABEL,
  dateTimeInputValueToIso,
  toDateTimeInputValue,
} from "@/lib/datetime";
import { EMPTY_RECURRENCE, toPayload, validate as validateRecurrence } from "@/lib/recurrence";
import { getApiErrorMessage } from "@/lib/apiErrors";
import { toastError, toastSuccess } from "@/lib/toast";
import { LIVE_CLASS_BEHAVIOUR_SECURITY_RULES } from "@/constants/liveClassRules";

const INITIAL_FORM = {
  course: "",
  title: "",
  description: "",
  agenda: "",
  scheduledAt: "",
  durationMinutes: "60",
  // On by default. A class nobody thought to record is one the students who
  // missed it can never get back, and the teacher can still stop a running
  // recording from inside the classroom.
  isRecorded: true,
  // Also on by default, and deliberately a separate decision: notes run on a
  // different Agora product with a different bill, and the class that most
  // wants a write-up is often the one that least wants a tape of itself.
  takesNotes: true,
  // How the class repeats. Only ever offered when scheduling: turning an
  // existing class into a repeat would have to invent rows beside it, and
  // the honest way to add more classes is to schedule them.
  recurrence: EMPTY_RECURRENCE,
};

const FIELD_CLASS =
  "w-full px-3 py-3 bg-cn-p-card border border-cn-p-line-2 focus:border-cn-p-accent focus:outline-none rounded-cn-p-sm text-sm text-cn-p-ink placeholder:text-cn-p-muted transition disabled:opacity-60";

const LABEL_CLASS =
  "block mb-1.5 text-[13px] font-semibold text-cn-p-ink";

const ERROR_CLASS = "text-xs text-cn-p-bad mt-1";

// The form's own fields are camelCase while the API answers under the
// serializer's snake_case names, so a message for one input can arrive under
// either spelling. Editing a field clears both — clearing only the form's
// spelling left a server-side (or already-corrected) complaint sitting under
// the input for as long as the modal stayed open.
const API_ERROR_KEY = {
  scheduledAt: "scheduled_at",
  durationMinutes: "duration_minutes",
};

function withoutError(errors, field) {
  return { ...errors, [field]: null, [API_ERROR_KEY[field] || field]: null };
}

// Mirrors `class_sessions/services.SCHEDULE_PAST_GRACE_MINUTES`. A start time
// is only refused for being in the *past*, and "now" is read with slack
// either side: the picker resolves to the minute, the teacher goes on filling
// the form after choosing a time, and their clock and the server's are never
// exactly in step. Picking a slot a couple of minutes out must not be refused
// by the time they reach the save button.
const START_PAST_GRACE_MS = 2 * 60 * 1000;

function extractFieldErrors(error) {
  const apiFieldErrors = error?.data?.data;
  if (apiFieldErrors && typeof apiFieldErrors === "object") {
    const mapped = {};
    Object.entries(apiFieldErrors).forEach(([key, value]) => {
      mapped[key] = Array.isArray(value) ? value[0] : String(value);
    });
    return mapped;
  }
  return null;
}

/**
  * Schedule or edit a live class.
   *
   * The course can only be chosen when creating: moving an existing class onto
   * another course would change who is expected to attend it, under students
   * who have already been told about it, so the backend refuses it too.
   */
export default function ClassSessionFormModal({ isOpen, onClose, editingSession }) {
  const isEditMode = Boolean(editingSession);
  // `series_size` counts this class and the scheduled ones after it, so
  // anything above 1 means there is something a series edit would reach.
  const followingCount = Math.max(0, (editingSession?.series_size || 0) - 1);
  const isSeries = isEditMode && followingCount > 0;
  const queryClient = useQueryClient();

  const [form, setForm] = useState(INITIAL_FORM);
  const [fieldErrors, setFieldErrors] = useState({});
  // Editing a class that was scheduled as part of a repeat: whether this
  // edit stops at this class or carries on to the ones after it. Defaults
  // to this one, because that is the edit that cannot surprise anybody.
  const [editScope, setEditScope] = useState("this");

  const { data: courses = [], isLoading: isCoursesLoading } = useQuery({
    queryKey: ["teacherAssignedCourses", "class-picker"],
    queryFn: async () => {
      const response = await getTeacherAssignedCourses();
      return response?.data?.courses || [];
    },
    enabled: isOpen && !isEditMode,
  });

  const createMutation = useMutation({
    mutationFn: (payload) => createClassSession(payload),
  });

  const updateMutation = useMutation({
    mutationFn: ({ id, payload, scope }) =>
      updateClassSession(id, payload, { scope: scope === "series" ? "series" : undefined }),
  });

  const isSubmitting = createMutation.isPending || updateMutation.isPending;

  useEffect(() => {
    if (!isOpen) return;
    if (editingSession) {
      setForm({
        course: String(editingSession.course ?? ""),
        title: editingSession.title || "",
        description: editingSession.description || "",
        agenda: (editingSession.agenda || []).join("\n"),
        scheduledAt: toDateTimeInputValue(editingSession.scheduled_at),
        durationMinutes: String(editingSession.duration_minutes ?? 60),
        isRecorded: editingSession.is_recorded !== false,
        takesNotes: editingSession.takes_notes !== false,
        recurrence: EMPTY_RECURRENCE,
      });
    } else {
      setForm(INITIAL_FORM);
    }
    setFieldErrors({});
    setEditScope("this");
  }, [isOpen, editingSession]);

  const handleClose = () => {
    if (isSubmitting) return;
    onClose();
  };

  const updateField = (field) => (event) => {
    setForm((prev) => ({ ...prev, [field]: event.target.value }));
    setFieldErrors((prev) => withoutError(prev, field));
  };

  const handleSubmit = async (event) => {
    event.preventDefault();

    const title = form.title.trim();
    const duration = Number(form.durationMinutes);
    // Compared as the picker's own minute-resolution string on both sides,
    // since that is all `toDateTimeInputValue` put in the input.
    const isStartUnchanged =
      isEditMode && form.scheduledAt === toDateTimeInputValue(editingSession.scheduled_at);
    const errors = {};

    if (!isEditMode && !form.course) errors.course = "Pick the course this class is for.";
    if (!title) errors.title = "Give the class a title.";
    if (!Number.isFinite(duration) || duration < 5 || duration > 480) {
      errors.duration_minutes = "A class runs between 5 minutes and 8 hours.";
    }

    // The picker's value is a wall clock on the *programme's* timezone, not
    // the browser's, so it is read with `fromDateTimeInputValue` rather than
    // `new Date` — otherwise a teacher abroad schedules a class for an hour
    // nobody on the course expects (`lib/datetime.js`).
    const startIso = dateTimeInputValueToIso(form.scheduledAt);
    const startMs = startIso ? new Date(startIso).getTime() : Number.NaN;
    if (!Number.isFinite(startMs)) {
      errors.scheduled_at = "Pick a start date and time.";
    } else if (!isStartUnchanged && startMs < Date.now() - START_PAST_GRACE_MS) {
      // Only a slot actually being *moved* has to be in the future: editing
      // a class that has already started posts its existing start time back
      // with the rest of the form. The server applies the same rule, so this
      // only saves the round trip and points at the field.
      errors.scheduled_at = "Pick a start time in the future.";
    }

    // The same refusals the server makes, so the form never offers a button
    // the API is about to reject. The server still checks.
    if (!isEditMode) {
      const recurrenceError = validateRecurrence(form.recurrence, form.scheduledAt);
      if (recurrenceError) errors.recurrence = recurrenceError;
    }

    if (Object.keys(errors).length > 0) {
      setFieldErrors(errors);
      return;
    }

    const payload = {
      title,
      description: form.description.trim(),
      agenda: form.agenda
        .split("\n")
        .map((line) => line.trim())
        .filter(Boolean),
      // Already resolved on the programme's clock above.
      scheduled_at: startIso,
      duration_minutes: duration,
      is_recorded: Boolean(form.isRecorded),
      takes_notes: Boolean(form.takesNotes),
    };
    if (!isEditMode) {
      payload.course = Number(form.course);
      // Null for a one-off; the server treats a missing rule the same way,
      // so there is nothing to send when the class does not repeat.
      const recurrence = toPayload(form.recurrence);
      if (recurrence) payload.recurrence = recurrence;
    }

    try {
      const response = isEditMode
        ? await updateMutation.mutateAsync({
            id: editingSession.id,
            payload,
            scope: isSeries ? editScope : "this",
          })
        : await createMutation.mutateAsync(payload);

      queryClient.invalidateQueries({ queryKey: ["class-sessions"] });
      toastSuccess(
        response?.message || `Class ${isEditMode ? "updated" : "scheduled"} successfully.`,
      );
      onClose();
    } catch (error) {
      const mapped = extractFieldErrors(error);
      if (mapped) setFieldErrors(mapped);
      toastError(
        getApiErrorMessage(error, `Unable to ${isEditMode ? "update" : "schedule"} this class.`),
      );
    }
  };

  return (
    <Modal
      isOpen={isOpen}
      onClose={handleClose}
      icon={Video}
      title={isEditMode ? "Edit live class" : "Schedule a live class"}
      subtitle={
        isEditMode
          ? editingSession?.title
          : "Everyone enrolled on the course is invited and notified"
      }
      maxWidth="max-w-xl"
    >
      <form onSubmit={handleSubmit} className="space-y-4">
        <div className="rounded-xl border border-cn-p-line bg-cn-p-page px-4 py-3">
          <div className="flex items-start gap-2.5">
            <ShieldCheck className="mt-0.5 h-4 w-4 flex-none text-cn-p-accent" />
            <div className="min-w-0">
              <p className="text-[13px] font-semibold text-cn-p-ink">
                Behaviour and security
              </p>
              <ul className="mt-1.5 list-disc space-y-1 pl-4 text-[12px] leading-snug text-cn-p-ink-2">
                {LIVE_CLASS_BEHAVIOUR_SECURITY_RULES.map((rule) => (
                  <li key={rule}>{rule}</li>
                ))}
              </ul>
            </div>
          </div>
        </div>

        {isEditMode ? (
          <div>
            <label className={LABEL_CLASS}>Course</label>
            <p className="px-4 py-3 bg-cn-p-page border border-cn-p-line rounded-xl text-sm text-cn-p-ink-2">
              {editingSession.course_code} · {editingSession.course_title}
            </p>
            <p className="mt-1.5 text-[11px] text-cn-p-ink-2">
              A class stays with the course it was announced to.
            </p>
          </div>
        ) : (
          <div>
            <SearchableSelect tone="cobalt"
              label="Course"
              placeholder="Select one of your courses"
              searchPlaceholder="Search your courses..."
              options={courses.map((course) => ({
                value: String(course.id),
                label: `${course.code} — ${course.title}`,
              }))}
              value={form.course}
              onChange={(value) => {
                setForm((prev) => ({ ...prev, course: value }));
                setFieldErrors((prev) => withoutError(prev, "course"));
              }}
              loading={isCoursesLoading}
              disabled={isSubmitting}
              emptyLabel="You aren't assigned to any courses yet."
              size="lg"
            />
            {fieldErrors.course && <p className={ERROR_CLASS}>{fieldErrors.course}</p>}
          </div>
        )}

        <div>
          <label className={LABEL_CLASS}>Class Title</label>
          <input
            type="text"
            value={form.title}
            onChange={updateField("title")}
            disabled={isSubmitting}
            placeholder="e.g. Film Review: Week 4"
            className={FIELD_CLASS}
            autoComplete="off"
          />
          {fieldErrors.title && <p className={ERROR_CLASS}>{fieldErrors.title}</p>}
        </div>

        <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
          <div>
            <DateTimePicker
              tone="cobalt"
              label="Starts"
              value={form.scheduledAt}
              onChange={(value) => {
                setForm((prev) => ({ ...prev, scheduledAt: value }));
                setFieldErrors((prev) => withoutError(prev, "scheduledAt"));
              }}
              disabled={isSubmitting}
              // A class already in the past is the mistake worth catching, and
              // greying the days out says so before the save button does. An
              // edit is exempt: a class that has already run posts its own
              // start time back with the rest of the form.
              min={isEditMode ? undefined : "today"}
              hint={`${APP_TIME_ZONE_LABEL} — the same time for everyone on the course`}
            />
            {fieldErrors.scheduled_at && (
              <p className={ERROR_CLASS}>{fieldErrors.scheduled_at}</p>
            )}
          </div>

          <div>
            <label className={LABEL_CLASS}>Duration (minutes)</label>
            <input
              type="number"
              min="5"
              max="480"
              step="5"
              value={form.durationMinutes}
              onChange={updateField("durationMinutes")}
              disabled={isSubmitting}
              className={FIELD_CLASS}
            />
            <p className="mt-1.5 text-[11px] text-cn-p-ink-2">
              The room opens at the start time
            </p>
            {fieldErrors.duration_minutes && (
              <p className={ERROR_CLASS}>{fieldErrors.duration_minutes}</p>
            )}
          </div>
        </div>

        {!isEditMode && (
          <RecurrenceField
            tone="cobalt"
            value={form.recurrence}
            onChange={(recurrence) => {
              setForm((prev) => ({ ...prev, recurrence }));
              setFieldErrors((prev) => withoutError(prev, "recurrence"));
            }}
            startValue={form.scheduledAt}
            disabled={isSubmitting}
            error={fieldErrors.recurrence}
          />
        )}

        {isSeries && (
          <div className="px-4 py-3 bg-cn-p-page border border-cn-p-line rounded-xl">
            <p className="text-[13px] font-semibold text-cn-p-ink">
              This class repeats
            </p>
            <p className="mt-0.5 text-[11px] text-cn-p-ink-2">
              {editingSession.recurrence_summary} — {followingCount} still to come
              after this one.
            </p>
            <div className="mt-2.5 space-y-1.5">
              {[
                { value: "this", label: "Change this class only" },
                {
                  value: "series",
                  label: `Change this class and the ${followingCount} after it`,
                },
              ].map((option) => (
                <label
                  key={option.value}
                  className="flex items-center gap-2.5 cursor-pointer"
                >
                  <input
                    type="radio"
                    name="class-edit-scope"
                    value={option.value}
                    checked={editScope === option.value}
                    disabled={isSubmitting}
                    onChange={() => setEditScope(option.value)}
                    className="h-4 w-4 accent-cn-p-accent cursor-pointer"
                  />
                  <span className="text-sm text-cn-p-ink">{option.label}</span>
                </label>
              ))}
            </div>
            {editScope === "series" && (
              <p className="mt-2 text-[11px] font-light leading-relaxed text-cn-p-ink-2">
                The later classes keep their own dates and take the new time of
                day. Any of them that has already been taught or cancelled is
                left exactly as it is.
              </p>
            )}
          </div>
        )}

        <div>
          <label className={LABEL_CLASS}>Description</label>
          <textarea
            value={form.description}
            onChange={updateField("description")}
            disabled={isSubmitting}
            placeholder="What this class is about"
            rows={3}
            className={`${FIELD_CLASS} resize-none`}
          />
          {fieldErrors.description && <p className={ERROR_CLASS}>{fieldErrors.description}</p>}
        </div>

        <div>
          <label className="flex items-start gap-3 px-4 py-3 bg-cn-p-page border border-cn-p-line rounded-xl cursor-pointer hover:border-cn-p-accent-soft transition-colors">
            <input
              type="checkbox"
              checked={form.isRecorded}
              onChange={(event) =>
                setForm((prev) => ({ ...prev, isRecorded: event.target.checked }))
              }
              disabled={isSubmitting}
              className="mt-0.5 w-4 h-4 accent-cn-p-accent cursor-pointer"
            />
            <span className="min-w-0">
              <span className="block text-sm text-cn-p-ink">
                Record this class
              </span>
              <span className="block text-[11px] font-light text-cn-p-ink-2 mt-0.5 leading-relaxed">
                Recording starts when you open the room and stops when you
                leave. Everyone in the class is shown that it is on, and the
                students on this course are notified when the recording is
                ready to watch back. Leave it unticked and nothing starts by
                itself — you can still start and stop recording whenever you
                like from inside the class.
              </span>
            </span>
          </label>
        </div>

        <div>
          <label className="flex items-start gap-3 px-4 py-3 bg-cn-p-page border border-cn-p-line rounded-xl cursor-pointer hover:border-cn-p-accent-soft transition-colors">
            <input
              type="checkbox"
              checked={form.takesNotes}
              onChange={(event) =>
                setForm((prev) => ({ ...prev, takesNotes: event.target.checked }))
              }
              disabled={isSubmitting}
              className="mt-0.5 w-4 h-4 accent-cn-p-accent cursor-pointer"
            />
            <span className="min-w-0">
              <span className="block text-sm text-cn-p-ink">
                Take AI notes on this class
              </span>
              <span className="block text-[11px] font-light text-cn-p-ink-2 mt-0.5 leading-relaxed">
                The class is transcribed while you teach and written up into
                notes afterwards — a summary, what was covered, the key points
                and any homework you set. Everyone in the class is shown that
                notes are being taken, and the students on this course get
                them when they&apos;re ready. Leave it unticked and nothing
                starts by itself — you can still start and stop the notes
                whenever you like from inside the class. This is separate from
                recording: you can have either, both or neither.
              </span>
            </span>
          </label>
        </div>

        <div>
          <label className={LABEL_CLASS}>Agenda</label>
          <textarea
            value={form.agenda}
            onChange={updateField("agenda")}
            disabled={isSubmitting}
            placeholder={"One point per line\nUp to 10 lines"}
            rows={3}
            className={`${FIELD_CLASS} resize-none`}
          />
          {fieldErrors.agenda && <p className={ERROR_CLASS}>{fieldErrors.agenda}</p>}
        </div>

        <div className="flex flex-col-reverse sm:flex-row sm:justify-end gap-3 mt-6 pt-5 border-t border-cn-p-line">
          <button
            type="button"
            onClick={handleClose}
            disabled={isSubmitting}
            className="px-4 py-3 bg-transparent hover:bg-cn-p-page text-cn-p-ink text-sm font-semibold rounded-cn-p-sm transition-all flex items-center justify-center gap-2 border border-cn-p-line disabled:opacity-60 disabled:cursor-not-allowed cursor-pointer"
          >
            <X className="w-3.5 h-3.5" />
            Cancel
          </button>
          <button
            type="submit"
            disabled={isSubmitting}
            className="px-6 py-3 bg-cn-p-accent hover:bg-cn-p-accent-hover disabled:opacity-60 disabled:cursor-not-allowed text-white text-sm font-semibold rounded-cn-p-sm transition-all flex items-center justify-center gap-2 cursor-pointer"
          >
            {isSubmitting ? (
              <>
                <div className="w-3.5 h-3.5 border-2 border-white border-t-transparent rounded-full animate-spin" />
                {isEditMode ? "Saving..." : "Scheduling..."}
              </>
            ) : (
              <>
                <Check className="w-3.5 h-3.5" />
                {isEditMode ? "Save Changes" : "Schedule Class"}
              </>
            )}
          </button>
        </div>
      </form>
    </Modal>
  );
}

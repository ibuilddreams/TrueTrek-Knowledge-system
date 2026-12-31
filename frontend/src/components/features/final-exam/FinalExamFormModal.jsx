"use client";

import { useEffect, useState } from "react";
import { useMutation, useQueryClient } from "@tanstack/react-query";
import { Check, GraduationCap, X } from "lucide-react";
import Modal from "@/components/ui/Modal";
import DateTimePicker from "@/components/ui/DateTimePicker";
import StatusBadge from "@/components/ui/StatusBadge";
import {
  APP_TIME_ZONE_LABEL,
  dateTimeInputValueToIso,
  fromDateTimeInputValue,
  toDateTimeInputValue,
} from "@/lib/datetime";
import { createQuiz, updateQuiz } from "@/services/quizzesService";
import {
  FINAL_EXAM_DEFAULT_QUESTIONS,
  FINAL_EXAM_MAX_QUESTIONS,
  FINAL_EXAM_MIN_QUESTIONS,
} from "@/constants";
import { getApiErrorMessage } from "@/lib/apiErrors";
import { toastError, toastSuccess } from "@/lib/toast";
import { finalExamQueryKey } from "./finalExamQueries";

const INITIAL_FORM = {
  title: "Final exam",
  description: "",
  passing_score: "60",
  time_limit_minutes: "0",
  number_of_questions: String(FINAL_EXAM_DEFAULT_QUESTIONS),
  available_from: "",
  available_until: "",
  short_answer_grading_mode: "MANUAL",
};

const SHORT_ANSWER_GRADING_MODE_OPTIONS = [
  {
    value: "MANUAL",
    label: "Manual review",
    description:
      "Any short-answer question the exam happens to draw queues for a teacher to grade by hand.",
  },
  {
    value: "AI",
    label: "AI Grading",
    description:
      "AI grades short-answer questions automatically, with partial credit. Multiple-choice and True/False are always graded deterministically either way.",
  },
];

const FIELD_CLASS =
  "w-full px-3 py-3 bg-cn-p-card border border-cn-p-line-2 focus:border-cn-p-accent focus:outline-none rounded-cn-p-sm text-sm text-cn-p-ink placeholder:text-cn-p-muted transition disabled:opacity-60";

const LABEL_CLASS = "block mb-1.5 text-[13px] font-semibold text-cn-p-ink";

const ERROR_CLASS = "text-xs text-cn-p-bad mt-1";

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
 * Create or edit a course's final exam.
 *
 * Deliberately not a mode of `AddQuizModal`/`TeacherQuizFormModal`: those ask
 * which module a quiz belongs to, which position it sits at in that module and
 * how many questions to write for it, and every one of those questions is the
 * wrong one here. A final exam belongs to the whole course, sits in no module
 * and writes nothing — its paper is sampled from the module quizzes
 * (`quizzes/final_exam.py`), so the only count it carries is how long that
 * paper should be.
 *
 * One component serves both portals, as `ClassroomStage` and `WarRoomScreen`
 * do: an admin and a teacher are editing the same row through the same API
 * with the same rules, and two copies of a form whose validation has to match
 * the server's is how the two drift apart.
 */
export default function FinalExamFormModal({ isOpen, onClose, courseId, exam, onSaved }) {
  const isEditMode = Boolean(exam);
  const queryClient = useQueryClient();

  const [form, setForm] = useState(INITIAL_FORM);
  const [fieldErrors, setFieldErrors] = useState({});

  const createMutation = useMutation({ mutationFn: (payload) => createQuiz(payload) });
  const updateMutation = useMutation({
    mutationFn: ({ id, payload }) => updateQuiz(id, payload),
  });
  const isSubmitting = createMutation.isPending || updateMutation.isPending;

  useEffect(() => {
    if (!isOpen) return;
    if (exam) {
      setForm({
        title: exam.title || "Final exam",
        description: exam.description || "",
        passing_score: String(exam.passing_score ?? 60),
        time_limit_minutes: String(exam.time_limit_minutes ?? 0),
        number_of_questions: String(
          exam.number_of_questions ?? FINAL_EXAM_DEFAULT_QUESTIONS,
        ),
        available_from: toDateTimeInputValue(exam.available_from),
        available_until: toDateTimeInputValue(exam.available_until),
        short_answer_grading_mode: exam.short_answer_grading_mode || "MANUAL",
      });
    } else {
      setForm(INITIAL_FORM);
    }
    setFieldErrors({});
  }, [isOpen, exam]);

  const handleClose = () => {
    if (isSubmitting) return;
    onClose();
  };

  const updateField = (field) => (event) => {
    setForm((prev) => ({ ...prev, [field]: event.target.value }));
    setFieldErrors((prev) => ({ ...prev, [field]: null }));
  };

  const setFieldValue = (field, value) => {
    setForm((prev) => ({ ...prev, [field]: value }));
    setFieldErrors((prev) => ({ ...prev, [field]: null }));
  };

  const validate = () => {
    const errors = {};
    const title = form.title.trim();

    if (!title) errors.title = "Title is required.";
    if (title.length > 255) errors.title = "Title must be at most 255 characters.";

    const passingScore = Number(form.passing_score);
    if (!Number.isFinite(passingScore) || passingScore < 0 || passingScore > 100) {
      errors.passing_score = "Passing score must be between 0 and 100.";
    }

    const timeLimit = Number(form.time_limit_minutes);
    if (!Number.isFinite(timeLimit) || timeLimit < 0 || !Number.isInteger(timeLimit)) {
      errors.time_limit_minutes = "Time limit must be 0 or a whole number of minutes.";
    }

    const questionCount = Number(form.number_of_questions);
    if (
      !Number.isFinite(questionCount) ||
      !Number.isInteger(questionCount) ||
      questionCount < FINAL_EXAM_MIN_QUESTIONS ||
      questionCount > FINAL_EXAM_MAX_QUESTIONS
    ) {
      errors.number_of_questions = `A final exam is between ${FINAL_EXAM_MIN_QUESTIONS} and ${FINAL_EXAM_MAX_QUESTIONS} questions.`;
    }

    if (form.available_from && form.available_until) {
      // Both are wall clocks on the programme's timezone, so they are read
      // through `fromDateTimeInputValue` rather than `new Date` — see the same
      // note in `AddQuizModal`.
      const from = fromDateTimeInputValue(form.available_from);
      const until = fromDateTimeInputValue(form.available_until);
      if (from && until && until <= from) {
        errors.available_until = "Available until must be after available from.";
      }
    }

    return errors;
  };

  const handleSubmit = async (event) => {
    event.preventDefault();

    const errors = validate();
    if (Object.keys(errors).length > 0) {
      setFieldErrors(errors);
      return;
    }

    const payload = {
      title: form.title.trim(),
      description: form.description.trim(),
      passing_score: Number(form.passing_score),
      time_limit_minutes: Number(form.time_limit_minutes),
      number_of_questions: Number(form.number_of_questions),
      available_from: dateTimeInputValueToIso(form.available_from) ?? null,
      available_until: dateTimeInputValueToIso(form.available_until) ?? null,
      short_answer_grading_mode: form.short_answer_grading_mode,
    };

    try {
      const response = isEditMode
        ? await updateMutation.mutateAsync({ id: exam.id, payload })
        : // `course` and `is_final_exam` are sent on create only: the server
          // fixes both at creation (see `QuizWriteSerializer`), so a PATCH
          // repeating them would be refused rather than ignored.
          await createMutation.mutateAsync({
            ...payload,
            course: courseId,
            is_final_exam: true,
          });

      queryClient.invalidateQueries({ queryKey: finalExamQueryKey(courseId) });
      toastSuccess(
        response?.message || `Final exam ${isEditMode ? "updated" : "created"} successfully.`,
      );
      onSaved?.(response?.data);
      onClose();
    } catch (error) {
      const mapped = extractFieldErrors(error);
      if (mapped) setFieldErrors(mapped);
      toastError(
        getApiErrorMessage(
          error,
          `Unable to ${isEditMode ? "update" : "create"} the final exam.`,
        ),
      );
    }
  };

  return (
    <Modal
      isOpen={isOpen}
      onClose={handleClose}
      icon={GraduationCap}
      title={isEditMode ? "Edit final exam" : "Add final exam"}
      subtitle="One paper drawn from this course's module quizzes"
      titleClassName="text-2xl"
      maxWidth="max-w-xl"
    >
      <form onSubmit={handleSubmit} className="space-y-4">
        {isEditMode && (
          <div className="flex items-center justify-between gap-3 p-3 rounded-xl border border-cn-p-line bg-cn-p-page">
            <div>
              <p className="text-sm font-semibold text-cn-p-ink">Status</p>
              <p className="text-xs text-cn-p-ink-2 mt-0.5">
                Publish the exam once its module quizzes hold enough questions.
              </p>
            </div>
            <StatusBadge tone="cobalt" size="lg" status={exam?.status} />
          </div>
        )}

        <div>
          <label className={LABEL_CLASS}>Title</label>
          <input
            type="text"
            value={form.title}
            onChange={updateField("title")}
            disabled={isSubmitting}
            placeholder="Final exam"
            className={FIELD_CLASS}
            autoComplete="off"
          />
          {fieldErrors.title && <p className={ERROR_CLASS}>{fieldErrors.title}</p>}
        </div>

        <div>
          <label className={LABEL_CLASS}>Description</label>
          <textarea
            value={form.description}
            onChange={updateField("description")}
            disabled={isSubmitting}
            placeholder="What students should know before sitting it"
            rows={3}
            className={`${FIELD_CLASS} resize-none`}
          />
          {fieldErrors.description && <p className={ERROR_CLASS}>{fieldErrors.description}</p>}
        </div>

        <div className="grid grid-cols-1 sm:grid-cols-3 gap-4">
          <div>
            <label className={LABEL_CLASS}>Passing score %</label>
            <input
              type="number"
              min="0"
              max="100"
              value={form.passing_score}
              onChange={updateField("passing_score")}
              disabled={isSubmitting}
              className={FIELD_CLASS}
            />
            {fieldErrors.passing_score && (
              <p className={ERROR_CLASS}>{fieldErrors.passing_score}</p>
            )}
          </div>
          <div>
            <label className={LABEL_CLASS}>Time limit (min)</label>
            <input
              type="number"
              min="0"
              step="1"
              value={form.time_limit_minutes}
              onChange={updateField("time_limit_minutes")}
              disabled={isSubmitting}
              className={FIELD_CLASS}
            />
            <p className="mt-1.5 text-xs text-cn-p-ink-2">0 = no limit</p>
            {fieldErrors.time_limit_minutes && (
              <p className={ERROR_CLASS}>{fieldErrors.time_limit_minutes}</p>
            )}
          </div>
          <div>
            <label className={LABEL_CLASS}>Questions</label>
            <input
              type="number"
              min={FINAL_EXAM_MIN_QUESTIONS}
              max={FINAL_EXAM_MAX_QUESTIONS}
              step="1"
              value={form.number_of_questions}
              onChange={updateField("number_of_questions")}
              disabled={isSubmitting}
              className={FIELD_CLASS}
            />
            {fieldErrors.number_of_questions && (
              <p className={ERROR_CLASS}>{fieldErrors.number_of_questions}</p>
            )}
          </div>
        </div>
        <p className="-mt-2 text-xs text-cn-p-ink-2">
          How long each paper is ({FINAL_EXAM_MIN_QUESTIONS}–{FINAL_EXAM_MAX_QUESTIONS}{" "}
          questions). The questions are drawn from this course&apos;s published module
          quizzes, spread evenly across them — every module quiz is represented, and no
          exam uses all of any one of them. Each sitting is dealt its own paper, so a
          retake is a different set rather than the same one again.
        </p>

        <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
          <div>
            <DateTimePicker
              tone="cobalt"
              label="Available from"
              value={form.available_from}
              onChange={(value) => setFieldValue("available_from", value)}
              disabled={isSubmitting}
              hint={`${APP_TIME_ZONE_LABEL} — the same window for every student`}
            />
            {fieldErrors.available_from && (
              <p className={ERROR_CLASS}>{fieldErrors.available_from}</p>
            )}
          </div>
          <div>
            <DateTimePicker
              tone="cobalt"
              label="Available until"
              value={form.available_until}
              onChange={(value) => setFieldValue("available_until", value)}
              disabled={isSubmitting}
              min={form.available_from ? form.available_from.slice(0, 10) : undefined}
            />
            {fieldErrors.available_until && (
              <p className={ERROR_CLASS}>{fieldErrors.available_until}</p>
            )}
          </div>
        </div>

        <div>
          <label className={LABEL_CLASS}>Short-answer grading</label>
          <div className="flex gap-2">
            {SHORT_ANSWER_GRADING_MODE_OPTIONS.map((option) => (
              <button
                key={option.value}
                type="button"
                onClick={() =>
                  setForm((prev) => ({
                    ...prev,
                    short_answer_grading_mode: option.value,
                  }))
                }
                disabled={isSubmitting}
                title={option.description}
                className={`flex-1 px-3 py-2.5 rounded-xl text-xs font-semibold transition-all border disabled:opacity-60 disabled:cursor-not-allowed cursor-pointer ${
                  form.short_answer_grading_mode === option.value
                    ? "bg-cn-p-accent text-white border-cn-p-accent"
                    : "bg-cn-p-page text-cn-p-ink-2 border-cn-p-line hover:bg-cn-p-page"
                }`}
              >
                {option.label}
              </button>
            ))}
          </div>
          <p className="text-xs text-cn-p-ink-2 mt-1.5">
            {
              SHORT_ANSWER_GRADING_MODE_OPTIONS.find(
                (option) => option.value === form.short_answer_grading_mode,
              )?.description
            }
          </p>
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
                {isEditMode ? "Saving..." : "Creating..."}
              </>
            ) : (
              <>
                <Check className="w-3.5 h-3.5" />
                {isEditMode ? "Save changes" : "Create final exam"}
              </>
            )}
          </button>
        </div>
      </form>
    </Modal>
  );
}

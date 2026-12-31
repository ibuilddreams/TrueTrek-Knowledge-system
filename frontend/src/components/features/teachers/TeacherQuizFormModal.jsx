"use client";

import { useEffect, useState } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { Check, HelpCircle, ListChecks, X } from "lucide-react";
import Modal from "@/components/ui/Modal";
import DateTimePicker from "@/components/ui/DateTimePicker";
import {
  APP_TIME_ZONE_LABEL,
  dateTimeInputValueToIso,
  fromDateTimeInputValue,
  toDateTimeInputValue,
} from "@/lib/datetime";
import StatusBadge from "@/components/ui/StatusBadge";
import AiSuggestionsPanel from "@/components/ui/AiSuggestionsPanel";
import TeacherQuizQuestionsModal from "@/components/features/teachers/TeacherQuizQuestionsModal";
import {
  createQuiz,
  getQuizDescriptionSuggestions,
  getQuizTitleSuggestions,
  updateQuiz,
} from "@/services/quizzesService";
import { MAX_QUESTIONS_PER_QUIZ, MIN_QUESTIONS_PER_QUIZ } from "@/constants";
import { useDebouncedValue } from "@/hooks/useDebouncedValue";
import ExamIntegrityPanel from "@/components/features/exam-integrity/ExamIntegrityPanel";
import { getApiErrorMessage } from "@/lib/apiErrors";
import { toastError, toastSuccess } from "@/lib/toast";

const INITIAL_FORM = {
  module: "",
  title: "",
  description: "",
  passing_score: "40",
  time_limit_minutes: "0",
  number_of_questions: "10",
  available_from: "",
  available_until: "",
  order: "1",
  short_answer_grading_mode: "MANUAL",
};

const SHORT_ANSWER_GRADING_MODE_OPTIONS = [
  {
    value: "MANUAL",
    label: "Manual review",
    description: "Short-answer responses queue for a teacher to grade by hand.",
  },
  {
    value: "AI",
    label: "AI Grading",
    description: "AI grades short-answer responses automatically, with partial credit. MCQ/True-False are always graded deterministically either way.",
  },
];

const FIELD_CLASS =
  "w-full px-3 py-3 bg-cn-p-card border border-cn-p-line-2 focus:border-cn-p-accent focus:outline-none rounded-cn-p-sm text-sm text-cn-p-ink placeholder:text-cn-p-muted transition disabled:opacity-60";

const LABEL_CLASS = "block mb-1.5 text-[13px] font-semibold text-cn-p-ink";

const ERROR_CLASS = "text-xs text-cn-p-bad mt-1";

// The two converters these forms used to carry a copy of each are now one
// pair in `lib/datetime.js`, and they no longer read the browser's clock: a
// deadline is the same instant for everybody, so it is set and shown on the
// programme's own timezone. `empty` is what each form's payload wants for an
// unset value, which is the only thing that ever differed between the copies.
function toDatetimeLocalValue(isoString) {
  return toDateTimeInputValue(isoString);
}

function toIsoString(datetimeLocalValue) {
  return dateTimeInputValueToIso(datetimeLocalValue) ?? null;
}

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

export default function TeacherQuizFormModal({ isOpen, onClose, modules = [], defaultModuleId, quiz, onSaved }) {
  const isEditMode = Boolean(quiz);
  const queryClient = useQueryClient();

  const [form, setForm] = useState(INITIAL_FORM);
  const [fieldErrors, setFieldErrors] = useState({});
  const [isQuestionsModalOpen, setIsQuestionsModalOpen] = useState(false);

  const [titleSuggestionsDismissed, setTitleSuggestionsDismissed] = useState(false);
  const [appliedTitleSuggestion, setAppliedTitleSuggestion] = useState(null);
  const debouncedTitle = useDebouncedValue(form.title.trim(), 500);

  useEffect(() => {
    setTitleSuggestionsDismissed(false);
  }, [debouncedTitle]);

  const showTitleSuggestions =
    isOpen &&
    !isEditMode &&
    Boolean(form.module) &&
    debouncedTitle.length >= 3 &&
    debouncedTitle !== appliedTitleSuggestion &&
    !titleSuggestionsDismissed;

  const titleSuggestionsQuery = useQuery({
    queryKey: ["quiz-title-suggestions", form.module, debouncedTitle],
    queryFn: () => getQuizTitleSuggestions({ module: Number(form.module), draftTitle: debouncedTitle }),
    enabled: showTitleSuggestions,
    retry: false,
    staleTime: 5 * 60 * 1000,
  });

  const handleSelectTitleSuggestion = (suggestion) => {
    setForm((prev) => ({ ...prev, title: suggestion }));
    setAppliedTitleSuggestion(suggestion);
  };

  const [descriptionSuggestionsDismissed, setDescriptionSuggestionsDismissed] = useState(false);
  const [appliedDescriptionSuggestion, setAppliedDescriptionSuggestion] = useState(null);
  const debouncedDescription = useDebouncedValue(form.description.trim(), 500);

  useEffect(() => {
    setDescriptionSuggestionsDismissed(false);
  }, [debouncedDescription]);

  const showDescriptionSuggestions =
    isOpen &&
    !isEditMode &&
    Boolean(form.module) &&
    debouncedDescription.length >= 3 &&
    debouncedDescription !== appliedDescriptionSuggestion &&
    !descriptionSuggestionsDismissed;

  const descriptionSuggestionsQuery = useQuery({
    queryKey: ["quiz-description-suggestions", form.module, form.title, debouncedDescription],
    queryFn: () =>
      getQuizDescriptionSuggestions({
        module: Number(form.module),
        title: form.title.trim(),
        draftDescription: debouncedDescription,
      }),
    enabled: showDescriptionSuggestions,
    retry: false,
    staleTime: 5 * 60 * 1000,
  });

  const handleSelectDescriptionSuggestion = (suggestion) => {
    setForm((prev) => ({ ...prev, description: suggestion }));
    setAppliedDescriptionSuggestion(suggestion);
  };

  const createQuizMutation = useMutation({
    mutationFn: (payload) => createQuiz(payload),
    onSuccess: (_data, payload) => {
      queryClient.invalidateQueries({ queryKey: ["quizzes", payload.module] });
    },
  });

  const updateQuizMutation = useMutation({
    mutationFn: ({ id, payload }) => updateQuiz(id, payload),
    onSuccess: (_data, { payload }) => {
      queryClient.invalidateQueries({ queryKey: ["quizzes", payload.module] });
    },
  });

  const isSubmitting = createQuizMutation.isPending || updateQuizMutation.isPending;

  useEffect(() => {
    if (!isOpen) return;
    if (quiz) {
      setForm({
        module: String(quiz.module?.id ?? quiz.module ?? ""),
        title: quiz.title || "",
        description: quiz.description || "",
        passing_score: String(quiz.passing_score ?? 40),
        time_limit_minutes: String(quiz.time_limit_minutes ?? 0),
        number_of_questions: String(quiz.number_of_questions ?? 10),
        available_from: toDatetimeLocalValue(quiz.available_from),
        available_until: toDatetimeLocalValue(quiz.available_until),
        order: String(quiz.order ?? 1),
        short_answer_grading_mode: quiz.short_answer_grading_mode || "MANUAL",
      });
    } else {
      const initialModuleId = defaultModuleId ? String(defaultModuleId) : String(modules[0]?.id || "");
      const initialModule = modules.find((module) => String(module.id) === initialModuleId);
      setForm({
        ...INITIAL_FORM,
        module: initialModuleId,
        order: String((initialModule?.quizzes_count ?? 0) + 1),
      });
    }
    setFieldErrors({});
    setTitleSuggestionsDismissed(false);
    setAppliedTitleSuggestion(null);
    setDescriptionSuggestionsDismissed(false);
    setAppliedDescriptionSuggestion(null);
  }, [isOpen, defaultModuleId, quiz, modules]);

  const handleClose = () => {
    if (isSubmitting) return;
    onClose();
  };

  const updateField = (field) => (event) => {
    setForm((prev) => ({ ...prev, [field]: event.target.value }));
    setFieldErrors((prev) => ({ ...prev, [field]: null }));
  };

  // The same as `updateField`, for a control that hands back a value rather
  // than a DOM event — `DateTimePicker` is the only one so far.
  const setFieldValue = (field, value) => {
    setForm((prev) => ({ ...prev, [field]: value }));
    setFieldErrors((prev) => ({ ...prev, [field]: null }));
  };

  const handleModuleChange = (event) => {
    const value = event.target.value;
    setForm((prev) => {
      if (isEditMode) return { ...prev, module: value };
      const selectedModule = modules.find((module) => String(module.id) === value);
      return { ...prev, module: value, order: String((selectedModule?.quizzes_count ?? 0) + 1) };
    });
    setFieldErrors((prev) => ({ ...prev, module: null }));
  };

  const validate = () => {
    const errors = {};
    const title = form.title.trim();

    if (!form.module) errors.module = "Module is required.";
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

    const numberOfQuestions = Number(form.number_of_questions);
    if (
      !Number.isFinite(numberOfQuestions) ||
      numberOfQuestions < MIN_QUESTIONS_PER_QUIZ ||
      numberOfQuestions > MAX_QUESTIONS_PER_QUIZ ||
      !Number.isInteger(numberOfQuestions)
    ) {
      errors.number_of_questions = `Number of questions must be a whole number between ${MIN_QUESTIONS_PER_QUIZ} and ${MAX_QUESTIONS_PER_QUIZ}.`;
    }

    if (form.available_from && form.available_until) {
      // Both are wall clocks on the programme's timezone, so they are read
      // with `fromDateTimeInputValue` rather than `new Date` — the comparison
      // happens to survive either way, but the two values mean a fixed clock
      // and reading them on the browser's is how the next edit here goes
      // wrong.
      const from = fromDateTimeInputValue(form.available_from);
      const until = fromDateTimeInputValue(form.available_until);
      if (from && until && until <= from) {
        errors.available_until = "Available until must be after available from.";
      }
    }

    const order = Number(form.order);
    if (!Number.isFinite(order) || order < 1 || !Number.isInteger(order)) {
      errors.order = "Order must be 1, 2, 3... only.";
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
      module: Number(form.module),
      title: form.title.trim(),
      description: form.description.trim(),
      passing_score: Number(form.passing_score),
      time_limit_minutes: Number(form.time_limit_minutes),
      number_of_questions: Number(form.number_of_questions),
      available_from: toIsoString(form.available_from),
      available_until: toIsoString(form.available_until),
      order: Number(form.order),
      short_answer_grading_mode: form.short_answer_grading_mode,
    };

    try {
      const response = isEditMode
        ? await updateQuizMutation.mutateAsync({ id: quiz.id, payload })
        : await createQuizMutation.mutateAsync(payload);

      toastSuccess(response?.message || `Quiz ${isEditMode ? "updated" : "created"} successfully.`);
      onSaved?.(response?.data);
      onClose();
    } catch (error) {
      const mapped = extractFieldErrors(error);
      if (mapped) setFieldErrors(mapped);
      toastError(getApiErrorMessage(error, `Unable to ${isEditMode ? "update" : "create"} quiz.`));
    }
  };

  return (
    <>
      <Modal
        isOpen={isOpen && !isQuestionsModalOpen}
        onClose={handleClose}
        icon={HelpCircle}
        title={isEditMode ? "Edit quiz" : "Add quiz"}
        subtitle={isEditMode ? quiz?.title : "Create a new quiz for this module"}
        titleClassName="text-2xl"
        maxWidth="max-w-xl"
      >
        <form onSubmit={handleSubmit} className="space-y-4">
          {isEditMode && (
            <div className="flex items-center justify-between gap-3 p-3 rounded-xl border border-cn-p-line bg-cn-p-page">
              <div>
                <p className="text-sm font-semibold text-cn-p-ink">Status</p>
                <p className="text-xs text-cn-p-ink-2 mt-0.5">
                  Publish this quiz from the quizzes list once it has questions.
                </p>
              </div>
              <StatusBadge tone="cobalt" status={quiz?.status} size="lg" />
            </div>
          )}

          <div>
            <label className={LABEL_CLASS}>Module</label>
            <select
              value={form.module}
              onChange={handleModuleChange}
              disabled={isSubmitting}
              className={`${FIELD_CLASS} cn-p-select`}
            >
              <option value="">Select a module</option>
              {modules.map((module) => (
                <option key={module.id} value={module.id}>
                  {module.title}
                </option>
              ))}
            </select>
            {fieldErrors.module && <p className={ERROR_CLASS}>{fieldErrors.module}</p>}
          </div>

          <div>
            <label className={LABEL_CLASS}>Quiz Title</label>
            <input
              type="text"
              value={form.title}
              onChange={updateField("title")}
              disabled={isSubmitting}
              placeholder="Quiz title"
              className={FIELD_CLASS}
              autoComplete="off"
            />
            {fieldErrors.title && <p className={ERROR_CLASS}>{fieldErrors.title}</p>}
          </div>

          {showTitleSuggestions && (
            <AiSuggestionsPanel
              heading="Title suggestions"
              suggestions={titleSuggestionsQuery.data?.data?.suggestions || []}
              isLoading={titleSuggestionsQuery.isFetching}
              isError={titleSuggestionsQuery.isError}
              onRetry={() => titleSuggestionsQuery.refetch()}
              onSelect={handleSelectTitleSuggestion}
              onDismiss={() => setTitleSuggestionsDismissed(true)}
            />
          )}

          <div>
            <label className={LABEL_CLASS}>Description</label>
            <textarea
              value={form.description}
              onChange={updateField("description")}
              disabled={isSubmitting}
              placeholder="Quiz instructions"
              rows={3}
              className={`${FIELD_CLASS} resize-none`}
            />
            {fieldErrors.description && <p className={ERROR_CLASS}>{fieldErrors.description}</p>}
          </div>

          {showDescriptionSuggestions && (
            <AiSuggestionsPanel
              heading="Description suggestions"
              suggestions={descriptionSuggestionsQuery.data?.data?.suggestions || []}
              isLoading={descriptionSuggestionsQuery.isFetching}
              isError={descriptionSuggestionsQuery.isError}
              onRetry={() => descriptionSuggestionsQuery.refetch()}
              onSelect={handleSelectDescriptionSuggestion}
              onDismiss={() => setDescriptionSuggestionsDismissed(true)}
              multiline
            />
          )}

          <div className="grid grid-cols-1 sm:grid-cols-3 gap-4">
            <div>
              <label className={LABEL_CLASS}>Passing Score %</label>
              <input
                type="number"
                min="0"
                max="100"
                value={form.passing_score}
                onChange={updateField("passing_score")}
                disabled={isSubmitting}
                className={FIELD_CLASS}
              />
              {fieldErrors.passing_score && <p className={ERROR_CLASS}>{fieldErrors.passing_score}</p>}
            </div>
            <div>
              <label className={LABEL_CLASS}>Time Limit (min)</label>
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
              {fieldErrors.time_limit_minutes && <p className={ERROR_CLASS}>{fieldErrors.time_limit_minutes}</p>}
            </div>
            <div>
              <label className={LABEL_CLASS}>Number of Questions</label>
              <input
                type="number"
                min={MIN_QUESTIONS_PER_QUIZ}
                max={MAX_QUESTIONS_PER_QUIZ}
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
            How many questions each attempt gets — the original quiz and every AI-regenerated retry all use this
            count ({MIN_QUESTIONS_PER_QUIZ}–{MAX_QUESTIONS_PER_QUIZ}). Each attempt is served in its own order, and a retry gets a
            fresh set of questions rather than this one again.
          </p>

          <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
            <div>
              <DateTimePicker
                tone="cobalt"
                label="Available From"
                value={form.available_from}
                onChange={(value) => setFieldValue("available_from", value)}
                disabled={isSubmitting}
                hint={`${APP_TIME_ZONE_LABEL} — the same window for every student`}
              />
              {fieldErrors.available_from && <p className={ERROR_CLASS}>{fieldErrors.available_from}</p>}
            </div>
            <div>
              <DateTimePicker
                tone="cobalt"
                label="Available Until"
                value={form.available_until}
                onChange={(value) => setFieldValue("available_until", value)}
                disabled={isSubmitting}
                min={form.available_from ? form.available_from.slice(0, 10) : undefined}
              />
              {fieldErrors.available_until && <p className={ERROR_CLASS}>{fieldErrors.available_until}</p>}
            </div>
          </div>

          <div>
            <label className={LABEL_CLASS}>Short-Answer Grading</label>
            <div className="flex gap-2">
              {SHORT_ANSWER_GRADING_MODE_OPTIONS.map((option) => (
                <button
                  key={option.value}
                  type="button"
                  onClick={() =>
                    setForm((prev) => ({ ...prev, short_answer_grading_mode: option.value }))
                  }
                  disabled={isSubmitting}
                  title={option.description}
                  className={`flex-1 px-3 py-2.5 rounded-xl text-xs font-semibold transition-all border disabled:opacity-60 disabled:cursor-not-allowed cursor-pointer ${ form.short_answer_grading_mode === option.value ? "bg-cn-p-accent text-white border-cn-p-accent" : "bg-cn-p-page text-cn-p-ink-2 border-cn-p-line hover:bg-cn-p-page" }`}
                >
                  {option.label}
                </button>
              ))}
            </div>
            <p className="text-xs text-cn-p-ink-2 mt-1.5">
              {
                SHORT_ANSWER_GRADING_MODE_OPTIONS.find(
                  (option) => option.value === form.short_answer_grading_mode
                )?.description
              }
            </p>
          </div>

          <div className="w-32">
            <label className={LABEL_CLASS}>Order</label>
            <input
              type="number"
              min="1"
              step="1"
              value={form.order}
              onChange={updateField("order")}
              onKeyDown={(event) => {
                if (["-", "e", "E", "+"].includes(event.key)) event.preventDefault();
              }}
              disabled={isSubmitting}
              className={FIELD_CLASS}
            />
            <p className="mt-1.5 text-xs text-cn-p-ink-2">1 = first position</p>
            {fieldErrors.order && <p className={ERROR_CLASS}>{fieldErrors.order}</p>}
          </div>

          {isEditMode && (
            <div>
              <label className={LABEL_CLASS}>Questions</label>
              <button
                type="button"
                onClick={() => setIsQuestionsModalOpen(true)}
                className="w-full flex items-center justify-center gap-2 py-3 border border-cn-p-line rounded-xl text-xs text-cn-p-ink-2 bg-cn-p-page hover:bg-cn-p-page hover:border-cn-p-accent hover:text-cn-p-accent transition cursor-pointer"
              >
                <ListChecks className="w-3.5 h-3.5" />
                Manage questions
              </button>
            </div>
          )}

          {/* Edit mode only: the policy hangs off a quiz id, so there is
              nothing to attach one to until the quiz exists. It saves
              itself — a different endpoint on a different model — which is
              why every control inside it is type="button". */}
          {isEditMode && quiz?.id && (
            <div>
              <label className={LABEL_CLASS}>Exam conditions</label>
              <ExamIntegrityPanel quizId={quiz.id} />
            </div>
          )}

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
              disabled={isSubmitting || modules.length === 0}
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
                  {isEditMode ? "Save Changes" : "Create Quiz"}
                </>
              )}
            </button>
          </div>

          {modules.length === 0 && (
            <p className="text-[11px] text-cn-p-accent flex items-center gap-1.5">
              Create a module first before adding a quiz.
            </p>
          )}
        </form>
      </Modal>

      {isEditMode && (
        <TeacherQuizQuestionsModal
          isOpen={isQuestionsModalOpen}
          onClose={() => setIsQuestionsModalOpen(false)}
          quiz={quiz}
        />
      )}
    </>
  );
}

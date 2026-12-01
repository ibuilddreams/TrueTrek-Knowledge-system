"use client";

import { useEffect, useRef, useState } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import {
  Check,
  ClipboardCheck,
  FileText,
  Paperclip,
  Plus,
  Trash2,
  Upload,
  X,
} from "lucide-react";
import Modal from "@/components/ui/Modal";
import DateTimePicker from "@/components/ui/DateTimePicker";
import {
  APP_TIME_ZONE_LABEL,
  dateTimeInputValueToIso,
  toDateTimeInputValue,
} from "@/lib/datetime";
import AiSuggestionsPanel from "@/components/ui/AiSuggestionsPanel";
import AssignmentAttachmentsModal from "@/components/features/admin/AssignmentAttachmentsModal";
import {
  createAssignment,
  getAssignmentDescriptionSuggestions,
  getAssignmentTitleSuggestions,
  updateAssignment,
  uploadAssignmentAttachment,
} from "@/services/assignmentsService";
import { useDebouncedValue } from "@/hooks/useDebouncedValue";
import { getApiErrorMessage } from "@/lib/apiErrors";
import { toastError, toastSuccess } from "@/lib/toast";

const INITIAL_FORM = {
  module: "",
  title: "",
  description: "",
  due_date: "",
  total_marks: "100",
  status: "DRAFT",
  grading_mode: "MANUAL",
  allow_resubmission: false,
  order: "1",
  grading_method: "RUBRIC",
};

const EMPTY_CRITERION = { name: "", description: "", max_marks: "10" };

const STATUS_OPTIONS = [
  { value: "DRAFT", label: "Draft" },
  { value: "PUBLISHED", label: "Published" },
  { value: "ARCHIVED", label: "Archived" },
];

const GRADING_MODE_OPTIONS = [
  {
    value: "MANUAL",
    label: "Manual review",
    description: "A teacher grades each submission by hand.",
  },
  {
    value: "AI",
    label: "AI Grading",
    description:
      "Elite Coach AI grades each submission and assigns academic marks — see below.",
  },
];

const GRADING_METHOD_OPTIONS = [
  {
    value: "RUBRIC",
    label: "Rubric / criteria based",
    description:
      "Grade the whole submission holistically against named criteria (e.g. Understanding, Accuracy).",
  },
  {
    value: "QUESTION_BASED",
    label: "Question based",
    description:
      "Grade each question separately — use when the assignment has clearly identifiable questions with their own marks.",
  },
];

const FIELD_CLASS =
  "w-full px-3 py-3 bg-cn-p-card border border-cn-p-line-2 focus:border-cn-p-accent focus:outline-none rounded-cn-p-sm text-sm text-cn-p-ink placeholder:text-cn-p-muted transition disabled:opacity-60";

const LABEL_CLASS =
  "block mb-1.5 text-[13px] font-semibold text-cn-p-ink";

const ERROR_CLASS = "text-[11px] text-cn-p-bad mt-1";

// The two converters these forms used to carry a copy of each are now one
// pair in `lib/datetime.js`, and they no longer read the browser's clock: a
// deadline is the same instant for everybody, so it is set and shown on the
// programme's own timezone. `empty` is what each form's payload wants for an
// unset value, which is the only thing that ever differed between the copies.
function toDatetimeLocalValue(isoString) {
  return toDateTimeInputValue(isoString);
}

function toIsoString(datetimeLocalValue) {
  return dateTimeInputValueToIso(datetimeLocalValue) ?? "";
}

function formatFileSize(bytes) {
  if (!Number.isFinite(bytes)) return "";
  if (bytes < 1024) return `${bytes} B`;
  if (bytes < 1024 * 1024) return `${(bytes / 1024).toFixed(1)} KB`;
  return `${(bytes / (1024 * 1024)).toFixed(1)} MB`;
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

export default function AddAssignmentModal({
  isOpen,
  onClose,
  modules = [],
  defaultModuleId,
  assignment,
  onSaved,
}) {
  const isEditMode = Boolean(assignment);
  const queryClient = useQueryClient();

  const [form, setForm] = useState(INITIAL_FORM);
  const [fieldErrors, setFieldErrors] = useState({});
  const [rubricCriteria, setRubricCriteria] = useState([]);
  const [isAttachmentsModalOpen, setIsAttachmentsModalOpen] = useState(false);
  const [pendingAttachments, setPendingAttachments] = useState([]);
  const pendingAttachmentInputRef = useRef(null);

  const [titleSuggestionsDismissed, setTitleSuggestionsDismissed] =
    useState(false);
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
    queryKey: ["assignment-title-suggestions", form.module, debouncedTitle],
    queryFn: () =>
      getAssignmentTitleSuggestions({
        module: Number(form.module),
        draftTitle: debouncedTitle,
      }),
    enabled: showTitleSuggestions,
    retry: false,
    staleTime: 5 * 60 * 1000,
  });

  const handleSelectTitleSuggestion = (suggestion) => {
    setForm((prev) => ({ ...prev, title: suggestion }));
    setAppliedTitleSuggestion(suggestion);
  };

  const [descriptionSuggestionsDismissed, setDescriptionSuggestionsDismissed] =
    useState(false);
  const [appliedDescriptionSuggestion, setAppliedDescriptionSuggestion] =
    useState(null);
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
    queryKey: [
      "assignment-description-suggestions",
      form.module,
      form.title,
      debouncedDescription,
    ],
    queryFn: () =>
      getAssignmentDescriptionSuggestions({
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

  const createAssignmentMutation = useMutation({
    mutationFn: (payload) => createAssignment(payload),
    onSuccess: (_data, payload) => {
      queryClient.invalidateQueries({
        queryKey: ["assignments", payload.module],
      });
    },
  });

  const updateAssignmentMutation = useMutation({
    mutationFn: ({ id, payload }) => updateAssignment(id, payload),
    onSuccess: (_data, { payload }) => {
      queryClient.invalidateQueries({
        queryKey: ["assignments", payload.module],
      });
    },
  });

  const isSubmitting =
    createAssignmentMutation.isPending || updateAssignmentMutation.isPending;

  useEffect(() => {
    if (!isOpen) return;
    if (assignment) {
      setForm({
        module: String(assignment.module?.id ?? assignment.module ?? ""),
        title: assignment.title || "",
        description: assignment.description || "",
        due_date: toDatetimeLocalValue(assignment.due_date),
        total_marks: String(assignment.total_marks ?? 100),
        status: assignment.status || "DRAFT",
        grading_mode: assignment.grading_mode || "MANUAL",
        allow_resubmission: Boolean(assignment.allow_resubmission),
        order: String(assignment.order ?? 1),
        grading_method: assignment.rubric?.grading_method || "RUBRIC",
      });
      setRubricCriteria(
        (assignment.rubric?.criteria || []).map((criterion) => ({
          name: criterion.name || "",
          description: criterion.description || "",
          max_marks: String(criterion.max_marks ?? 10),
        })),
      );
    } else {
      const initialModuleId = defaultModuleId
        ? String(defaultModuleId)
        : String(modules[0]?.id || "");
      const initialModule = modules.find(
        (module) => String(module.id) === initialModuleId,
      );
      setForm({
        ...INITIAL_FORM,
        module: initialModuleId,
        order: String((initialModule?.assignments_count ?? 0) + 1),
      });
      setRubricCriteria([]);
    }
    setFieldErrors({});
    setPendingAttachments([]);
    setTitleSuggestionsDismissed(false);
    setAppliedTitleSuggestion(null);
    setDescriptionSuggestionsDismissed(false);
    setAppliedDescriptionSuggestion(null);
  }, [isOpen, defaultModuleId, assignment, modules]);

  const addCriterion = () =>
    setRubricCriteria((prev) => [...prev, { ...EMPTY_CRITERION }]);
  const removeCriterion = (index) =>
    setRubricCriteria((prev) => prev.filter((_, i) => i !== index));
  const updateCriterion = (index, field, value) =>
    setRubricCriteria((prev) =>
      prev.map((criterion, i) =>
        i === index ? { ...criterion, [field]: value } : criterion,
      ),
    );

  const handleClose = () => {
    if (isSubmitting) return;
    onClose();
  };

  const handlePendingAttachmentChange = (event) => {
    const files = Array.from(event.target.files || []);
    if (files.length) {
      setPendingAttachments((prev) => [...prev, ...files]);
    }
    event.target.value = "";
  };

  const removePendingAttachment = (index) => {
    setPendingAttachments((prev) => prev.filter((_, i) => i !== index));
  };

  const updateField = (field) => (event) => {
    const value =
      event.target.type === "checkbox"
        ? event.target.checked
        : event.target.value;
    setForm((prev) => ({ ...prev, [field]: value }));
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
      const selectedModule = modules.find(
        (module) => String(module.id) === value,
      );
      return {
        ...prev,
        module: value,
        order: String((selectedModule?.assignments_count ?? 0) + 1),
      };
    });
    setFieldErrors((prev) => ({ ...prev, module: null }));
  };

  const validate = () => {
    const errors = {};
    const title = form.title.trim();

    if (!form.module) errors.module = "Module is required.";
    if (!title) errors.title = "Title is required.";
    if (title.length > 255)
      errors.title = "Title must be at most 255 characters.";
    if (!form.due_date) errors.due_date = "Due date is required.";

    const totalMarks = Number(form.total_marks);
    if (!Number.isFinite(totalMarks) || totalMarks <= 0) {
      errors.total_marks = "Total marks must be greater than zero.";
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
      due_date: toIsoString(form.due_date),
      total_marks: Number(form.total_marks),
      status: form.status,
      grading_mode: form.grading_mode,
      allow_resubmission: form.allow_resubmission,
      order: Number(form.order),
    };

    if (form.grading_mode === "AI") {
      payload.rubric = {
        grading_method: form.grading_method,
        criteria: rubricCriteria
          .filter((criterion) => criterion.name.trim())
          .map((criterion) => ({
            name: criterion.name.trim(),
            description: criterion.description.trim(),
            max_marks: Number(criterion.max_marks) || 10,
          })),
      };
    }

    try {
      const response = isEditMode
        ? await updateAssignmentMutation.mutateAsync({
            id: assignment.id,
            payload,
          })
        : await createAssignmentMutation.mutateAsync(payload);

      const newAssignmentId = response?.data?.id;
      if (!isEditMode && newAssignmentId && pendingAttachments.length > 0) {
        const results = await Promise.allSettled(
          pendingAttachments.map((file) =>
            uploadAssignmentAttachment(newAssignmentId, file),
          ),
        );
        const failedCount = results.filter(
          (result) => result.status === "rejected",
        ).length;
        if (failedCount > 0) {
          toastError(
            `Assignment created, but ${failedCount} of ${pendingAttachments.length} attachment(s) failed to upload.`,
          );
        }
        queryClient.invalidateQueries({
          queryKey: ["assignments", payload.module],
        });
        queryClient.invalidateQueries({
          queryKey: ["assignment-attachments", newAssignmentId],
        });
      }

      toastSuccess(
        response?.message ||
          `Assignment ${isEditMode ? "updated" : "created"} successfully.`,
      );
      onSaved?.(response?.data);
      onClose();
    } catch (error) {
      const mapped = extractFieldErrors(error);
      if (mapped) setFieldErrors(mapped);
      toastError(
        getApiErrorMessage(
          error,
          `Unable to ${isEditMode ? "update" : "create"} assignment.`,
        ),
      );
    }
  };

  const isQuestionBased = form.grading_method === "QUESTION_BASED";
  const itemNoun = isQuestionBased ? "Question" : "Criterion";
  const criteriaMarksSum = rubricCriteria.reduce(
    (sum, criterion) => sum + (Number(criterion.max_marks) || 0),
    0,
  );
  const totalMarksNumber = Number(form.total_marks) || 0;
  const marksSumMismatch =
    form.grading_mode === "AI" && criteriaMarksSum !== totalMarksNumber;

  return (
    <Modal
      isOpen={isOpen}
      onClose={handleClose}
      icon={ClipboardCheck}
      title={isEditMode ? "Edit assignment" : "Add assignment"}
      subtitle={
        isEditMode
          ? assignment?.title
          : "Create a new assignment for this module"
      }
      titleClassName="text-2xl"
      maxWidth="max-w-xl"
    >
      <form onSubmit={handleSubmit} className="space-y-4">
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
          {fieldErrors.module && (
            <p className={ERROR_CLASS}>{fieldErrors.module}</p>
          )}
        </div>

        <div>
          <label className={LABEL_CLASS}>Assignment Title</label>
          <input
            type="text"
            value={form.title}
            onChange={updateField("title")}
            disabled={isSubmitting}
            placeholder="Assignment title"
            className={FIELD_CLASS}
            autoComplete="off"
          />
          {fieldErrors.title && (
            <p className={ERROR_CLASS}>{fieldErrors.title}</p>
          )}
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
            placeholder="Assignment instructions"
            rows={3}
            className={`${FIELD_CLASS} resize-none`}
          />
          {fieldErrors.description && (
            <p className={ERROR_CLASS}>{fieldErrors.description}</p>
          )}
        </div>

        {showDescriptionSuggestions && (
          <AiSuggestionsPanel
            heading="Description suggestions"
            suggestions={
              descriptionSuggestionsQuery.data?.data?.suggestions || []
            }
            isLoading={descriptionSuggestionsQuery.isFetching}
            isError={descriptionSuggestionsQuery.isError}
            onRetry={() => descriptionSuggestionsQuery.refetch()}
            onSelect={handleSelectDescriptionSuggestion}
            onDismiss={() => setDescriptionSuggestionsDismissed(true)}
            multiline
          />
        )}

        <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
          <div>
            <DateTimePicker
              tone="cobalt"
              label="Due Date"
              value={form.due_date}
              onChange={(value) => setFieldValue("due_date", value)}
              disabled={isSubmitting}
              hint={`${APP_TIME_ZONE_LABEL} — the same deadline for every student`}
            />
            {fieldErrors.due_date && (
              <p className={ERROR_CLASS}>{fieldErrors.due_date}</p>
            )}
          </div>
          <div>
            <label className={LABEL_CLASS}>Total Marks</label>
            <input
              type="number"
              min="1"
              value={form.total_marks}
              onChange={updateField("total_marks")}
              disabled={isSubmitting}
              className={FIELD_CLASS}
            />
            {fieldErrors.total_marks && (
              <p className={ERROR_CLASS}>{fieldErrors.total_marks}</p>
            )}
          </div>
        </div>

        <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
          <div>
            <label className={LABEL_CLASS}>Status</label>
            <select
              value={form.status}
              onChange={updateField("status")}
              disabled={isSubmitting}
              className={`${FIELD_CLASS} cn-p-select`}
            >
              {STATUS_OPTIONS.map((option) => (
                <option key={option.value} value={option.value}>
                  {option.label}
                </option>
              ))}
            </select>
            {fieldErrors.status && (
              <p className={ERROR_CLASS}>{fieldErrors.status}</p>
            )}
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
                if (
                  event.key === "-" ||
                  event.key === "e" ||
                  event.key === "E" ||
                  event.key === "+"
                ) {
                  event.preventDefault();
                }
              }}
              disabled={isSubmitting}
              className={FIELD_CLASS}
            />
            <p className="mt-1.5 text-xs text-cn-p-ink-2">
              1 = first position
            </p>
            {fieldErrors.order && (
              <p className={ERROR_CLASS}>{fieldErrors.order}</p>
            )}
          </div>
        </div>

        <div>
          <label className={LABEL_CLASS}>Grading</label>
          <div className="flex gap-2">
            {GRADING_MODE_OPTIONS.map((option) => (
              <button
                key={option.value}
                type="button"
                onClick={() =>
                  setForm((prev) => ({ ...prev, grading_mode: option.value }))
                }
                disabled={isSubmitting}
                title={option.description}
                className={`flex-1 px-3 py-2.5 rounded-xl text-xs font-semibold transition-all flex items-center justify-center gap-1.5 border disabled:opacity-60 disabled:cursor-not-allowed cursor-pointer ${ form.grading_mode === option.value ? "bg-cn-p-accent text-white border-cn-p-accent" : "bg-cn-p-page text-cn-p-ink-2 border-cn-p-line hover:bg-cn-p-page" }`}
              >
                {option.label}
              </button>
            ))}
          </div>
          <p className="text-xs text-cn-p-ink-2 mt-1.5">
            {
              GRADING_MODE_OPTIONS.find(
                (option) => option.value === form.grading_mode,
              )?.description
            }
          </p>
        </div>

        {form.grading_mode === "AI" && (
          <div className="space-y-4 p-3 rounded-xl border border-cn-p-soft bg-cn-p-soft">
            <div>
              <label className={LABEL_CLASS}>Grading Method</label>
              <div className="flex gap-2">
                {GRADING_METHOD_OPTIONS.map((option) => (
                  <button
                    key={option.value}
                    type="button"
                    onClick={() =>
                      setForm((prev) => ({
                        ...prev,
                        grading_method: option.value,
                      }))
                    }
                    disabled={isSubmitting}
                    title={option.description}
                    className={`flex-1 px-3 py-2.5 rounded-xl text-xs font-semibold transition-all border disabled:opacity-60 disabled:cursor-not-allowed cursor-pointer ${ form.grading_method === option.value ? "bg-cn-p-accent text-white border-cn-p-accent" : "bg-cn-p-card text-cn-p-ink-2 border-cn-p-line hover:bg-cn-p-page" }`}
                  >
                    {option.label}
                  </button>
                ))}
              </div>
              <p className="text-xs text-cn-p-ink-2 mt-1.5 grading-callout-hint">
                {
                  GRADING_METHOD_OPTIONS.find(
                    (option) => option.value === form.grading_method,
                  )?.description
                }
              </p>
            </div>

            <div>
              <label className={LABEL_CLASS}>
                {isQuestionBased ? "Questions" : "Grading Rubric Criteria"}
              </label>
              <div className="space-y-2">
                {rubricCriteria.map((criterion, index) => (
                  <div
                    key={index}
                    className="flex gap-2 items-start p-2.5 rounded-xl border border-cn-p-line bg-cn-p-card"
                  >
                    <div className="flex-1 space-y-1.5">
                      <input
                        type="text"
                        placeholder={
                          isQuestionBased
                            ? "Question label (e.g. Question 1)"
                            : "Criterion name"
                        }
                        value={criterion.name}
                        onChange={(event) =>
                          updateCriterion(index, "name", event.target.value)
                        }
                        disabled={isSubmitting}
                        className={FIELD_CLASS}
                      />
                      <textarea
                        placeholder={
                          isQuestionBased
                            ? "The actual question text"
                            : "Description (optional)"
                        }
                        value={criterion.description}
                        onChange={(event) =>
                          updateCriterion(
                            index,
                            "description",
                            event.target.value,
                          )
                        }
                        disabled={isSubmitting}
                        rows={2}
                        className={`${FIELD_CLASS} resize-none`}
                      />
                    </div>
                    <div className="w-24">
                      <input
                        type="number"
                        min="1"
                        placeholder="Marks"
                        value={criterion.max_marks}
                        onChange={(event) =>
                          updateCriterion(
                            index,
                            "max_marks",
                            event.target.value,
                          )
                        }
                        disabled={isSubmitting}
                        className={FIELD_CLASS}
                      />
                    </div>
                    <button
                      type="button"
                      onClick={() => removeCriterion(index)}
                      disabled={isSubmitting}
                      title={`Remove ${itemNoun.toLowerCase()}`}
                      aria-label={`Remove ${itemNoun.toLowerCase()}`}
                      className="w-9 h-9 flex items-center justify-center rounded-lg border border-cn-p-line text-cn-p-bad hover:bg-cn-p-bad-bg transition cursor-pointer disabled:opacity-60 disabled:cursor-not-allowed"
                    >
                      <Trash2 className="w-3.5 h-3.5" />
                    </button>
                  </div>
                ))}
              </div>
              <button
                type="button"
                onClick={addCriterion}
                disabled={isSubmitting}
                className="mt-2 w-full flex items-center justify-center gap-2 py-2.5 border border-dashed border-cn-p-line rounded-lg text-xs text-cn-p-ink-2 grading-callout-hint hover:border-cn-p-accent hover:text-cn-p-accent transition cursor-pointer disabled:opacity-60 disabled:cursor-not-allowed"
              >
                <Plus className="w-3.5 h-3.5" />
                Add {itemNoun}
              </button>
              <p
                className={
                  marksSumMismatch
                    ? "mt-1.5 text-xs tracking-wider text-cn-p-accent font-semibold"
                    : "mt-1.5 text-xs tracking-wider text-cn-p-ink-2 grading-callout-hint"
                }
              >
                {itemNoun} marks total: {criteriaMarksSum} /{" "}
                {totalMarksNumber || "—"}
                {marksSumMismatch
                  ? " — must match Total Marks exactly before publishing."
                  : ""}
              </p>
              {fieldErrors.rubric && (
                <p className={ERROR_CLASS}>{fieldErrors.rubric}</p>
              )}
            </div>
          </div>
        )}

        <div className="flex items-center justify-between gap-3 p-3 rounded-xl border border-cn-p-line bg-cn-p-page">
          <div>
            <p className="text-sm font-semibold text-cn-p-ink">Allow Resubmission</p>
            <p className="text-xs text-cn-p-ink-2 mt-0.5">
              Let students resubmit after the due date
            </p>
          </div>
          <input
            type="checkbox"
            checked={form.allow_resubmission}
            onChange={updateField("allow_resubmission")}
            disabled={isSubmitting}
            className="w-4 h-4 accent-cn-p-accent cursor-pointer"
          />
        </div>

        <div>
          <label className={LABEL_CLASS}>Attachments</label>
          {isEditMode ? (
            <button
              type="button"
              onClick={() => setIsAttachmentsModalOpen(true)}
              className="w-full flex items-center justify-center gap-2 py-3 border border-cn-p-line rounded-xl text-xs text-cn-p-ink-2 bg-cn-p-page hover:bg-cn-p-page hover:border-cn-p-accent hover:text-cn-p-accent transition cursor-pointer"
            >
              <Paperclip className="w-3.5 h-3.5" />
              Manage attachments
            </button>
          ) : (
            <div className="space-y-2">
              {pendingAttachments.length > 0 && (
                <ul className="space-y-2">
                  {pendingAttachments.map((file, index) => (
                    <li
                      key={`${file.name}-${file.lastModified}-${index}`}
                      className="flex items-center gap-3 p-2.5 rounded-xl border border-cn-p-line bg-cn-p-card"
                    >
                      <div className="w-8 h-8 rounded-lg bg-cn-p-soft border border-cn-p-soft text-cn-p-soft-ink flex items-center justify-center shrink-0">
                        <FileText className="w-3.5 h-3.5" />
                      </div>
                      <div className="min-w-0 flex-1">
                        <p className="text-sm font-semibold text-cn-p-ink truncate">
                          {file.name}
                        </p>
                        <p className="text-xs text-cn-p-ink-2 mt-0.5">
                          {formatFileSize(file.size)}
                        </p>
                      </div>
                      <button
                        type="button"
                        onClick={() => removePendingAttachment(index)}
                        disabled={isSubmitting}
                        title="Remove attachment"
                        aria-label="Remove attachment"
                        className="w-7 h-7 flex items-center justify-center rounded-lg border border-cn-p-line text-cn-p-bad hover:bg-cn-p-bad-bg transition cursor-pointer disabled:opacity-60 disabled:cursor-not-allowed"
                      >
                        <Trash2 className="w-3.5 h-3.5" />
                      </button>
                    </li>
                  ))}
                </ul>
              )}
              <input
                ref={pendingAttachmentInputRef}
                type="file"
                multiple
                className="hidden"
                onChange={handlePendingAttachmentChange}
              />
              <button
                type="button"
                onClick={() => pendingAttachmentInputRef.current?.click()}
                disabled={isSubmitting}
                className="w-full flex items-center justify-center gap-2 py-3 border border-dashed border-cn-p-line rounded-lg text-xs text-cn-p-ink-2 hover:border-cn-p-accent hover:text-cn-p-accent transition cursor-pointer disabled:opacity-60 disabled:cursor-not-allowed"
              >
                <Upload className="w-3.5 h-3.5" />
                Add attachment
              </button>
              <p className="text-xs text-cn-p-ink-2">
                Files upload once the assignment is created · PDF, DOC/DOCX,
                PPT/PPTX, ZIP, JPG/PNG/WEBP · up to 50MB
              </p>
            </div>
          )}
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
                {isEditMode ? "Save Changes" : "Create Assignment"}
              </>
            )}
          </button>
        </div>

        {modules.length === 0 && (
          <p className="text-[11px] text-cn-p-accent flex items-center gap-1.5">
            Create a module first before adding an assignment.
          </p>
        )}
      </form>

      {isEditMode && (
        <AssignmentAttachmentsModal
          isOpen={isAttachmentsModalOpen}
          onClose={() => setIsAttachmentsModalOpen(false)}
          assignment={assignment}
          moduleId={assignment.module?.id ?? assignment.module}
        />
      )}
    </Modal>
  );
}

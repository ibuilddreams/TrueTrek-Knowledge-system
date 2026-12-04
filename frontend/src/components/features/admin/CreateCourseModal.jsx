"use client";

import { useEffect, useState } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { BookPlus, Check, Edit3, Link2, Upload, X } from "lucide-react";
import Modal from "@/components/ui/Modal";
import SearchableSelect from "@/components/ui/SearchableSelect";
import MultiSelect from "@/components/ui/MultiSelect";
import LearningOutcomesField, {
  cleanLearningOutcomes,
} from "@/components/features/courses/LearningOutcomesField";
import { createCourse, getCourseById, getCourseStatusChoices, updateCourse } from "@/services/coursesService";
import { createCategory, getCategories } from "@/services/categoriesService";
import { createTag, getTags } from "@/services/tagsService";
import { getTeachers } from "@/services/teachersService";
import { getApiErrorMessage } from "@/lib/apiErrors";
import { sanitizeAmountInput, formatAmountOnBlur } from "@/lib/amountInput";
import {
  DELIVERY_MODES,
  DELIVERY_MODE_OPTIONS,
  deliveryModeDescription,
  introVideoCopy,
  usesIntroVideo,
} from "@/lib/courseDeliveryMode";
import { isIframeEmbedCode, normalizePastedVideoInput } from "@/lib/videoEmbed";
import { toastError, toastSuccess } from "@/lib/toast";

// A course's one introduction, and the two ways of providing it — the same
// choice `AddLessonModal` offers a video lesson, with the same wording, since
// it is the same decision about the same kind of file.
const INTRO_VIDEO_SOURCES = [
  { value: "LINK", label: "Paste link", icon: Link2 },
  { value: "UPLOAD", label: "Upload video", icon: Upload },
];

const INTRO_VIDEO_ACCEPT = ".mp4,.mov,.webm,.mkv,.avi";

const DIFFICULTY_OPTIONS = [
  { value: "BEGINNER", label: "Beginner" },
  { value: "INTERMEDIATE", label: "Intermediate" },
  { value: "ADVANCED", label: "Advanced" },
];

const INITIAL_FORM = {
  title: "",
  code: "",
  description: "",
  category: "",
  status: "DRAFT",
  difficulty: "BEGINNER",
  delivery_mode: DELIVERY_MODES.SELF_PACED,
  intro_video_url: "",
  duration_minutes: "0",
  amount: "0",
};

const FIELD_CLASS =
  "w-full px-3 py-3 bg-cn-p-card border border-cn-p-line-2 focus:border-cn-p-accent focus:outline-none rounded-cn-p-sm text-sm text-cn-p-ink placeholder:text-cn-p-muted transition disabled:opacity-60";

const LABEL_CLASS =
  "block mb-1.5 text-[13px] font-semibold text-cn-p-ink";

const ERROR_CLASS = "text-[11px] text-cn-p-bad mt-1";

export default function CreateCourseModal({ isOpen, onClose, onSaved, course }) {
  const isEditMode = Boolean(course);
  const queryClient = useQueryClient();

  const [form, setForm] = useState(INITIAL_FORM);
  const [thumbnailFile, setThumbnailFile] = useState(null);
  const [existingThumbnailUrl, setExistingThumbnailUrl] = useState(null);
  const [introVideoSource, setIntroVideoSource] = useState("LINK");
  const [introVideoFile, setIntroVideoFile] = useState(null);
  const [existingIntroVideoFileUrl, setExistingIntroVideoFileUrl] = useState(null);
  const [selectedTagIds, setSelectedTagIds] = useState([]);
  const [selectedInstructorIds, setSelectedInstructorIds] = useState([]);
  const [leadInstructorIds, setLeadInstructorIds] = useState([]);
  const [learningOutcomes, setLearningOutcomes] = useState([]);

  const [fieldErrors, setFieldErrors] = useState({});
  const [isSubmitting, setIsSubmitting] = useState(false);

  const categoriesQuery = useQuery({
    queryKey: ["categories"],
    queryFn: async () => {
      const response = await getCategories({ pageSize: 100 });
      return response?.data?.results || [];
    },
    enabled: isOpen,
  });

  const tagsQuery = useQuery({
    queryKey: ["tags"],
    queryFn: async () => {
      const response = await getTags();
      return response?.data || [];
    },
    enabled: isOpen,
  });

  const teachersQuery = useQuery({
    queryKey: ["teachers"],
    queryFn: async () => {
      const response = await getTeachers();
      return response?.data?.users || [];
    },
    enabled: isOpen,
  });

  const statusChoicesQuery = useQuery({
    queryKey: ["courseStatusChoices"],
    queryFn: async () => {
      const response = await getCourseStatusChoices();
      return response?.data || [];
    },
    enabled: isOpen,
  });

  const courseDetailQuery = useQuery({
    queryKey: ["course", course?.id],
    queryFn: async () => {
      const response = await getCourseById(course.id);
      return response?.data || null;
    },
    enabled: isOpen && Boolean(course?.id),
  });

  const categories = categoriesQuery.data || [];
  const tags = tagsQuery.data || [];
  const teachers = teachersQuery.data || [];
  const statusOptions = statusChoicesQuery.data || [];
  const isLoadingOptions =
    categoriesQuery.isLoading || tagsQuery.isLoading || teachersQuery.isLoading || statusChoicesQuery.isLoading;
  const isLoadingCourse = courseDetailQuery.isLoading;

  const createCategoryMutation = useMutation({
    mutationFn: (payload) => createCategory(payload),
    onSuccess: (response) => {
      const category = response?.data;
      queryClient.setQueryData(["categories"], (old) => (category && old ? [...old, category] : old));
      queryClient.invalidateQueries({ queryKey: ["categories"] });
    },
  });

  const createTagMutation = useMutation({
    mutationFn: (payload) => createTag(payload),
    onSuccess: (response) => {
      const tag = response?.data;
      queryClient.setQueryData(["tags"], (old) => (tag && old ? [...old, tag] : old));
      queryClient.invalidateQueries({ queryKey: ["tags"] });
    },
  });

  useEffect(() => {
    if (!isOpen) return;
    setForm(INITIAL_FORM);
    setThumbnailFile(null);
    setExistingThumbnailUrl(null);
    setIntroVideoSource("LINK");
    setIntroVideoFile(null);
    setExistingIntroVideoFileUrl(null);
    setSelectedTagIds([]);
    setSelectedInstructorIds([]);
    setLeadInstructorIds([]);
    setLearningOutcomes([]);
    setFieldErrors({});
  }, [isOpen]);

  useEffect(() => {
    const detail = courseDetailQuery.data;
    if (!isOpen || !course || !detail) return;

    setForm({
      title: detail.title || "",
      code: detail.code || "",
      description: detail.description || "",
      category: detail.category?.id || "",
      status: detail.status || "DRAFT",
      difficulty: detail.difficulty || "BEGINNER",
      delivery_mode: detail.delivery_mode || DELIVERY_MODES.SELF_PACED,
      intro_video_url: detail.intro_video_url || "",
      duration_minutes: String(detail.duration_minutes ?? 0),
      amount: String(detail.amount ?? 0),
    });
    setExistingThumbnailUrl(detail.thumbnail || null);
    // A course carries one of the two, so what it already holds decides which
    // box opens — an uploaded introduction must not land on a link field that
    // reads as empty.
    setExistingIntroVideoFileUrl(detail.intro_video_file || null);
    setIntroVideoFile(null);
    setIntroVideoSource(detail.intro_video_file ? "UPLOAD" : "LINK");
    setLearningOutcomes(detail.learning_outcomes || []);
    setSelectedTagIds((detail.tags || []).map((tag) => tag.id));
    setSelectedInstructorIds((detail.instructors || []).map((instructor) => instructor.id));
    setLeadInstructorIds(
      (detail.instructors || []).filter((instructor) => instructor.is_lead).map((instructor) => instructor.id)
    );
  }, [isOpen, course, courseDetailQuery.data]);

  useEffect(() => {
    if (!isOpen) return;
    const failedQuery = [categoriesQuery, tagsQuery, teachersQuery, statusChoicesQuery].find(
      (query) => query.isError
    );
    if (failedQuery) {
      toastError(getApiErrorMessage(failedQuery.error, "Unable to load course options."));
    }
  }, [isOpen, categoriesQuery.isError, tagsQuery.isError, teachersQuery.isError, statusChoicesQuery.isError]);

  useEffect(() => {
    if (!isOpen || !courseDetailQuery.isError) return;
    toastError(getApiErrorMessage(courseDetailQuery.error, "Unable to load course details."));
  }, [isOpen, courseDetailQuery.isError]);

  const handleClose = () => {
    if (isSubmitting) return;
    onClose();
  };

  const updateField = (field) => (event) => {
    setForm((prev) => ({ ...prev, [field]: event.target.value }));
    setFieldErrors((prev) => ({ ...prev, [field]: null }));
  };

  const handleAmountChange = (event) => {
    setForm((prev) => ({ ...prev, amount: sanitizeAmountInput(event.target.value) }));
    setFieldErrors((prev) => ({ ...prev, amount: null }));
  };

  const handleAmountBlur = (event) => {
    setForm((prev) => ({ ...prev, amount: formatAmountOnBlur(event.target.value) }));
  };

  // All three course types carry an introductory video, so switching between
  // them keeps whatever has been entered — only the wording over the field
  // changes, and the server keeps the value too. The clearing branch below is
  // for a type this build does not know, which has no field to show it in.
  const handleDeliveryModeChange = (event) => {
    const delivery_mode = event.target.value;
    const keepsVideo = usesIntroVideo(delivery_mode);
    setForm((prev) => ({
      ...prev,
      delivery_mode,
      intro_video_url: keepsVideo ? prev.intro_video_url : "",
    }));
    if (!keepsVideo) setIntroVideoFile(null);
    setFieldErrors((prev) => ({
      ...prev,
      delivery_mode: null,
      intro_video_url: null,
      intro_video_file: null,
    }));
  };

  // Switching between the two empties the one being left behind, so what the
  // form shows is what will be saved: the server keeps only one of the pair.
  const handleIntroVideoSourceChange = (source) => {
    setIntroVideoSource(source);
    setIntroVideoFile(null);
    setForm((prev) => ({ ...prev, intro_video_url: "" }));
    setFieldErrors((prev) => ({ ...prev, intro_video_url: null, intro_video_file: null }));
  };

  const handleIntroVideoFileChange = (event) => {
    setIntroVideoFile(event.target.files?.[0] || null);
    setFieldErrors((prev) => ({ ...prev, intro_video_url: null, intro_video_file: null }));
  };

  // Paste a whole <iframe> and we keep the link out of it, exactly as the
  // lesson form does.
  const handleIntroVideoChange = (event) => {
    const value = normalizePastedVideoInput(event.target.value);
    setForm((prev) => ({ ...prev, intro_video_url: value }));
    setFieldErrors((prev) => ({ ...prev, intro_video_url: null }));
  };

  const introVideo = introVideoCopy(form.delivery_mode);
  const isUploadingIntroVideo = introVideoSource === "UPLOAD";
  // The server reports both halves of one decision under either key, so the
  // message is shown against whichever box the admin is actually using.
  const introVideoError = fieldErrors.intro_video_url || fieldErrors.intro_video_file;
  const hasIntroVideo = isUploadingIntroVideo
    ? Boolean(introVideoFile || existingIntroVideoFileUrl)
    : Boolean(form.intro_video_url.trim());

  const categoryOptions = categories.map((category) => ({ value: category.id, label: category.name }));
  const tagOptions = tags.map((tag) => ({ value: tag.id, label: tag.name }));
  const instructorOptions = teachers.map((teacher) => ({
    value: teacher.id,
    label: teacher.full_name || teacher.email,
  }));

  const toggleLeadInstructor = (instructorId) => {
    setLeadInstructorIds((prev) =>
      prev.includes(instructorId) ? prev.filter((id) => id !== instructorId) : [...prev, instructorId]
    );
  };

  const handleInstructorsChange = (nextIds) => {
    setSelectedInstructorIds(nextIds);
    setLeadInstructorIds((prev) => prev.filter((id) => nextIds.includes(id)));
  };

  const handleCreateCategory = async (name) => {
    try {
      const response = await createCategoryMutation.mutateAsync({ name });
      const category = response?.data;
      if (!category) throw new Error("Unable to create category.");
      setFieldErrors((prev) => ({ ...prev, category: null }));
      return { value: category.id, label: category.name };
    } catch (error) {
      const nameError = error?.data?.data?.name;
      throw new Error(
        Array.isArray(nameError) ? nameError[0] : getApiErrorMessage(error, "Unable to create category.")
      );
    }
  };

  const handleCreateTag = async (name) => {
    try {
      const response = await createTagMutation.mutateAsync({ name });
      const tag = response?.data;
      if (!tag) throw new Error("Unable to create tag.");
      return { value: tag.id, label: tag.name };
    } catch (error) {
      const nameError = error?.data?.data?.name;
      throw new Error(Array.isArray(nameError) ? nameError[0] : getApiErrorMessage(error, "Unable to create tag."));
    }
  };

  const handleSubmit = async (event) => {
    event.preventDefault();

    const title = form.title.trim();
    const code = form.code.trim().toUpperCase();
    const durationMinutes = Number(form.duration_minutes);
    const amount = Number(form.amount);

    const errors = {};
    if (!title) errors.title = "Title is required.";
    if (title.length > 255) errors.title = "Title must be at most 255 characters.";
    if (!code) errors.code = "Course code is required.";
    if (code.length > 50) errors.code = "Course code must be at most 50 characters.";
    if (!form.category) errors.category = "Category is required.";
    if (!Number.isFinite(durationMinutes) || durationMinutes < 0) {
      errors.duration_minutes = "Duration must be a positive number.";
    }
    if (!Number.isFinite(amount) || amount < 0) {
      errors.amount = "Amount must be a positive number.";
    }

    // Mirrors CourseWriteSerializer.validate so the form never offers a save
    // the server will refuse: a teacher-led course *is* its teacher video, but
    // a draft may be written before that video exists.
    const introVideoUrl = form.intro_video_url.trim();
    if (usesIntroVideo(form.delivery_mode)) {
      if (!isUploadingIntroVideo && isIframeEmbedCode(introVideoUrl)) {
        errors.intro_video_url =
          "Couldn't read a video link from that embed code. Please check it and try again.";
      } else if (
        form.delivery_mode === DELIVERY_MODES.TEACHER_LED &&
        form.status === "PUBLISHED" &&
        !hasIntroVideo
      ) {
        const key = isUploadingIntroVideo ? "intro_video_file" : "intro_video_url";
        errors[key] =
          "A teacher-led course needs its teacher video before it can be published. Upload the video or paste its link, or save the course as a draft.";
      }
    }

    if (Object.keys(errors).length > 0) {
      setFieldErrors(errors);
      return;
    }

    const formData = new FormData();
    formData.append("title", title);
    formData.append("code", code);
    if (form.description.trim()) formData.append("description", form.description.trim());
    if (thumbnailFile) formData.append("thumbnail", thumbnailFile);
    formData.append("category", form.category);
    formData.append("status", form.status);
    formData.append("difficulty", form.difficulty);
    formData.append("delivery_mode", form.delivery_mode);
    // Always sent (even empty) so changing the course type — or moving to an
    // upload — can clear it. The file is sent only when one was actually
    // picked: an empty upload box means "keep what is already there", never
    // "delete it", which is how the thumbnail field above behaves too.
    formData.append(
      "intro_video_url",
      usesIntroVideo(form.delivery_mode) && !isUploadingIntroVideo ? introVideoUrl : "",
    );
    if (usesIntroVideo(form.delivery_mode) && isUploadingIntroVideo && introVideoFile) {
      formData.append("intro_video_file", introVideoFile);
    }
    formData.append("duration_minutes", String(durationMinutes));
    formData.append("amount", String(amount));
    selectedTagIds.forEach((tagId) => formData.append("tags", tagId));
    // Always sent (even empty) so editing can clear the list.
    formData.append("learning_outcomes", JSON.stringify(cleanLearningOutcomes(learningOutcomes)));
    if (selectedInstructorIds.length) {
      formData.append(
        "instructors",
        JSON.stringify(
          selectedInstructorIds.map((instructorId) => ({
            instructor: instructorId,
            is_lead: leadInstructorIds.includes(instructorId),
          }))
        )
      );
    }

    setIsSubmitting(true);
    try {
      const response = isEditMode ? await updateCourse(course.id, formData) : await createCourse(formData);
      toastSuccess(response?.message || `Course ${isEditMode ? "updated" : "created"} successfully.`);
      // The detail this form was filled from is now out of date, and the
      // client holds it for `staleTime` (a minute) — so reopening the modal
      // inside that window would paint the course as it was *before* this
      // save. It is dropped rather than invalidated because the form's shape
      // is decided by the data (an uploaded video opens a different box than
      // a linked one), and a stale first paint would put the admin in the
      // wrong one and show a link they had just replaced.
      if (isEditMode) {
        queryClient.removeQueries({ queryKey: ["course", course.id] });
      }
      onSaved?.();
      handleClose();
    } catch (error) {
      const apiFieldErrors = error?.data?.data;
      if (apiFieldErrors && typeof apiFieldErrors === "object") {
        const mapped = {};
        Object.entries(apiFieldErrors).forEach(([key, value]) => {
          mapped[key] = Array.isArray(value) ? value[0] : String(value);
        });
        setFieldErrors(mapped);
      }
      toastError(getApiErrorMessage(error, `Unable to ${isEditMode ? "update" : "create"} course.`));
    } finally {
      setIsSubmitting(false);
    }
  };

  const isBusy = isSubmitting || isLoadingCourse;

  return (
    <Modal
      isOpen={isOpen}
      onClose={handleClose}
      icon={isEditMode ? Edit3 : BookPlus}
      title={isEditMode ? "Edit course" : "Add course"}
      subtitle={isEditMode ? "Update the course details." : "Create a new course."}
      maxWidth="max-w-2xl"
    >
      <form onSubmit={handleSubmit} className="space-y-4">
        <div>
          <label className={LABEL_CLASS}>Title</label>
          <input
            type="text"
            value={form.title}
            onChange={updateField("title")}
            disabled={isBusy}
            placeholder="Course title"
            className={FIELD_CLASS}
            autoComplete="off"
          />
          {fieldErrors.title && <p className={ERROR_CLASS}>{fieldErrors.title}</p>}
        </div>

        <div>
          <label className={LABEL_CLASS}>Course Code</label>
          <input
            type="text"
            value={form.code}
            onChange={updateField("code")}
            disabled={isBusy}
            placeholder="CS101"
            className={FIELD_CLASS}
            autoComplete="off"
          />
          {fieldErrors.code && <p className={ERROR_CLASS}>{fieldErrors.code}</p>}
        </div>

        <div>
          <label className={LABEL_CLASS}>Description</label>
          <textarea
            value={form.description}
            onChange={updateField("description")}
            disabled={isBusy}
            placeholder="Course description"
            rows={3}
            className={`${FIELD_CLASS} resize-none`}
          />
          {fieldErrors.description && <p className={ERROR_CLASS}>{fieldErrors.description}</p>}
        </div>

        <LearningOutcomesField tone="cobalt"
          values={learningOutcomes}
          onChange={(next) => {
            setLearningOutcomes(next);
            setFieldErrors((prev) => ({ ...prev, learning_outcomes: null }));
          }}
          disabled={isBusy}
          error={fieldErrors.learning_outcomes}
        />

        <div>
          <label className={LABEL_CLASS}>Thumbnail</label>
          {existingThumbnailUrl && !thumbnailFile && (
            <div className="mb-2 flex items-center gap-2">
              <img
                src={existingThumbnailUrl}
                alt="Current thumbnail"
                className="w-14 h-14 object-cover rounded-lg border border-cn-p-line"
              />
              <span className="text-[11px] text-cn-p-ink-2">Current thumbnail</span>
            </div>
          )}
          <input
            type="file"
            accept="image/*"
            onChange={(event) => setThumbnailFile(event.target.files?.[0] || null)}
            disabled={isBusy}
            className={`${FIELD_CLASS} file:mr-3 file:px-3 file:py-1.5 file:rounded-lg file:border-0 file:bg-cn-p-soft file:text-cn-p-soft-ink file:text-xs file:font-semibold`}
          />
          {fieldErrors.thumbnail && <p className={ERROR_CLASS}>{fieldErrors.thumbnail}</p>}
        </div>

        <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
          <div>
            <SearchableSelect tone="cobalt" size="lg"
              label="Category"
              placeholder="Select a category"
              searchPlaceholder="Search categories..."
              options={categoryOptions}
              value={form.category}
              onChange={(value) => {
                setForm((prev) => ({ ...prev, category: value }));
                setFieldErrors((prev) => ({ ...prev, category: null }));
              }}
              loading={isLoadingOptions}
              disabled={isBusy}
              emptyLabel="No categories found."
              onCreate={handleCreateCategory}
              createLabel="Add New Category"
            />
            {fieldErrors.category && <p className={ERROR_CLASS}>{fieldErrors.category}</p>}
          </div>

          <div>
            <MultiSelect tone="cobalt" size="lg"
              label="Tags"
              placeholder="Select tags"
              searchPlaceholder="Search tags..."
              options={tagOptions}
              values={selectedTagIds}
              onChange={setSelectedTagIds}
              loading={isLoadingOptions}
              disabled={isBusy}
              emptyLabel="No tags found."
              onCreate={handleCreateTag}
              createLabel="Add New Tag"
            />
            {fieldErrors.tags && <p className={ERROR_CLASS}>{fieldErrors.tags}</p>}
          </div>
        </div>

        <div>
          <label className={LABEL_CLASS}>Course type</label>
          <select
            value={form.delivery_mode}
            onChange={handleDeliveryModeChange}
            disabled={isBusy}
            className={`${FIELD_CLASS} cn-p-select`}
          >
            {DELIVERY_MODE_OPTIONS.map((option) => (
              <option key={option.value} value={option.value}>
                {option.label}
              </option>
            ))}
          </select>
          <p className="mt-1.5 text-[11px] text-cn-p-ink-2">
            {deliveryModeDescription(form.delivery_mode)}
          </p>
          {fieldErrors.delivery_mode && (
            <p className={ERROR_CLASS}>{fieldErrors.delivery_mode}</p>
          )}
        </div>

        {introVideo && (
          <div>
            <label className={LABEL_CLASS}>{introVideo.label}</label>

            <div className="mb-2.5 flex gap-2">
              {INTRO_VIDEO_SOURCES.map((source) => (
                <button
                  key={source.value}
                  type="button"
                  onClick={() => handleIntroVideoSourceChange(source.value)}
                  disabled={isBusy}
                  className={`flex-1 cursor-pointer rounded-xl border px-3 py-2.5 text-xs font-semibold transition-all flex items-center justify-center gap-1.5 disabled:cursor-not-allowed disabled:opacity-60 ${
                    introVideoSource === source.value
                      ? "border-cn-p-accent bg-cn-p-accent text-white"
                      : "border-cn-p-line bg-cn-p-page text-cn-p-ink-2 hover:bg-cn-p-page"
                  }`}
                >
                  <source.icon className="h-3.5 w-3.5" />
                  {source.label}
                </button>
              ))}
            </div>

            {isUploadingIntroVideo ? (
              <>
                <input
                  type="file"
                  accept={INTRO_VIDEO_ACCEPT}
                  onChange={handleIntroVideoFileChange}
                  disabled={isBusy}
                  className={FIELD_CLASS}
                />
                {!introVideoFile && existingIntroVideoFileUrl && (
                  <p className="mt-2 text-[11px] text-cn-p-ink-2">
                    Current video:{" "}
                    <a
                      href={existingIntroVideoFileUrl}
                      target="_blank"
                      rel="noreferrer"
                      className="text-cn-p-accent underline"
                    >
                      view
                    </a>{" "}
                    — leave empty to keep it.
                  </p>
                )}
                {introVideoFile && (
                  <p className="mt-2 text-[11px] text-cn-p-ink-2">
                    Selected: {introVideoFile.name}
                  </p>
                )}
              </>
            ) : (
              <input
                type="text"
                value={form.intro_video_url}
                onChange={handleIntroVideoChange}
                disabled={isBusy}
                placeholder={introVideo.placeholder}
                className={FIELD_CLASS}
                autoComplete="off"
              />
            )}

            <p className="mt-1.5 text-[11px] text-cn-p-ink-2">{introVideo.help}</p>
            {introVideoError && <p className={ERROR_CLASS}>{introVideoError}</p>}
          </div>
        )}

        <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4 items-stretch">
          <div className="flex flex-col">
            <label className={LABEL_CLASS}>Status</label>
            <select
              value={form.status}
              onChange={updateField("status")}
              disabled={isBusy || isLoadingOptions}
              className={`${FIELD_CLASS} cn-p-select mt-auto`}
            >
              {statusOptions.length === 0 && <option value={form.status}>Loading...</option>}
              {statusOptions.map((option) => (
                <option key={option.value} value={option.value}>
                  {option.label}
                </option>
              ))}
            </select>
            {fieldErrors.status && <p className={ERROR_CLASS}>{fieldErrors.status}</p>}
          </div>

          <div className="flex flex-col">
            <label className={LABEL_CLASS}>Difficulty</label>
            <select
              value={form.difficulty}
              onChange={updateField("difficulty")}
              disabled={isBusy}
              className={`${FIELD_CLASS} cn-p-select mt-auto`}
            >
              {DIFFICULTY_OPTIONS.map((option) => (
                <option key={option.value} value={option.value}>
                  {option.label}
                </option>
              ))}
            </select>
          </div>

          <div className="flex flex-col">
            <label className={LABEL_CLASS}>Duration (min)</label>
            <input
              type="number"
              min="0"
              value={form.duration_minutes}
              onChange={updateField("duration_minutes")}
              disabled={isBusy}
              className={`${FIELD_CLASS} mt-auto`}
            />
            {fieldErrors.duration_minutes && <p className={ERROR_CLASS}>{fieldErrors.duration_minutes}</p>}
          </div>

          <div className="flex flex-col">
            <label className={LABEL_CLASS}>Amount ($)</label>
            <input
              type="text"
              inputMode="decimal"
              value={form.amount}
              onChange={handleAmountChange}
              onBlur={handleAmountBlur}
              disabled={isBusy}
              placeholder="0.00"
              className={`${FIELD_CLASS} mt-auto`}
            />
            {fieldErrors.amount && <p className={ERROR_CLASS}>{fieldErrors.amount}</p>}
          </div>
        </div>

        <div>
          <MultiSelect tone="cobalt" size="lg"
            label="Instructors"
            placeholder="Select instructors"
            searchPlaceholder="Search instructors..."
            options={instructorOptions}
            values={selectedInstructorIds}
            onChange={handleInstructorsChange}
            loading={isLoadingOptions}
            disabled={isBusy}
            emptyLabel="No teachers found."
          />
          {fieldErrors.instructors && <p className={ERROR_CLASS}>{fieldErrors.instructors}</p>}

          {selectedInstructorIds.length > 0 && (
            <ul className="mt-3 space-y-2">
              {selectedInstructorIds.map((instructorId) => {
                const instructor = teachers.find((teacher) => teacher.id === instructorId);
                if (!instructor) return null;
                return (
                  <li
                    key={instructorId}
                    className="flex items-center justify-between gap-3 p-2.5 rounded-lg border border-cn-p-line bg-cn-p-page text-sm"
                  >
                    <span className="font-semibold text-cn-p-ink">
                      {instructor.full_name || instructor.email}
                    </span>
                    <label className="flex items-center gap-1.5 text-[11px] text-cn-p-ink-2">
                      <input
                        type="checkbox"
                        checked={leadInstructorIds.includes(instructorId)}
                        onChange={() => toggleLeadInstructor(instructorId)}
                        disabled={isBusy}
                      />
                      Lead instructor
                    </label>
                  </li>
                );
              })}
            </ul>
          )}
        </div>

        <div className="flex flex-col-reverse sm:flex-row sm:justify-end gap-3 mt-6 pt-5 border-t border-cn-p-line">
          <button
            type="button"
            onClick={handleClose}
            disabled={isBusy}
            className="px-4 py-3 bg-transparent hover:bg-cn-p-page text-cn-p-ink text-sm font-semibold rounded-cn-p-sm transition-all flex items-center justify-center gap-2 border border-cn-p-line disabled:opacity-60 disabled:cursor-not-allowed cursor-pointer"
          >
            <X className="w-3.5 h-3.5" />
            Cancel
          </button>

          <button
            type="submit"
            disabled={isBusy}
            className="px-6 py-3 bg-cn-p-accent hover:bg-cn-p-accent-hover disabled:opacity-60 disabled:cursor-not-allowed text-white text-sm font-semibold rounded-cn-p-sm transition-all flex items-center justify-center gap-2 cursor-pointer"
          >
            {isSubmitting ? (
              <>
                <div className="w-3.5 h-3.5 border-2 border-white border-t-transparent rounded-full animate-spin" />
                {isEditMode ? "Updating..." : "Creating..."}
              </>
            ) : (
              <>
                <Check className="w-3.5 h-3.5" />
                {isEditMode ? "Update Course" : "Create Course"}
              </>
            )}
          </button>
        </div>
      </form>
    </Modal>
  );
}

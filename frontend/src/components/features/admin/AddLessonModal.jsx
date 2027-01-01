"use client";

import { useEffect, useState } from "react";
import dynamic from "next/dynamic";
import { useMutation, useQueryClient } from "@tanstack/react-query";
import {
  Check,
  FilePlus2,
  FileText,
  Image as ImageIcon,
  Link2,
  Upload,
  Video,
  X,
} from "lucide-react";
import Modal from "@/components/ui/Modal";
import { createLesson, updateLesson } from "@/services/lessonsService";
import { getApiErrorMessage } from "@/lib/apiErrors";
import { toastError, toastSuccess } from "@/lib/toast";
import { isRichTextEmpty } from "@/lib/richText";
import {
  getVideoEmbedUrl,
  isIframeEmbedCode,
  normalizePastedVideoInput,
} from "@/lib/videoEmbed";
import { getOrdinalLabel, buildOrdinalOrderOptions } from "@/lib/ordinal";

// TipTap's useEditor touches `document` at mount, so it can only run client-side
// (same reasoning already used for react-pdf/mammoth in DocumentLessonViewer.jsx).
const RichTextEditor = dynamic(() => import("@/components/ui/RichTextEditor"), {
  ssr: false,
  loading: () => (
    <div className="h-40 rounded-xl border border-cn-p-line bg-cn-p-page animate-pulse" />
  ),
});

const CONTENT_TYPES = [
  { value: "VIDEO", label: "Video" },
  { value: "PDF", label: "PDF" },
  { value: "DOCUMENT", label: "Document" },
  { value: "IMAGE", label: "Image" },
  { value: "TEXT", label: "Text" },
];

const FILE_ACCEPT = {
  VIDEO: ".mp4,.mov,.webm,.mkv,.avi",
  PDF: ".pdf",
  DOCUMENT: ".doc,.docx",
  IMAGE: ".jpg,.jpeg,.png,.webp",
};

const FILE_LABEL = {
  VIDEO: "Video File",
  PDF: "PDF File",
  DOCUMENT: "Document File",
  IMAGE: "Image File",
};

const FILE_ICON = {
  VIDEO: Video,
  PDF: FileText,
  DOCUMENT: FileText,
  IMAGE: ImageIcon,
  TEXT: FileText,
};

const VIDEO_SOURCE_MODES = [
  { value: "UPLOAD", label: "Upload video", icon: Upload },
  { value: "LINK", label: "Paste link", icon: Link2 },
];

const INITIAL_FORM = {
  module: "",
  title: "",
  description: "",
  content_type: "VIDEO",
  video_url: "",
  content_data: "",
  content_format: "HTML",
  duration_minutes: "",
  order: "1",
};

const FIELD_CLASS =
  "w-full px-3 py-3 bg-cn-p-card border border-cn-p-line-2 focus:border-cn-p-accent focus:outline-none rounded-cn-p-sm text-sm text-cn-p-ink placeholder:text-cn-p-muted transition disabled:opacity-60";

const LABEL_CLASS =
  "block mb-1.5 text-[13px] font-semibold text-cn-p-ink";

const ERROR_CLASS = "text-[11px] text-cn-p-bad mt-1";

function formatFileSize(bytes) {
  if (!bytes) return "0 KB";
  const units = ["B", "KB", "MB", "GB"];
  let value = bytes;
  let unitIndex = 0;
  while (value >= 1024 && unitIndex < units.length - 1) {
    value /= 1024;
    unitIndex += 1;
  }
  return `${value.toFixed(1)} ${units[unitIndex]}`;
}

function getFileExtension(name) {
  const parts = name.split(".");
  return parts.length > 1 ? parts.pop().toUpperCase() : "FILE";
}

function FilePreviewCard({ file, icon: Icon }) {
  return (
    <div className="mt-3 flex items-center gap-3 p-3 rounded-xl border border-cn-p-line bg-cn-p-page">
      <div className="w-10 h-10 rounded-lg bg-cn-p-soft text-cn-p-soft-ink flex items-center justify-center shrink-0">
        <Icon className="w-5 h-5" />
      </div>
      <div className="min-w-0 flex-1">
        <p className="text-sm font-semibold text-cn-p-ink truncate">
          {file.name}
        </p>
        <p className="text-[11px] text-cn-p-ink-2 mt-0.5">
          {getFileExtension(file.name)} · {formatFileSize(file.size)}
        </p>
      </div>
    </div>
  );
}

export default function AddLessonModal({
  isOpen,
  onClose,
  modules = [],
  defaultModuleId,
  lesson,
  onSaved,
}) {
  const isEditMode = Boolean(lesson);
  const queryClient = useQueryClient();

  const [form, setForm] = useState(INITIAL_FORM);
  const [videoSourceMode, setVideoSourceMode] = useState("UPLOAD");
  const [file, setFile] = useState(null);
  const [existingFileUrl, setExistingFileUrl] = useState(null);
  const [fieldErrors, setFieldErrors] = useState({});

  const createLessonMutation = useMutation({
    mutationFn: (formData) => createLesson(formData),
    onSuccess: (_data, formData) => {
      const moduleId = Number(formData.get("module"));
      queryClient.invalidateQueries({ queryKey: ["lessons", moduleId] });
    },
  });

  const updateLessonMutation = useMutation({
    mutationFn: ({ id, formData }) => updateLesson(id, formData),
    onSuccess: (_data, { formData }) => {
      const moduleId = Number(formData.get("module"));
      queryClient.invalidateQueries({ queryKey: ["lessons", moduleId] });
    },
  });

  const isSubmitting =
    createLessonMutation.isPending || updateLessonMutation.isPending;

  useEffect(() => {
    if (!isOpen) return;
    if (lesson) {
      setForm({
        module: String(lesson.module?.id ?? lesson.module ?? ""),
        title: lesson.title || "",
        description: lesson.description || "",
        content_type: lesson.content_type || "VIDEO",
        video_url: lesson.video_url || "",
        content_data: lesson.content_data || "",
        // A lesson that already carries written content keeps the format it
        // was authored in — a Markdown lesson never silently becomes rich
        // text. One with none yet opens the rich text editor, which is what a
        // new lesson gets, so adding notes to an existing video is the same
        // job as writing them on a new one.
        content_format: lesson.content_data
          ? lesson.content_format || "MARKDOWN"
          : "HTML",
        duration_minutes:
          lesson.duration_minutes != null
            ? String(lesson.duration_minutes)
            : "",
        order: String(lesson.order ?? 1),
      });
      setVideoSourceMode(lesson.video_url ? "LINK" : "UPLOAD");
      setExistingFileUrl(lesson.file || null);
    } else {
      setForm({
        ...INITIAL_FORM,
        module: defaultModuleId
          ? String(defaultModuleId)
          : String(modules[0]?.id || ""),
        order: "1",
      });
      setVideoSourceMode("UPLOAD");
      setExistingFileUrl(null);
    }
    setFile(null);
    setFieldErrors({});
  }, [isOpen, defaultModuleId, lesson, modules]);

  const handleClose = () => {
    if (isSubmitting) return;
    onClose();
  };

  const updateField = (field) => (event) => {
    setForm((prev) => ({ ...prev, [field]: event.target.value }));
    setFieldErrors((prev) => ({ ...prev, [field]: null }));
  };

  const handleModuleChange = (event) => {
    // Switching modules resets the position back to 1st — the previous
    // position may not even exist as a valid slot in the newly picked module.
    setForm((prev) => ({ ...prev, module: event.target.value, order: "1" }));
    setFieldErrors((prev) => ({ ...prev, module: null, order: null }));
  };

  const handleContentTypeChange = (value) => {
    // Both TEXT and VIDEO lessons carry written content — the body of one and
    // the notes under the other — so switching *back* to the type a lesson was
    // authored as restores what was written, while switching to any other type
    // clears it rather than carrying prose into a lesson that cannot show it.
    const isOriginalType = isEditMode && lesson?.content_type === value;
    const keepsWrittenContent = value === "TEXT" || value === "VIDEO";
    const restoredContent =
      keepsWrittenContent && isOriginalType ? lesson.content_data || "" : "";
    setForm((prev) => ({
      ...prev,
      content_type: value,
      video_url: "",
      content_data: restoredContent,
      // Restored content keeps whatever format it was authored in (a legacy
      // Markdown lesson never silently becomes rich text); anything else
      // defaults to the rich text editor.
      content_format: keepsWrittenContent
        ? restoredContent
          ? lesson?.content_format || "MARKDOWN"
          : "HTML"
        : prev.content_format,
      duration_minutes: "",
    }));
    setVideoSourceMode("UPLOAD");
    setFile(null);
    setExistingFileUrl(null);
    setFieldErrors({});
  };

  const handleVideoSourceModeChange = (mode) => {
    setVideoSourceMode(mode);
    setForm((prev) => ({ ...prev, video_url: "" }));
    setFile(null);
    setExistingFileUrl(null);
    setFieldErrors({});
  };

  const handleFileChange = (event) => {
    setFile(event.target.files?.[0] || null);
    setFieldErrors((prev) => ({ ...prev, file: null }));
  };

  const handleVideoUrlChange = (event) => {
    const value = normalizePastedVideoInput(event.target.value);
    setForm((prev) => ({ ...prev, video_url: value }));
    setFieldErrors((prev) => ({ ...prev, video_url: null }));
  };

  const validate = () => {
    const errors = {};
    const title = form.title.trim();
    const hasExistingFile = Boolean(existingFileUrl);

    if (!form.module) errors.module = "Module is required.";
    if (!title) errors.title = "Title is required.";
    if (title.length > 255)
      errors.title = "Title must be at most 255 characters.";

    const order = Number(form.order);
    if (!Number.isFinite(order) || order < 1 || !Number.isInteger(order)) {
      errors.order = "Order must be 1, 2, 3... only.";
    }

    if (form.content_type === "VIDEO") {
      if (videoSourceMode === "LINK") {
        const trimmedUrl = form.video_url.trim();
        if (!trimmedUrl) {
          errors.video_url = "Video URL is required.";
        } else if (isIframeEmbedCode(trimmedUrl)) {
          errors.video_url =
            "Couldn't read a video link from that embed code. Please check it and try again.";
        }
      } else if (!file && !hasExistingFile) {
        errors.file = "Please select a video file to upload.";
      }
    } else if (form.content_type === "TEXT") {
      const hasContent =
        form.content_format === "HTML"
          ? !isRichTextEmpty(form.content_data)
          : Boolean(form.content_data.trim());
      if (!hasContent) {
        errors.content_data = "Content is required for text lessons.";
      }
      if (form.duration_minutes) {
        const duration = Number(form.duration_minutes);
        if (!Number.isFinite(duration) || duration <= 0) {
          errors.duration_minutes = "Duration must be greater than zero.";
        }
      }
    } else {
      if (!file && !hasExistingFile)
        errors.file = "File is required for this lesson type.";
      const duration = Number(form.duration_minutes);
      if (
        !form.duration_minutes ||
        !Number.isFinite(duration) ||
        duration <= 0
      ) {
        errors.duration_minutes = "Duration must be greater than zero.";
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

    const formData = new FormData();
    formData.append("module", form.module);
    formData.append("title", form.title.trim());
    formData.append("description", form.description.trim());
    formData.append("content_type", form.content_type);
    formData.append("order", form.order);

    if (form.content_type === "VIDEO") {
      if (videoSourceMode === "LINK") {
        formData.append("video_url", form.video_url.trim());
      } else if (file) {
        formData.append("file", file);
      }
      // The written half of the lesson. Always sent, so clearing the notes
      // clears them on the server too; the server reads an editor's empty
      // `<p></p>` as nothing (`lessons.serializers.clean_written_content`).
      formData.append("content_format", form.content_format);
      formData.append(
        "content_data",
        form.content_format === "HTML" ? form.content_data : form.content_data.trim(),
      );
    } else if (form.content_type === "TEXT") {
      formData.append("content_format", form.content_format);
      formData.append(
        "content_data",
        form.content_format === "HTML" ? form.content_data : form.content_data.trim()
      );
      if (form.duration_minutes) {
        formData.append("duration_minutes", form.duration_minutes);
      }
    } else {
      if (file) {
        formData.append("file", file);
      }
      formData.append("duration_minutes", form.duration_minutes);
    }

    try {
      const response = isEditMode
        ? await updateLessonMutation.mutateAsync({ id: lesson.id, formData })
        : await createLessonMutation.mutateAsync(formData);
      toastSuccess(
        response?.message ||
          `Lesson ${isEditMode ? "updated" : "created"} successfully.`,
      );
      onSaved?.(response?.data);
      onClose();
    } catch (error) {
      const apiFieldErrors = error?.data?.data;
      if (apiFieldErrors && typeof apiFieldErrors === "object") {
        const mapped = {};
        Object.entries(apiFieldErrors).forEach(([key, value]) => {
          mapped[key] = Array.isArray(value) ? value[0] : String(value);
        });
        setFieldErrors(mapped);
      }
      toastError(
        getApiErrorMessage(
          error,
          `Unable to ${isEditMode ? "update" : "create"} lesson.`,
        ),
      );
    }
  };

  const isVideo = form.content_type === "VIDEO";
  const isText = form.content_type === "TEXT";
  const requiresDuration = !isVideo && !isText;
  const trimmedVideoUrl = form.video_url.trim();
  const videoEmbedUrl = trimmedVideoUrl ? getVideoEmbedUrl(trimmedVideoUrl) : null;
  const selectedModule = modules.find((module) => String(module.id) === form.module);
  const existingLessonsCount = selectedModule?.lessons_count ?? 0;
  // If we're editing a lesson that already belongs to the selected module, it's
  // already counted in lessons_count, so the valid positions are 1..count.
  // Otherwise (new lesson, or moving an existing one to a different module) the
  // lesson doesn't occupy a slot yet, so it can also go one past the end.
  const isEditingWithinSameModule =
    isEditMode && String(lesson?.module?.id ?? lesson?.module ?? "") === form.module;
  const requiredMaxOrder = isEditingWithinSameModule
    ? Math.max(existingLessonsCount, 1)
    : existingLessonsCount + 1;
  const orderOptions = buildOrdinalOrderOptions(requiredMaxOrder);

  return (
    <Modal
      isOpen={isOpen}
      onClose={handleClose}
      icon={Video}
      title={isEditMode ? "Edit lesson" : "Add lesson"}
      subtitle={
        isEditMode ? lesson?.title : "Create a new lesson for this course"
      }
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
          <label className={LABEL_CLASS}>Lesson Title</label>
          <input
            type="text"
            value={form.title}
            onChange={updateField("title")}
            disabled={isSubmitting}
            placeholder="Lesson title"
            className={FIELD_CLASS}
            autoComplete="off"
          />
          {fieldErrors.title && (
            <p className={ERROR_CLASS}>{fieldErrors.title}</p>
          )}
        </div>

        <div>
          <label className={LABEL_CLASS}>Description</label>
          <textarea
            value={form.description}
            onChange={updateField("description")}
            disabled={isSubmitting}
            placeholder="Lesson description"
            rows={3}
            className={`${FIELD_CLASS} resize-none`}
          />
          {fieldErrors.description && (
            <p className={ERROR_CLASS}>{fieldErrors.description}</p>
          )}
        </div>

        <div>
          <label className={LABEL_CLASS}>Content Type</label>
          <div className="grid grid-cols-2 sm:grid-cols-4 gap-2">
            {CONTENT_TYPES.map((option) => {
              const Icon = FILE_ICON[option.value] || FileText;
              const isActive = form.content_type === option.value;
              return (
                <button
                  key={option.value}
                  type="button"
                  onClick={() => handleContentTypeChange(option.value)}
                  disabled={isSubmitting}
                  className={`px-3 py-2.5 rounded-xl text-xs font-semibold transition-all flex items-center justify-center gap-1.5 border disabled:opacity-60 disabled:cursor-not-allowed cursor-pointer ${ isActive ? "bg-cn-p-accent text-white border-cn-p-accent" : "bg-cn-p-page text-cn-p-ink-2 border-cn-p-line hover:bg-cn-p-page" }`}
                >
                  <Icon className="w-3.5 h-3.5" />
                  {option.label}
                </button>
              );
            })}
          </div>
        </div>

        {isVideo && (
          <div>
            <label className={LABEL_CLASS}>Video Source</label>
            <div className="flex gap-2">
              {VIDEO_SOURCE_MODES.map((mode) => (
                <button
                  key={mode.value}
                  type="button"
                  onClick={() => handleVideoSourceModeChange(mode.value)}
                  disabled={isSubmitting}
                  className={`flex-1 px-3 py-2.5 rounded-xl text-xs font-semibold transition-all flex items-center justify-center gap-1.5 border disabled:opacity-60 disabled:cursor-not-allowed cursor-pointer ${ videoSourceMode === mode.value ? "bg-cn-p-accent text-white border-cn-p-accent" : "bg-cn-p-page text-cn-p-ink-2 border-cn-p-line hover:bg-cn-p-page" }`}
                >
                  <mode.icon className="w-3.5 h-3.5" />
                  {mode.label}
                </button>
              ))}
            </div>
          </div>
        )}

        {isVideo && videoSourceMode === "LINK" && (
          <div>
            <label className={LABEL_CLASS}>Video URL</label>
            <input
              type="text"
              value={form.video_url}
              onChange={handleVideoUrlChange}
              disabled={isSubmitting}
              placeholder="Paste a YouTube/Vimeo link or an <iframe> embed code"
              className={FIELD_CLASS}
              autoComplete="off"
            />
            <p className="mt-1.5 text-[11px] text-cn-p-ink-2">
              Paste a video link, or the full &lt;iframe&gt; embed code — we&apos;ll extract the link automatically.
            </p>
            {fieldErrors.video_url && (
              <p className={ERROR_CLASS}>{fieldErrors.video_url}</p>
            )}

            {trimmedVideoUrl && !isIframeEmbedCode(trimmedVideoUrl) && (
              <div className="mt-3 rounded-xl overflow-hidden border border-cn-p-line bg-cn-p-ink aspect-video">
                {videoEmbedUrl ? (
                  <iframe
                    src={videoEmbedUrl}
                    title="Video preview"
                    className="w-full h-full"
                    allow="accelerometer; autoplay; clipboard-write; encrypted-media; gyroscope; picture-in-picture"
                    allowFullScreen
                  />
                ) : (
                  <video src={trimmedVideoUrl} controls className="w-full h-full" />
                )}
              </div>
            )}
          </div>
        )}

        {isVideo && videoSourceMode === "UPLOAD" && (
          <div>
            <label className={LABEL_CLASS}>{FILE_LABEL.VIDEO}</label>
            <input
              type="file"
              accept={FILE_ACCEPT.VIDEO}
              onChange={handleFileChange}
              disabled={isSubmitting}
              className={FIELD_CLASS}
            />
            {fieldErrors.file && (
              <p className={ERROR_CLASS}>{fieldErrors.file}</p>
            )}

            {!file && existingFileUrl && (
              <p className="text-[11px] text-cn-p-ink-2 mt-2">
                Current file:{" "}
                <a
                  href={existingFileUrl}
                  target="_blank"
                  rel="noreferrer"
                  className="text-cn-p-accent underline"
                >
                  view
                </a>{" "}
                — leave empty to keep it.
              </p>
            )}

            {file && <FilePreviewCard file={file} icon={Video} />}
          </div>
        )}

        {/* The written content. On a TEXT lesson it is the lesson; on a VIDEO
            lesson it is what the student reads under the player — notes, a
            transcript or a worked example — and is optional. */}
        {(isText || isVideo) && (
          <div>
            <label className={LABEL_CLASS}>
              {isVideo ? "Lesson Notes (optional)" : "Lesson Content"}
            </label>
            {isVideo && (
              <p className="mb-1.5 text-[11px] text-cn-p-ink-2">
                Shown under the video, so students can read the lesson as well as
                watch it.
              </p>
            )}
            {form.content_format === "HTML" ? (
              <RichTextEditor
                value={form.content_data}
                onChange={(html) => {
                  setForm((prev) => ({ ...prev, content_data: html }));
                  setFieldErrors((prev) => ({ ...prev, content_data: null }));
                }}
                disabled={isSubmitting}
              />
            ) : (
              <>
                <textarea
                  value={form.content_data}
                  onChange={updateField("content_data")}
                  disabled={isSubmitting}
                  placeholder={
                    isVideo
                      ? "Write the notes that go under the video in markdown..."
                      : "Write the lesson content in markdown..."
                  }
                  rows={8}
                  className={`${FIELD_CLASS} resize-none`}
                />
                <p className="mt-1.5 text-[11px] text-cn-p-ink-2">
                  This content was authored in plain Markdown — edits stay in Markdown.
                </p>
              </>
            )}
            {fieldErrors.content_data && (
              <p className={ERROR_CLASS}>{fieldErrors.content_data}</p>
            )}
          </div>
        )}

        {isText && (
          <div className="w-48">
            <label className={LABEL_CLASS}>Duration (minutes, optional)</label>
            <input
              type="number"
              min="1"
              value={form.duration_minutes}
              onChange={updateField("duration_minutes")}
              disabled={isSubmitting}
              placeholder="Estimate"
              className={FIELD_CLASS}
            />
            {fieldErrors.duration_minutes && (
              <p className={ERROR_CLASS}>{fieldErrors.duration_minutes}</p>
            )}
          </div>
        )}

        {requiresDuration && (
          <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
            <div>
              <label className={LABEL_CLASS}>
                {FILE_LABEL[form.content_type]}
              </label>
              <input
                type="file"
                accept={FILE_ACCEPT[form.content_type]}
                onChange={handleFileChange}
                disabled={isSubmitting}
                className={FIELD_CLASS}
              />
              {fieldErrors.file && (
                <p className={ERROR_CLASS}>{fieldErrors.file}</p>
              )}

              {!file && existingFileUrl && (
                <p className="text-[11px] text-cn-p-ink-2 mt-2">
                  Current file:{" "}
                  <a
                    href={existingFileUrl}
                    target="_blank"
                    rel="noreferrer"
                    className="text-cn-p-accent underline"
                  >
                    view
                  </a>{" "}
                  — leave empty to keep it.
                </p>
              )}
            </div>
            <div>
              <label className={LABEL_CLASS}>Duration (minutes)</label>
              <input
                type="number"
                min="1"
                value={form.duration_minutes}
                onChange={updateField("duration_minutes")}
                disabled={isSubmitting}
                placeholder="e.g. 15"
                className={FIELD_CLASS}
              />
              {fieldErrors.duration_minutes && (
                <p className={ERROR_CLASS}>{fieldErrors.duration_minutes}</p>
              )}
            </div>
          </div>
        )}

        {requiresDuration && file && (
          <FilePreviewCard
            file={file}
            icon={FILE_ICON[form.content_type] || FileText}
          />
        )}

        <div className="w-40">
          <label className={LABEL_CLASS}>Class Order</label>
          <select
            value={form.order}
            onChange={updateField("order")}
            disabled={isSubmitting || !form.module}
            className={`${FIELD_CLASS} cn-p-select`}
          >
            {orderOptions.map((position) => (
              <option key={position} value={position}>
                {getOrdinalLabel(position)}
              </option>
            ))}
          </select>
          <p className="mt-1.5 text-[11px] text-cn-p-ink-2">
            {form.module
              ? `This module currently has ${existingLessonsCount} lesson${existingLessonsCount === 1 ? "" : "s"}.`
              : "Select a module to choose a position."}
          </p>
          {fieldErrors.order && (
            <p className={ERROR_CLASS}>{fieldErrors.order}</p>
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
                {isEditMode ? "Save Changes" : "Create Lesson"}
              </>
            )}
          </button>
        </div>

        {modules.length === 0 && (
          <p className="text-[11px] text-cn-p-accent flex items-center gap-1.5">
            <FilePlus2 className="w-3 h-3" />
            Create a module first before adding a lesson.
          </p>
        )}
      </form>
    </Modal>
  );
}

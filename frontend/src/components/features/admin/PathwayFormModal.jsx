"use client";

import { useEffect, useState } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { Check, Edit3, Link2, Route, Upload, X } from "lucide-react";
import Modal from "@/components/ui/Modal";
import LearningOutcomesField, {
  cleanLearningOutcomes,
  MAX_LEARNING_OUTCOMES,
} from "@/components/features/courses/LearningOutcomesField";
import MultiSelect from "@/components/ui/MultiSelect";
import {
  createPathway,
  getPathwayAudiences,
  getPathwayById,
  updatePathway,
} from "@/services/pathwaysService";
import { getApiErrorMessage } from "@/lib/apiErrors";
import { isIframeEmbedCode, normalizePastedVideoInput } from "@/lib/videoEmbed";
import { toastError, toastSuccess } from "@/lib/toast";

// The two ways a pathway's one introduction can arrive, the pair the course
// form offers (`admin/CreateCourseModal`). Built here rather than shared for
// the same reason the teacher form builds its own: these are separate trees.
const INTRO_VIDEO_SOURCES = [
  { value: "LINK", label: "Paste link", icon: Link2 },
  { value: "UPLOAD", label: "Upload video", icon: Upload },
];

const INTRO_VIDEO_ACCEPT = ".mp4,.mov,.webm,.mkv,.avi";

const STATUS_OPTIONS = [
  { value: "DRAFT", label: "Draft" },
  { value: "PUBLISHED", label: "Published" },
  { value: "ARCHIVED", label: "Archived" },
];

const DIFFICULTY_OPTIONS = [
  { value: "BEGINNER", label: "Beginner" },
  { value: "INTERMEDIATE", label: "Intermediate" },
  { value: "ADVANCED", label: "Advanced" },
];

const INITIAL_FORM = {
  name: "",
  summary: "",
  description: "",
  purpose: "",
  intro_video_url: "",
  base_price: "0",
  status: "DRAFT",
  difficulty: "BEGINNER",
  duration_weeks: "0",
  audience_slugs: [],
  primary_audience_slug: "",
};

// The three bullet lists shown on the public pathway page, kept outside `form`
// because each is an array the LearningOutcomesField editor mutates in place.
const INITIAL_BULLETS = {
  learning_outcomes: [],
  who_is_for: [],
  prerequisites: [],
};

const FIELD_CLASS =
  "w-full px-3 py-3 bg-cn-p-card border border-cn-p-line-2 focus:border-cn-p-accent focus:outline-none rounded-cn-p-sm text-sm text-cn-p-ink placeholder:text-cn-p-muted transition disabled:opacity-60";

const LABEL_CLASS =
  "block mb-1.5 text-[13px] font-semibold text-cn-p-ink";

const ERROR_CLASS = "text-[11px] text-cn-p-bad mt-1";

function sanitizeAmountInput(rawValue) {
  const digitsAndDot = rawValue.replace(/[^0-9.]/g, "");
  const [integerPart, ...decimalParts] = digitsAndDot.split(".");
  if (decimalParts.length === 0) return integerPart;
  return `${integerPart}.${decimalParts.join("").slice(0, 2)}`;
}

// A labelled group of fields, so the form reads as three short steps rather
// than one long column of inputs.
function FormSection({ title, description, children }) {
  return (
    <section className="space-y-4">
      <div className="border-b border-cn-p-line pb-2.5">
        <h4 className="text-xs font-sans font-semibold text-cn-p-ink">
          {title}
        </h4>
        {description && <p className="mt-1 text-[11px] text-cn-p-ink-2">{description}</p>}
      </div>
      {children}
    </section>
  );
}

// Frames one bullet-list editor with its own heading, a used/limit counter and
// an explicit empty state — without it an unfilled list is just a lone
// "Add point" link, which reads as broken rather than optional.
function BulletCard({ title, description, count, error, children }) {
  return (
    <div
      className={`rounded-2xl border bg-cn-p-page p-4 transition-colors ${ error ? "border-cn-p-bad-bg" : "border-cn-p-line" }`}
    >
      <div className="mb-2.5 flex items-start justify-between gap-3">
        <div className="min-w-0">
          <p className="text-xs font-sans font-semibold text-cn-p-ink">
            {title}
          </p>
          <p className="mt-1 text-[11px] text-cn-p-ink-2">{description}</p>
        </div>
        <span className="shrink-0 rounded-full border border-cn-p-line bg-cn-p-card px-2 py-0.5 text-[10px] tabular-nums text-cn-p-ink-2">
          {count}/{MAX_LEARNING_OUTCOMES}
        </span>
      </div>

      {count === 0 && (
        <p className="mb-2.5 rounded-lg border border-dashed border-cn-p-line px-3 py-2.5 text-[11px] text-cn-p-ink-2">
          Nothing added yet — this section stays hidden on the public page.
        </p>
      )}

      {children}
    </div>
  );
}

export default function PathwayFormModal({ isOpen, onClose, onSaved, pathway }) {
  const isEditMode = Boolean(pathway);
  const queryClient = useQueryClient();

  const [form, setForm] = useState(INITIAL_FORM);
  const [bullets, setBullets] = useState(INITIAL_BULLETS);
  const [fieldErrors, setFieldErrors] = useState({});
  const [introVideoSource, setIntroVideoSource] = useState("LINK");
  const [introVideoFile, setIntroVideoFile] = useState(null);
  const [existingIntroVideoFileUrl, setExistingIntroVideoFileUrl] = useState(null);
  // The audience cards a pathway can be filed under. Fixed server-side, so it
  // is cached for the session rather than refetched per modal open.
  const audienceQuery = useQuery({
    queryKey: ["pathway-audiences"],
    queryFn: async () => (await getPathwayAudiences()).data || [],
    enabled: isOpen,
    staleTime: 10 * 60 * 1000,
  });

  const audienceOptions = (audienceQuery.data || []).map((audience) => ({
    value: audience.slug,
    label: audience.name,
  }));

  // Changing which audiences a pathway serves changes what every audience page
  // lists, so those caches go stale with it.
  const invalidateAudiencePages = () => {
    queryClient.invalidateQueries({ queryKey: ["audience-pathways"] });
    queryClient.invalidateQueries({ queryKey: ["audience-courses"] });
    queryClient.invalidateQueries({ queryKey: ["public-pathways"] });
  };

  const pathwayDetailQuery = useQuery({
    queryKey: ["pathway", pathway?.id],
    queryFn: async () => {
      const response = await getPathwayById(pathway.id);
      return response?.data || null;
    },
    enabled: isOpen && Boolean(pathway?.id),
  });

  const createPathwayMutation = useMutation({
    mutationFn: (payload) => createPathway(payload),
    onSuccess: () => {
      invalidateAudiencePages();
      queryClient.invalidateQueries({ queryKey: ["pathways"] });
    },
  });

  const updatePathwayMutation = useMutation({
    mutationFn: ({ id, payload }) => updatePathway(id, payload),
    onSuccess: () => {
      invalidateAudiencePages();
      queryClient.invalidateQueries({ queryKey: ["pathways"] });
      queryClient.invalidateQueries({ queryKey: ["pathway", pathway?.id] });
    },
  });

  const isSubmitting = createPathwayMutation.isPending || updatePathwayMutation.isPending;
  const isLoadingPathway = isEditMode && pathwayDetailQuery.isLoading;
  const isBusy = isSubmitting || isLoadingPathway || (isEditMode && pathwayDetailQuery.isError);

  useEffect(() => {
    if (!isOpen) return;
    setForm(INITIAL_FORM);
    setBullets(INITIAL_BULLETS);
    setFieldErrors({});
    setIntroVideoSource("LINK");
    setIntroVideoFile(null);
    setExistingIntroVideoFileUrl(null);
  }, [isOpen]);

  useEffect(() => {
    const detail = pathwayDetailQuery.data;
    if (!isOpen || !isEditMode || !detail) return;

    setForm({
      name: detail.name || "",
      summary: detail.summary || "",
      description: detail.description || "",
      purpose: detail.purpose || "",
      base_price: String(detail.base_price ?? 0),
      status: detail.status || "DRAFT",
      difficulty: detail.difficulty || "BEGINNER",
      duration_weeks: String(detail.duration_weeks ?? 0),
      intro_video_url: detail.intro_video_url || "",
      audience_slugs: (detail.audiences || []).map((audience) => audience.slug),
      primary_audience_slug: detail.primary_audience?.slug || "",
    });
    setBullets({
      learning_outcomes: detail.learning_outcomes || [],
      who_is_for: detail.who_is_for || [],
      prerequisites: detail.prerequisites || [],
    });
    setExistingIntroVideoFileUrl(detail.intro_video_file || null);
    setIntroVideoFile(null);
    // Open on the half this pathway actually carries, so an uploaded video
    // isn't hidden behind the link tab it was never saved in.
    setIntroVideoSource(detail.intro_video_file ? "UPLOAD" : "LINK");
  }, [isOpen, isEditMode, pathwayDetailQuery.data]);

  useEffect(() => {
    if (!isOpen || !pathwayDetailQuery.isError) return;
    toastError(getApiErrorMessage(pathwayDetailQuery.error, "Unable to load pathway details."));
  }, [isOpen, pathwayDetailQuery.isError, pathwayDetailQuery.error]);

  const handleClose = () => {
    if (isSubmitting) return;
    onClose();
  };

  const updateField = (field) => (event) => {
    setForm((prev) => ({ ...prev, [field]: event.target.value }));
    setFieldErrors((prev) => ({ ...prev, [field]: null }));
  };

  const updateBullets = (field) => (next) => {
    setBullets((prev) => ({ ...prev, [field]: next }));
    setFieldErrors((prev) => ({ ...prev, [field]: null }));
  };

  const handleDurationChange = (event) => {
    setForm((prev) => ({
      ...prev,
      duration_weeks: event.target.value.replace(/[^0-9]/g, ""),
    }));
    setFieldErrors((prev) => ({ ...prev, duration_weeks: null }));
  };

  const handleAmountChange = (event) => {
    setForm((prev) => ({ ...prev, base_price: sanitizeAmountInput(event.target.value) }));
    setFieldErrors((prev) => ({ ...prev, base_price: null }));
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
  // course form does.
  const handleIntroVideoChange = (event) => {
    const value = normalizePastedVideoInput(event.target.value);
    setForm((prev) => ({ ...prev, intro_video_url: value }));
    setFieldErrors((prev) => ({ ...prev, intro_video_url: null }));
  };

  const isUploadingIntroVideo = introVideoSource === "UPLOAD";
  // The server reports both halves of one decision under either key, so the
  // message is shown against whichever box the admin is actually using.
  const introVideoError = fieldErrors.intro_video_url || fieldErrors.intro_video_file;

  const handleSubmit = async (event) => {
    event.preventDefault();
    if (isBusy) return;

    const name = form.name.trim();
    const summary = form.summary.trim();
    const basePrice = Number(form.base_price);

    const durationWeeks = Number(form.duration_weeks || 0);

    const errors = {};
    if (!name) errors.name = "Name is required.";
    if (!summary) errors.summary = "Summary is required.";
    if (!Number.isFinite(basePrice) || basePrice < 0) {
      errors.base_price = "Base price must be a positive number.";
    }
    if (!Number.isInteger(durationWeeks) || durationWeeks < 0) {
      errors.duration_weeks = "Duration must be a whole number of weeks.";
    }

    // Mirrors PathwayWriteSerializer: a pasted embed we couldn't read a URL
    // out of is the admin's typo, not a link, so it is caught here rather than
    // saved as a string that will never play.
    const introVideoUrl = form.intro_video_url.trim();
    if (!isUploadingIntroVideo && isIframeEmbedCode(introVideoUrl)) {
      errors.intro_video_url =
        "Couldn't read a video link from that embed code. Please check it and try again.";
    }

    if (Object.keys(errors).length > 0) {
      setFieldErrors(errors);
      return;
    }

    // Multipart rather than JSON, because the introduction may be an uploaded
    // file. It is the only body shape this form uses — one path, so the two
    // cannot drift — and `PathwayWriteSerializer.to_internal_value` already
    // reads the bullet lists back out of their JSON strings.
    const payload = new FormData();
    payload.append("name", name);
    payload.append("summary", summary);
    payload.append("description", form.description.trim());
    payload.append("purpose", form.purpose.trim());
    payload.append("base_price", String(basePrice));
    payload.append("status", form.status);
    payload.append("difficulty", form.difficulty);
    payload.append("duration_weeks", String(durationWeeks));
    payload.append(
      "learning_outcomes",
      JSON.stringify(cleanLearningOutcomes(bullets.learning_outcomes)),
    );
    payload.append("who_is_for", JSON.stringify(cleanLearningOutcomes(bullets.who_is_for)));
    payload.append("prerequisites", JSON.stringify(cleanLearningOutcomes(bullets.prerequisites)));

    // Always sent (even empty) so switching to an upload — or clearing the
    // box — can clear it. The file is sent only when one was actually picked:
    // an empty upload box means "keep what is already there", never "delete
    // it", which is how the course form's video behaves too.
    payload.append("intro_video_url", isUploadingIntroVideo ? "" : introVideoUrl);
    if (isUploadingIntroVideo && introVideoFile) {
      payload.append("intro_video_file", introVideoFile);
    }

    // Only sent once the picker has actually loaded. If the audience list
    // failed to load, the field was never editable, and omitting it leaves the
    // pathway's existing audiences untouched instead of clearing them. A
    // multipart body cannot carry an empty list, so "none" is sent as a single
    // empty value the serializer filters back out — without it, removing the
    // last audience would silently do nothing.
    if (audienceQuery.isSuccess) {
      if (form.audience_slugs.length === 0) {
        payload.append("audience_slugs", "");
      } else {
        form.audience_slugs.forEach((slug) => payload.append("audience_slugs", slug));
      }
      // Sent on the same condition and for the same reason: an empty value is
      // "written for no card in particular", which the serializer reads as
      // null, while omitting the key leaves the existing lead alone.
      payload.append("primary_audience_slug", form.primary_audience_slug);
    }

    try {
      const response = isEditMode
        ? await updatePathwayMutation.mutateAsync({ id: pathway.id, payload })
        : await createPathwayMutation.mutateAsync(payload);
      toastSuccess(response?.message || `Pathway ${isEditMode ? "updated" : "created"} successfully.`);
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
      toastError(getApiErrorMessage(error, `Unable to ${isEditMode ? "update" : "create"} pathway.`));
    }
  };

  return (
    <Modal
      isOpen={isOpen}
      onClose={handleClose}
      icon={isEditMode ? Edit3 : Route}
      title={isEditMode ? "Edit pathway" : "Add pathway"}
      subtitle={
        isEditMode
          ? "Update this pathway and what its public page shows."
          : "Name it, price it, then fill in the public page."
      }
      maxWidth="max-w-3xl"
    >
      <form onSubmit={handleSubmit} className="space-y-7">
        <FormSection
          title="Pathway basics"
          description="Name and blurb used across the catalogue, cards and page header."
        >
          <div>
            <label className={LABEL_CLASS}>
              Name <span className="text-cn-p-warn">*</span>
            </label>
            <input
              type="text"
              value={form.name}
              onChange={updateField("name")}
              disabled={isBusy}
              placeholder="e.g. Elite Athlete Business Pathway"
              className={FIELD_CLASS}
              autoComplete="off"
            />
            {fieldErrors.name && <p className={ERROR_CLASS}>{fieldErrors.name}</p>}
          </div>

          <div>
            <label className={LABEL_CLASS}>
              Summary <span className="text-cn-p-warn">*</span>
            </label>
            <input
              type="text"
              value={form.summary}
              onChange={updateField("summary")}
              disabled={isBusy}
              placeholder="One line shown on pathway cards and under the title"
              className={FIELD_CLASS}
              autoComplete="off"
            />
            {fieldErrors.summary && <p className={ERROR_CLASS}>{fieldErrors.summary}</p>}
          </div>

          <div>
            <label className={LABEL_CLASS}>Description</label>
            <textarea
              value={form.description}
              onChange={updateField("description")}
              disabled={isBusy}
              placeholder="The longer explanation shown under “Why this pathway exists”"
              rows={3}
              className={`${FIELD_CLASS} resize-none`}
            />
            {fieldErrors.description && <p className={ERROR_CLASS}>{fieldErrors.description}</p>}
          </div>
        </FormSection>

        <FormSection
          title="Intro video"
          description="A short video introducing the bundle, shown at the top of the pathway's public page. Optional — paste a link or upload the file itself."
        >
          <div>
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
                placeholder="Paste the intro video link or an <iframe> embed code"
                className={FIELD_CLASS}
                autoComplete="off"
              />
            )}

            {introVideoError && <p className={ERROR_CLASS}>{introVideoError}</p>}
          </div>
        </FormSection>

        <FormSection
          title="Audience cards"
          description="Which audience pages list this pathway. A pathway can serve several audiences at once; leave it empty to keep it off every audience page."
        >
          <MultiSelect tone="cobalt"
            size="lg"
            label="Audiences"
            placeholder="Select audiences"
            searchPlaceholder="Search audiences..."
            options={audienceOptions}
            values={form.audience_slugs}
            onChange={(slugs) => {
              setForm((prev) => ({
                ...prev,
                audience_slugs: slugs,
                // Unticking the card a pathway leads drops the lead with it.
                // The server refuses that pair outright, and clearing it here
                // means the commoner order of events — "it isn't for parents
                // after all" — is one edit rather than an error.
                primary_audience_slug: slugs.includes(prev.primary_audience_slug)
                  ? prev.primary_audience_slug
                  : "",
              }));
              setFieldErrors((prev) => ({
                ...prev,
                audience_slugs: null,
                primary_audience_slug: null,
              }));
            }}
            loading={audienceQuery.isPending}
            disabled={isBusy || !audienceQuery.isSuccess}
            emptyLabel="No audiences found."
          />
          {fieldErrors.audience_slugs && (
            <p className={ERROR_CLASS}>{fieldErrors.audience_slugs}</p>
          )}

          {/* Which of those cards leads with it. Offered only from the ones
              ticked above, because a card that does not list a pathway can
              never lead with it — the server refuses that pair. */}
          <div className="mt-4">
            <label className={LABEL_CLASS} htmlFor="pathway-primary-audience">
              Written for
            </label>
            <select
              id="pathway-primary-audience"
              value={form.primary_audience_slug}
              onChange={(event) => {
                const slug = event.target.value;
                setForm((prev) => ({ ...prev, primary_audience_slug: slug }));
                setFieldErrors((prev) => ({ ...prev, primary_audience_slug: null }));
              }}
              disabled={
                isBusy || !audienceQuery.isSuccess || form.audience_slugs.length === 0
              }
              className={`${FIELD_CLASS} cn-p-select`}
            >
              <option value="">No one card in particular</option>
              {audienceOptions
                .filter((option) => form.audience_slugs.includes(option.value))
                .map((option) => (
                  <option key={option.value} value={option.value}>
                    {option.label}
                  </option>
                ))}
            </select>
            <p className="mt-1.5 text-[12px] text-cn-p-muted">
              That audience&apos;s page lists this pathway first. The others
              still list it, below the ones written for them.
            </p>
            {fieldErrors.primary_audience_slug && (
              <p className={ERROR_CLASS}>{fieldErrors.primary_audience_slug}</p>
            )}
          </div>
          {audienceQuery.isError && (
            <p role="alert" className={ERROR_CLASS}>
              Unable to load audiences — this pathway&apos;s existing audiences
              will be left unchanged.{" "}
              <button
                type="button"
                onClick={() => audienceQuery.refetch()}
                className="underline underline-offset-2"
              >
                Try again
              </button>
            </p>
          )}
          {isEditMode && pathwayDetailQuery.isError && (
            <p role="alert" className={ERROR_CLASS}>
              Unable to load this pathway.{" "}
              <button
                type="button"
                onClick={() => pathwayDetailQuery.refetch()}
                className="underline underline-offset-2"
              >
                Retry
              </button>
            </p>
          )}
        </FormSection>

        <FormSection
          title="Pricing & availability"
          description="Only PUBLISHED pathways appear on the public site."
        >
          <div className="grid grid-cols-1 gap-4 sm:grid-cols-2">
            <div>
              <label className={LABEL_CLASS}>Base price ($)</label>
              <input
                type="text"
                inputMode="decimal"
                value={form.base_price}
                onChange={handleAmountChange}
                disabled={isBusy}
                placeholder="0.00"
                className={FIELD_CLASS}
              />
              {fieldErrors.base_price && <p className={ERROR_CLASS}>{fieldErrors.base_price}</p>}
            </div>

            <div>
              <label className={LABEL_CLASS}>Status</label>
              <select
                value={form.status}
                onChange={updateField("status")}
                disabled={isBusy}
                className={`${FIELD_CLASS} cn-p-select`}
              >
                {STATUS_OPTIONS.map((option) => (
                  <option key={option.value} value={option.value}>
                    {option.label}
                  </option>
                ))}
              </select>
              {fieldErrors.status && <p className={ERROR_CLASS}>{fieldErrors.status}</p>}
            </div>

            <div>
              <label className={LABEL_CLASS}>Difficulty</label>
              <select
                value={form.difficulty}
                onChange={updateField("difficulty")}
                disabled={isBusy}
                className={`${FIELD_CLASS} cn-p-select`}
              >
                {DIFFICULTY_OPTIONS.map((option) => (
                  <option key={option.value} value={option.value}>
                    {option.label}
                  </option>
                ))}
              </select>
              {fieldErrors.difficulty && <p className={ERROR_CLASS}>{fieldErrors.difficulty}</p>}
            </div>

            <div>
              <label className={LABEL_CLASS}>Duration (weeks)</label>
              <input
                type="text"
                inputMode="numeric"
                value={form.duration_weeks}
                onChange={handleDurationChange}
                disabled={isBusy}
                placeholder="0"
                className={FIELD_CLASS}
              />
              <p className="mt-1 text-[11px] text-cn-p-ink-2">
                Leave at 0 to show “Self-paced” instead.
              </p>
              {fieldErrors.duration_weeks && (
                <p className={ERROR_CLASS}>{fieldErrors.duration_weeks}</p>
              )}
            </div>
          </div>
        </FormSection>

        <FormSection
          title="Public page content"
          description="Everything below is optional — each section is hidden on the pathway page until it has content."
        >
          <div>
            <label className={LABEL_CLASS}>Purpose</label>
            <textarea
              value={form.purpose}
              onChange={updateField("purpose")}
              disabled={isBusy}
              placeholder="Why this pathway exists and who it was built for"
              rows={3}
              className={`${FIELD_CLASS} resize-none`}
            />
            {fieldErrors.purpose && <p className={ERROR_CLASS}>{fieldErrors.purpose}</p>}
          </div>

          <BulletCard
            title="What you'll learn"
            description="Key takeaways, shown first on the pathway page."
            count={bullets.learning_outcomes.length}
            error={fieldErrors.learning_outcomes}
          >
            <LearningOutcomesField tone="cobalt"
              values={bullets.learning_outcomes}
              onChange={updateBullets("learning_outcomes")}
              disabled={isBusy}
              error={fieldErrors.learning_outcomes}
              label={null}
              hint={null}
              placeholderExample="Read and redline an NIL term sheet"
            />
          </BulletCard>

          <BulletCard
            title="Who this pathway is for"
            description="The profiles this pathway was designed around."
            count={bullets.who_is_for.length}
            error={fieldErrors.who_is_for}
          >
            <LearningOutcomesField tone="cobalt"
              values={bullets.who_is_for}
              onChange={updateBullets("who_is_for")}
              disabled={isBusy}
              error={fieldErrors.who_is_for}
              label={null}
              hint={null}
              placeholderExample="Student-athletes entering their junior year"
            />
          </BulletCard>

          <BulletCard
            title="Before you start"
            description="What a student should already have in place."
            count={bullets.prerequisites.length}
            error={fieldErrors.prerequisites}
          >
            <LearningOutcomesField tone="cobalt"
              values={bullets.prerequisites}
              onChange={updateBullets("prerequisites")}
              disabled={isBusy}
              error={fieldErrors.prerequisites}
              label={null}
              hint={null}
              placeholderExample="Completed the Tier 1 orientation pathway"
            />
          </BulletCard>
        </FormSection>

        {/* Stays in reach while the form scrolls. */}
        <div className="sticky bottom-0 -mx-5 -mb-5 flex flex-col-reverse gap-3 border-t border-cn-p-line bg-cn-p-card px-5 py-4 backdrop-blur-sm sm:-mx-7 sm:-mb-7 sm:flex-row sm:justify-end sm:px-7">
          <button
            type="button"
            onClick={handleClose}
            disabled={isBusy}
            className="px-4 py-3 bg-transparent hover:bg-cn-p-page text-cn-p-ink text-sm font-semibold rounded-cn-p-sm transition-colors duration-150 flex items-center justify-center gap-2 border border-cn-p-line disabled:opacity-60 disabled:cursor-not-allowed cursor-pointer"
          >
            <X className="w-3.5 h-3.5" />
            Cancel
          </button>

          <button
            type="submit"
            disabled={isBusy}
            className="px-6 py-3 bg-cn-p-accent hover:bg-cn-p-accent-hover disabled:opacity-60 disabled:cursor-not-allowed text-white text-sm font-semibold rounded-cn-p-sm transition-colors duration-150 flex items-center justify-center gap-2 cursor-pointer"
          >
            {isSubmitting ? (
              <>
                <div className="w-3.5 h-3.5 border-2 border-white border-t-transparent rounded-full animate-spin" />
                {isEditMode ? "Updating..." : "Creating..."}
              </>
            ) : (
              <>
                <Check className="w-3.5 h-3.5" />
                {isEditMode ? "Update Pathway" : "Create Pathway"}
              </>
            )}
          </button>
        </div>
      </form>
    </Modal>
  );
}

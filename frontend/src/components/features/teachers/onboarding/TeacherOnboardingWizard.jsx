"use client";

import { useEffect, useMemo, useRef, useState } from "react";
import { useMutation, useQueryClient } from "@tanstack/react-query";
import { AlertCircle, ArrowLeft, ArrowRight, Loader2 } from "lucide-react";
import {
  submitMyTeacherApplication,
  updateMyTeacherApplication,
  updateMyTeacherApplicationVerification,
} from "@/services/teacherOnboardingService";
import { getApiErrorMessage } from "@/lib/apiErrors";
import { toastError, toastSuccess } from "@/lib/toast";
import { ensureHttpsUrl, isHttpUrl } from "@/lib/urls";
import {
  MAX_VIDEO_SIZE_MB,
  MIN_BIO_LENGTH,
  MIN_TEACHING_STATEMENT_LENGTH,
  ONBOARDING_STEPS,
} from "@/constants/teacherOnboarding";
import {
  TEACHER_APPLICATION_QUERY_KEY,
  TEACHER_ONBOARDING_STATUS_QUERY_KEY,
} from "./queryKeys";
import OnboardingSidebar from "./OnboardingSidebar";
import StepRequirementNotice from "./StepRequirementNotice";
import ProfileStep from "./ProfileStep";
import ExpertiseStep from "./ExpertiseStep";
import TeachingStep from "./TeachingStep";
import CredentialsStep from "./CredentialsStep";
import VerificationStep from "./VerificationStep";
import ReviewSubmitStep from "./ReviewSubmitStep";
import { PRIMARY_BUTTON_CLASS, SECONDARY_BUTTON_CLASS } from "./fieldStyles";

const STEP_COPY = {
  PROFILE: {
    title: "Tell us about you",
    subtitle: "The details students and reviewers see first.",
  },
  EXPERTISE: {
    title: "What you teach",
    subtitle: "The subjects you can take, and how you teach them.",
  },
  TEACHING: {
    title: "Where you teach now",
    subtitle: "Udemy, a school, your own tutoring — anywhere we can see you teaching.",
  },
  CREDENTIALS: {
    title: "Your documents",
    subtitle: "Upload at least one supporting document — degree, resume, or anything that backs you up.",
  },
  VERIFICATION: {
    title: "Check it's really you",
    subtitle: "A short video, your code read out loud, and your declaration.",
  },
  REVIEW: {
    title: "Review and submit",
    subtitle: "Check it over, then send it to the review team.",
  },
};

function toForm(application) {
  return {
    headline: application.headline || "",
    bio: application.bio || "",
    country: application.country || "",
    state: application.state || "",
    highest_qualification: application.highest_qualification || "",
    years_of_experience:
      application.years_of_experience === null || application.years_of_experience === undefined
        ? ""
        : String(application.years_of_experience),
    linkedin_url: application.linkedin_url || "",
    portfolio_url: application.portfolio_url || "",
    public_video_url: application.public_video_url || "",
    expertise: application.expertise || [],
    teaching_statement: application.teaching_statement || "",
    identity_declaration_accepted: Boolean(application.identity_declaration_accepted),
  };
}

function stepIndexOf(stepKey) {
  const index = ONBOARDING_STEPS.findIndex((step) => step.key === stepKey);
  return index === -1 ? 0 : index;
}

/**
  * The six-step application a teacher fills in before an admin reviews it.
   *
   * Laid out as the design's application flow (`new-design.html`): the rail on
   * the left says what the six steps are and what happens after they are sent,
   * and the card on the right carries one step at a time under a "Step n of
   * six" bar and its progress meter. On a narrow screen the two stack, rail
   * first, so the contents page is still read before the first question.
   *
   * Each step saves as it is left rather than everything at the end, and the
   * step itself is saved with it — so closing the browser and signing in again
   * resumes where they stopped, the same promise `onboarding.OnboardingProgress`
   * makes to students.
   */
export default function TeacherOnboardingWizard({ application, queryKey }) {
  const queryClient = useQueryClient();
  // Lazy initial state on purpose: the application query refetches whenever a
  // document is uploaded, and re-deriving these from it would throw away
  // whatever the teacher had typed on the step they are standing on.
  const [activeIndex, setActiveIndex] = useState(() => stepIndexOf(application.step));
  const [form, setForm] = useState(() => toForm(application));
  const [errors, setErrors] = useState({});
  const [pendingVideo, setPendingVideo] = useState(null);
  const [removeVideo, setRemoveVideo] = useState(false);
  // Continue sits at the bottom of a long step, so a refusal rendered at the
  // top of the card is a refusal nobody sees. Every step change and every
  // refused one brings the card back into view, which is what the design's
  // own `apf.scrollIntoView` does on both.
  const cardRef = useRef(null);

  const saveMutation = useMutation({
    mutationFn: ({ multipart, ...payload }) =>
      multipart
        ? updateMyTeacherApplicationVerification(payload)
        : updateMyTeacherApplication(payload),
  });
  const submitMutation = useMutation({ mutationFn: submitMyTeacherApplication });

  const isBusy = saveMutation.isPending || submitMutation.isPending;
  const activeStep = ONBOARDING_STEPS[activeIndex];

  // The two list-backed steps save as they go, so what they are judged on is
  // the server's own copy of the application rather than anything in `form`.
  const evidence = useMemo(() => {
    const platforms = application.teaching_platforms || [];
    const credentials = application.credentials || [];
    return {
      platformCount: platforms.length,
      currentPlatformCount: platforms.filter((entry) => entry.is_current).length,
      // Any uploaded document counts for now — no degree/resume type gate.
      documentCount: credentials.length,
    };
  }, [application.teaching_platforms, application.credentials]);

  // A step-level refusal has no field to hang off, so it is cleared by the
  // thing that caused it changing rather than by a keystroke — adding the
  // missing place or document takes the message away immediately.
  useEffect(() => {
    setErrors((previous) => (previous.step ? { ...previous, step: undefined } : previous));
  }, [
    evidence.platformCount,
    evidence.currentPlatformCount,
    evidence.documentCount,
  ]);

  // Read by `validateStep` and by the standing notice below it, so the two
  // can never disagree about whether the video is there: a file chosen this
  // sitting counts, and so does one already uploaded that has not just been
  // removed.
  const hasVerificationVideo =
    Boolean(pendingVideo) || (Boolean(application.verification_video_url) && !removeVideo);

  /**
   * What this step will not let the teacher past, named before Continue is
   * pressed rather than after — see `StepRequirementNotice`.
   *
   * Only the steps whose requirement is something to *add* are listed: a
   * missing headline is reported against the headline box, which says it far
   * better than a list could, while a missing document has no field of its
   * own to hang off and is the thing people take for optional.
   *
   * Every condition here is the one `validateStep` refuses on, written from
   * the same values, so the notice can never promise a step the Continue
   * button then turns back.
   */
  const stepRequirements = useMemo(() => {
    if (activeStep.key === "TEACHING") {
      return [
        {
          label: "At least one place you teach right now",
          met: evidence.currentPlatformCount > 0,
        },
      ];
    }
    if (activeStep.key === "CREDENTIALS") {
      return [
        {
          label: "At least one supporting document, uploaded below",
          met: evidence.documentCount > 0,
        },
      ];
    }
    if (activeStep.key === "VERIFICATION") {
      return [
        {
          label: "A video of you reading your code out loud",
          met: hasVerificationVideo,
        },
        {
          label: "The declaration ticked",
          met: Boolean(form.identity_declaration_accepted),
        },
      ];
    }
    return [];
  }, [
    activeStep.key,
    evidence.currentPlatformCount,
    evidence.documentCount,
    hasVerificationVideo,
    form.identity_declaration_accepted,
  ]);

  const updateField = (field, value) => {
    setForm((previous) => ({ ...previous, [field]: value }));
    setErrors((previous) => ({ ...previous, [field]: undefined }));
  };

  const handleVideoSelected = (file) => {
    if (!file) return;
    if (file.size > MAX_VIDEO_SIZE_MB * 1024 * 1024) {
      setErrors((previous) => ({
        ...previous,
        verification_video: `That video is larger than ${MAX_VIDEO_SIZE_MB}MB. A short clip of you saying your code is all that is needed — try recording it again at a lower quality.`,
      }));
      return;
    }
    setErrors((previous) => ({ ...previous, verification_video: undefined }));
    setPendingVideo(file);
    setRemoveVideo(false);
  };

  const handleRemoveVideo = () => {
    setPendingVideo(null);
    setRemoveVideo(true);
  };

  /**
   * Whether the step being left is finished.
   *
   * **Each step is judged where it is filled in, not at the end.** The
   * server's `missing_requirements` is still the authority and the review
   * step still prints it, but a list of six things to go back and fix is a
   * worse way to learn that a document is missing than being told on the step
   * that asked for it — so these rules mirror
   * `teacher_onboarding.services.missing_requirements` one for one, and the
   * review step becomes the safety net it was meant to be rather than the
   * first time anybody mentions it.
   *
   * Only the fields the current step owns are checked, and saving one step
   * can never overwrite another with stale state the teacher has since
   * changed.
   */
  const validateStep = () => {
    const nextErrors = {};

    if (activeStep.key === "PROFILE") {
      if (!form.headline.trim()) nextErrors.headline = "A headline is required.";
      if (form.bio.trim().length < MIN_BIO_LENGTH) {
        nextErrors.bio = `Write at least ${MIN_BIO_LENGTH} characters.`;
      }
      if (!form.country.trim()) {
        nextErrors.country = "Say which country you are in.";
      }
      if (!form.highest_qualification) {
        nextErrors.highest_qualification = "Choose your highest qualification.";
      }
      const years = Number(form.years_of_experience);
      if (form.years_of_experience === "" || !Number.isInteger(years) || years < 0 || years > 70) {
        nextErrors.years_of_experience = "Enter a whole number between 0 and 70.";
      }
      // Missing `https://` is completed rather than refused — see `lib/urls.js`.
      const linkedin_url = ensureHttpsUrl(form.linkedin_url);
      const portfolio_url = ensureHttpsUrl(form.portfolio_url);
      const public_video_url = ensureHttpsUrl(form.public_video_url);
      if (
        linkedin_url !== form.linkedin_url ||
        portfolio_url !== form.portfolio_url ||
        public_video_url !== form.public_video_url
      ) {
        setForm((previous) => ({
          ...previous,
          linkedin_url,
          portfolio_url,
          public_video_url,
        }));
      }
      if (linkedin_url && !isHttpUrl(linkedin_url)) {
        nextErrors.linkedin_url = "Enter a valid link, for example linkedin.com/in/you";
      }
      if (portfolio_url && !isHttpUrl(portfolio_url)) {
        nextErrors.portfolio_url = "Enter a valid link, for example yoursite.com";
      }
      if (public_video_url && !isHttpUrl(public_video_url)) {
        nextErrors.public_video_url = "Enter a valid link, for example youtube.com/watch?v=…";
      }
    }

    if (activeStep.key === "EXPERTISE") {
      if (form.expertise.length === 0) {
        nextErrors.expertise = "Add at least one subject.";
      }
      if (form.teaching_statement.trim().length < MIN_TEACHING_STATEMENT_LENGTH) {
        nextErrors.teaching_statement = `Write at least ${MIN_TEACHING_STATEMENT_LENGTH} characters.`;
      }
    }

    if (activeStep.key === "TEACHING") {
      if (evidence.platformCount === 0) {
        nextErrors.step =
          "Add at least one place you teach before you continue — your Udemy profile, a school, or wherever you are teaching now.";
      } else if (evidence.currentPlatformCount === 0) {
        nextErrors.step =
          "Everything here is somewhere you used to teach. Mark at least one as somewhere you teach right now, or add it.";
      }
    }

    if (activeStep.key === "CREDENTIALS") {
      if (evidence.documentCount === 0) {
        nextErrors.step =
          "Upload at least one supporting document before you continue.";
      }
    }

    if (activeStep.key === "VERIFICATION") {
      if (!hasVerificationVideo) {
        nextErrors.verification_video =
          "Record your video and choose it here before you continue.";
      }
      if (!form.identity_declaration_accepted) {
        nextErrors.identity_declaration_accepted =
          "Tick the declaration to confirm the video and documents are yours.";
      }
    }

    setErrors(nextErrors);
    return Object.keys(nextErrors).length === 0;
  };

  const buildPayload = (nextStepKey) => {
    if (activeStep.key === "PROFILE") {
      return {
        step: nextStepKey,
        headline: form.headline.trim(),
        bio: form.bio.trim(),
        country: form.country.trim(),
        state: form.state.trim(),
        highest_qualification: form.highest_qualification,
        years_of_experience: Number(form.years_of_experience),
        linkedin_url: ensureHttpsUrl(form.linkedin_url),
        portfolio_url: ensureHttpsUrl(form.portfolio_url),
        public_video_url: ensureHttpsUrl(form.public_video_url),
      };
    }
    if (activeStep.key === "EXPERTISE") {
      return {
        step: nextStepKey,
        expertise: form.expertise,
        teaching_statement: form.teaching_statement.trim(),
      };
    }
    if (activeStep.key === "VERIFICATION") {
      // Only go multipart when a file is actually moving. Declarations alone
      // are JSON — same shape the backend tests already use for this step.
      if (!pendingVideo && !removeVideo) {
        return {
          step: nextStepKey,
          identity_declaration_accepted: form.identity_declaration_accepted,
        };
      }
      return {
        multipart: true,
        file: pendingVideo,
        remove: removeVideo,
        fields: {
          step: nextStepKey,
          identity_declaration_accepted: form.identity_declaration_accepted,
        },
      };
    }
    // The teaching places and the documents save themselves as they are
    // added, so for those steps there is only the resume point to record.
    return { step: nextStepKey };
  };

  const scrollToCard = () => {
    cardRef.current?.scrollIntoView({ behavior: "smooth", block: "start" });
  };

  const goToStep = async (index) => {
    if (index === activeIndex) return;

    // Moving backwards never validates — a half-filled step the teacher is
    // stepping away from is exactly what a draft is for.
    if (index < activeIndex) {
      setErrors({});
      setActiveIndex(index);
      scrollToCard();
      return;
    }
    if (!validateStep()) {
      scrollToCard();
      return;
    }

    const nextStepKey = ONBOARDING_STEPS[index].key;
    try {
      await saveMutation.mutateAsync(buildPayload(nextStepKey));
      await queryClient.invalidateQueries({ queryKey });
      setPendingVideo(null);
      setRemoveVideo(false);
      setActiveIndex(index);
      scrollToCard();
    } catch (error) {
      toastError(getApiErrorMessage(error, "Unable to save your application."));
    }
  };

  const handleSubmit = async () => {
    try {
      await submitMutation.mutateAsync();
      // Both queries, not just the application: submitting is what opens the
      // portal, and the gate decides that from the *status* query. Refreshing
      // only the application would leave the teacher looking at a read-only
      // copy of what they just sent, with the portal one stale poll away.
      await Promise.all([
        queryClient.invalidateQueries({ queryKey: TEACHER_APPLICATION_QUERY_KEY }),
        queryClient.invalidateQueries({ queryKey: TEACHER_ONBOARDING_STATUS_QUERY_KEY }),
      ]);
      toastSuccess("Your application is with the review team.");
    } catch (error) {
      toastError(getApiErrorMessage(error, "Unable to submit your application."));
    }
  };

  const copy = STEP_COPY[activeStep.key];
  const stepNumber = activeIndex + 1;
  const progress = (stepNumber / ONBOARDING_STEPS.length) * 100;

  return (
    <div className="grid items-start gap-6 min-[60rem]:grid-cols-[minmax(0,4fr)_minmax(0,8fr)]">
      <OnboardingSidebar
        steps={ONBOARDING_STEPS}
        activeIndex={activeIndex}
        onStepSelect={goToStep}
        disabled={isBusy}
      />

      <div
        ref={cardRef}
        className="grid min-w-0 scroll-mt-6 gap-6 rounded-cn-p border border-cn-p-line bg-cn-p-card p-5 shadow-cn-p sm:p-8"
      >
        <div className="grid min-w-0 gap-2">
          <span className="text-sm font-semibold text-cn-p-accent">
            Step {stepNumber} of {ONBOARDING_STEPS.length}
          </span>
          <div
            className="h-1.5 overflow-hidden rounded-full bg-cn-p-track"
            role="progressbar"
            aria-valuenow={stepNumber}
            aria-valuemin={1}
            aria-valuemax={ONBOARDING_STEPS.length}
            aria-label="Application progress"
          >
            <i
              className="block h-full rounded-full bg-cn-p-accent transition-[width] duration-[400ms] ease-cn-out"
              style={{ width: `${progress}%` }}
            />
          </div>
        </div>

        <div className="min-w-0">
          <div className="mb-6">
            <h2 className="text-xl font-bold tracking-[-0.015em] text-cn-p-ink sm:text-2xl">
              {copy.title}
            </h2>
            <p className="mt-1 text-sm font-light text-cn-p-ink-2">{copy.subtitle}</p>
          </div>

          {/* The refusal for a step whose requirement belongs to no single
              field — somewhere you teach, a qualifying document. Announced
              politely rather than assertively: it appears because the teacher
              pressed Continue, so they are already looking for it. */}
          {errors.step && (
            <div
              role="alert"
              className="mb-6 flex items-start gap-3 rounded-xl border border-cn-p-bad-bg bg-cn-p-bad-bg p-4"
            >
              <AlertCircle className="mt-0.5 h-4 w-4 shrink-0 text-cn-p-bad" />
              <p className="text-sm font-light leading-relaxed text-cn-p-ink">{errors.step}</p>
            </div>
          )}

          {activeStep.key === "PROFILE" && (
            <ProfileStep form={form} errors={errors} onChange={updateField} disabled={isBusy} />
          )}
          {activeStep.key === "EXPERTISE" && (
            <ExpertiseStep form={form} errors={errors} onChange={updateField} disabled={isBusy} />
          )}
          {activeStep.key === "TEACHING" && (
            <TeachingStep
              platforms={application.teaching_platforms}
              queryKey={queryKey}
              disabled={isBusy}
            />
          )}
          {activeStep.key === "CREDENTIALS" && (
            <CredentialsStep
              credentials={application.credentials}
              queryKey={queryKey}
              disabled={isBusy}
            />
          )}
          {activeStep.key === "VERIFICATION" && (
            <VerificationStep
              form={form}
              errors={errors}
              onChange={updateField}
              onFileSelected={handleVideoSelected}
              onRemoveFile={handleRemoveVideo}
              uploadedVideoUrl={removeVideo ? null : application.verification_video_url}
              uploadedVideoName={application.verification_video_name}
              pendingFile={pendingVideo}
              verificationCode={application.verification_code}
              teacherName={application.teacher?.name}
              disabled={isBusy}
            />
          )}
          {activeStep.key === "REVIEW" && (
            <ReviewSubmitStep
              application={application}
              onSubmit={handleSubmit}
              isSubmitting={submitMutation.isPending}
            />
          )}
        </div>

        {/* Standing beside the button it is about, rather than at the top of
            a step somebody has already scrolled past. */}
        <StepRequirementNotice requirements={stepRequirements} />

        <div className="flex min-w-0 flex-col-reverse gap-3 border-t border-cn-p-line pt-6 sm:flex-row sm:justify-between">
          <button
            type="button"
            onClick={() => goToStep(activeIndex - 1)}
            disabled={activeIndex === 0 || isBusy}
            className={`${SECONDARY_BUTTON_CLASS} inline-flex items-center justify-center gap-2`}
          >
            <ArrowLeft className="w-3.5 h-3.5" />
            Back
          </button>

          {activeIndex < ONBOARDING_STEPS.length - 1 && (
            <button
              type="button"
              onClick={() => goToStep(activeIndex + 1)}
              disabled={isBusy}
              className={PRIMARY_BUTTON_CLASS}
            >
              {saveMutation.isPending ? (
                <>
                  <Loader2 className="w-3.5 h-3.5 animate-spin" />
                  Saving...
                </>
              ) : (
                <>
                  Save and continue
                  <ArrowRight className="w-3.5 h-3.5" />
                </>
              )}
            </button>
          )}
        </div>
      </div>
    </div>
  );
}

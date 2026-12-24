"use client";

import { useEffect, useMemo, useRef, useState } from "react";
import { useMutation, useQueryClient } from "@tanstack/react-query";
import {
  AlertCircle,
  ArrowLeft,
  ArrowRight,
  GraduationCap,
  Loader2,
} from "lucide-react";
import {
  submitMyStudentApplication,
  updateMyStudentApplication,
  updateMyStudentApplicationVerification,
  refreshDiditVerification,
  verifyStudentIdentity,
  verifyStudentIdSides,
} from "@/services/studentOnboardingService";
import { getApiErrorMessage } from "@/lib/apiErrors";
import { toastError, toastSuccess } from "@/lib/toast";
import {
  AGE_OF_MAJORITY,
  MAX_VIDEO_SIZE_MB,
  MIN_ABOUT_LENGTH,
  NOT_IN_SCHOOL,
  ONBOARDING_STEPS,
  QUALIFYING_DOCUMENT_TYPES,
} from "@/constants/studentOnboarding";
import { isPartialUsPhoneNumber } from "@/lib/phone";
import OnboardingSidebar from "@/components/features/teachers/onboarding/OnboardingSidebar";
import StepRequirementNotice from "@/components/features/teachers/onboarding/StepRequirementNotice";
import {
  PRIMARY_BUTTON_CLASS,
  SECONDARY_BUTTON_CLASS,
} from "@/components/features/teachers/onboarding/fieldStyles";
import StudentProfileStep from "./StudentProfileStep";
import StudentEducationStep from "./StudentEducationStep";
import StudentGoalsStep from "./StudentGoalsStep";
import StudentGuardianStep from "./StudentGuardianStep";
import DiditVerifyPanel from "./DiditVerifyPanel";
import StudentDocumentsStep from "./StudentDocumentsStep";
import StudentVerificationStep from "./StudentVerificationStep";
import StudentReviewSubmitStep from "./StudentReviewSubmitStep";
import {
  STUDENT_APPLICATION_QUERY_KEY,
  STUDENT_ONBOARDING_STATUS_QUERY_KEY,
} from "./queryKeys";

const STEP_COPY = {
  PROFILE: {
    title: "Tell us about you",
    subtitle: "The basics, so we know who we're reading about.",
  },
  EDUCATION: {
    title: "Where you study",
    subtitle: "Your school and the year you're in.",
  },
  GOALS: {
    title: "Why you're applying",
    subtitle: "In your own words — this is the part we read most closely.",
  },
  GUARDIAN: {
    title: "A parent or guardian",
    subtitle: "A grown-up we can reach — and, if you're under 18, who confirms who they are.",
  },
  DOCUMENTS: {
    title: "Your ID",
    subtitle: "Front and back — only if you're eighteen or over.",
  },
  VERIFICATION: {
    title: "Check it's really you",
    subtitle: "A short face video checked against your ID, and how we treat each other here.",
  },
  REVIEW: {
    title: "Review and submit",
    subtitle: "Check it over, then send it to the review team.",
  },
};

function toForm(application) {
  return {
    date_of_birth: application.date_of_birth || "",
    phone_number: application.phone_number || "",
    city: application.city || "",
    state: application.state || "",
    country: application.country || "",
    about: application.about || "",
    school_name: application.school_name || "",
    school_type: application.school_type || "",
    grade_level:
      application.grade_level === null || application.grade_level === undefined
        ? ""
        : String(application.grade_level),
    expected_graduation_year:
      application.expected_graduation_year === null ||
      application.expected_graduation_year === undefined
        ? ""
        : String(application.expected_graduation_year),
    current_focus: application.current_focus || "",
    interest_pathway: application.interest_pathway || "",
    goals: application.goals || [],
    personal_statement: application.personal_statement || "",
    weekly_commitment: application.weekly_commitment || "",
    guardian_consent_accepted: Boolean(application.guardian_consent_accepted),
    identity_declaration_accepted: Boolean(application.identity_declaration_accepted),
    conduct_declaration_accepted: Boolean(application.conduct_declaration_accepted),
  };
}

function stepIndexOf(stepKey) {
  const index = ONBOARDING_STEPS.findIndex((step) => step.key === stepKey);
  return index === -1 ? 0 : index;
}

/**
 * Whether the applicant is a minor, judged on what they have typed rather than
 * on what the server last saw.
 *
 * It has to be the typed value: a student fills the birthday in on step one
 * and reaches the guardian step two steps later, long before anything is
 * re-fetched, and asking the server's copy would have a fifteen-year-old told
 * the guardian section does not apply to them. `application.is_minor` is the
 * authority on an application reopened later, which is why that is the
 * fallback when the field is empty.
 */
function readIsMinor(dateOfBirth, application) {
  if (!dateOfBirth) return application.is_minor !== false;
  const birthday = new Date(`${dateOfBirth}T00:00:00`);
  if (Number.isNaN(birthday.getTime())) return application.is_minor !== false;

  const today = new Date();
  let age = today.getFullYear() - birthday.getFullYear();
  const hadBirthday =
    today.getMonth() > birthday.getMonth() ||
    (today.getMonth() === birthday.getMonth() &&
      today.getDate() >= birthday.getDate());
  if (!hadBirthday) age -= 1;
  return age < AGE_OF_MAJORITY;
}

/**
 * The seven-step application a student fills in before an admin reviews it.
 *
 * Laid out as the teacher and advisor applications are — the rail on the left
 * says what the steps are and what happens after they are sent, the card on
 * the right carries one step at a time — and it shares that rail
 * (`teachers/onboarding/OnboardingSidebar`) with its own words rather than a
 * second copy of the layout.
 *
 * Each step saves as it is left rather than everything at the end, and the
 * step itself is saved with it — so closing the browser and signing in again
 * resumes where they stopped.
 */
export default function StudentOnboardingWizard({ application, queryKey }) {
  const queryClient = useQueryClient();
  // Lazy initial state on purpose: the application query refetches whenever a
  // document or a guardian is added, and re-deriving these from it would throw
  // away whatever the applicant had typed on the step they are standing on.
  const [activeIndex, setActiveIndex] = useState(() => stepIndexOf(application.step));
  const [form, setForm] = useState(() => toForm(application));
  const [errors, setErrors] = useState({});
  const [pendingVideo, setPendingVideo] = useState(null);
  const [pendingFaceStill, setPendingFaceStill] = useState(null);
  const [removeVideo, setRemoveVideo] = useState(false);
  // Continue sits at the bottom of a long step, so a refusal rendered at the
  // top of the card is a refusal nobody sees. Every step change and every
  // refused one brings the card back into view.
  const cardRef = useRef(null);

  const saveMutation = useMutation({
    mutationFn: ({ multipart, ...payload }) =>
      multipart
        ? updateMyStudentApplicationVerification(payload)
        : updateMyStudentApplication(payload),
  });
  const submitMutation = useMutation({ mutationFn: submitMyStudentApplication });

  const isBusy = saveMutation.isPending || submitMutation.isPending;
  const activeStep = ONBOARDING_STEPS[activeIndex];

  const isMinor = readIsMinor(form.date_of_birth, application);
  const diditEnabled = Boolean(application.didit_enabled);
  const [isCheckingIdSides, setIsCheckingIdSides] = useState(false);

  // The two list-backed steps save as they go, so what they are judged on is
  // the server's own copy of the application rather than anything in `form`.
  const evidence = useMemo(() => {
    const guardians = application.guardians || [];
    const documents = application.documents || [];
    return {
      guardianCount: guardians.length,
      documentCount: documents.length,
      // Front *and* back of a government ID — `is_complete_id` from the API.
      qualifyingCount: documents.filter(
        (entry) =>
          QUALIFYING_DOCUMENT_TYPES.includes(entry.document_type) &&
          (entry.is_complete_id ||
            (entry.document_url &&
              (entry.has_document_back || entry.document_back_url))),
      ).length,
      // An adult who ticked confirmation and attached ID front, ID back,
      // and a face video — the half of a minor's identity evidence the
      // applicant cannot produce. Any piece alone proves nothing, which is
      // why the server counts the full set and not the parts separately.
      verifiedGuardianCount: guardians.filter(
        (entry) => entry.is_verified_adult,
      ).length,
    };
  }, [application.guardians, application.documents]);

  // Adults: camera stays locked until Gemini has confirmed the stored ID
  // front+back are the same physical card.
  const adultCameraLocked =
    !diditEnabled &&
    !isMinor &&
    (evidence.qualifyingCount < 1 ||
      !application.identity_match_same_card ||
      isCheckingIdSides);

  useEffect(() => {
    if (!diditEnabled) return;
    if (typeof window === "undefined") return;
    if (!window.location.search.includes("didit=return")) return;
    refreshDiditVerification()
      .then(() => queryClient.invalidateQueries({ queryKey }))
      .catch(() => {});
  }, [diditEnabled, queryClient, queryKey]);

  // If they reach verification with a complete ID but no same-card pass yet
  // (refresh, older draft), run phase 1 before the camera can open.
  useEffect(() => {
    if (diditEnabled || activeStep.key !== "VERIFICATION" || isMinor) return;
    if (evidence.qualifyingCount < 1) return;
    if (application.identity_match_same_card) return;

    let cancelled = false;
    setIsCheckingIdSides(true);
    (async () => {
      try {
        await verifyStudentIdSides();
        if (!cancelled) {
          await queryClient.invalidateQueries({ queryKey });
        }
      } catch (error) {
        if (!cancelled) {
          setErrors((previous) => ({
            ...previous,
            verification_video: getApiErrorMessage(
              error,
              "Front and back must be the same ID card. Go back and upload both sides of one card.",
            ),
          }));
        }
      } finally {
        if (!cancelled) setIsCheckingIdSides(false);
      }
    })();

    return () => {
      cancelled = true;
    };
  }, [
    activeStep.key,
    isMinor,
    evidence.qualifyingCount,
    application.identity_match_same_card,
    queryClient,
    queryKey,
  ]);

  // A step-level refusal has no field to hang off, so it is cleared by the
  // thing that caused it changing rather than by a keystroke — adding the
  // missing guardian or document takes the message away immediately.
  useEffect(() => {
    setErrors((previous) => (previous.step ? { ...previous, step: undefined } : previous));
  }, [
    evidence.guardianCount,
    evidence.documentCount,
    evidence.qualifyingCount,
    evidence.verifiedGuardianCount,
  ]);

  // Read by `validateStep` and by the standing notice below it, so the two
  // can never disagree about whether the video is there: a file chosen this
  // sitting counts, and so does one already uploaded that has not just been
  // removed.
  const hasVerificationVideo =
    Boolean(pendingVideo) ||
    (Boolean(application.verification_video_url) && !removeVideo);

  /**
   * What this step will not let the applicant past, named before Continue is
   * pressed rather than after — see `StepRequirementNotice`.
   *
   * Only the steps whose requirement is something to *add* or *tick* are
   * listed: a missing school name is reported against the school box, while a
   * missing ID has no field of its own to hang off and is the thing people
   * take for optional.
   *
   * **The two conditional steps list nothing when they do not apply**, which
   * is the whole reason this reads `isMinor` rather than a fixed table: an
   * adult applicant is never asked for a guardian and a minor is never asked
   * for a government ID, and a notice telling either of them they cannot
   * continue without the half that is not theirs would send them looking for
   * a document nobody wants. That is the same rule the queue's chips follow.
   *
   * Every condition here is the one `validateStep` refuses on, written from
   * the same values, so the notice can never promise a step the Continue
   * button then turns back.
   */
  const stepRequirements = useMemo(() => {
    if (activeStep.key === "GUARDIAN") {
      if (!isMinor) return [];
      return [
        {
          label: "A parent or guardian added below",
          met: evidence.guardianCount > 0,
        },
        {
          label: diditEnabled
            ? "Parent or guardian ID check approved"
            : "Their confirmation, ID front and back, and face video — all attached",
          met: evidence.verifiedGuardianCount > 0,
        },
        {
          label: "The permission box at the bottom ticked",
          met: Boolean(form.guardian_consent_accepted),
        },
      ];
    }
    if (activeStep.key === "DOCUMENTS") {
      if (isMinor) return [];
      if (diditEnabled) {
        return [
          {
            label: "ID check approved with a phone or webcam",
            met: application.didit_status === "Approved",
          },
        ];
      }
      return [
        {
          label:
            "Front and back of your government ID, driver's license or passport",
          met: evidence.qualifyingCount > 0,
        },
        {
          label: "Front and back confirmed as the same ID card",
          met: Boolean(application.identity_match_same_card),
        },
      ];
    }
    if (activeStep.key === "VERIFICATION") {
      const rows = [];
      if (!(diditEnabled && !isMinor)) {
        rows.push({
          label: isMinor
            ? "A video of you reading your code out loud"
            : "A face video of you reading your code — checked against your ID",
          met: hasVerificationVideo,
        });
      }
      if (!isMinor && !diditEnabled) {
        rows.push({
          label:
            "Identity check passed (same ID front/back, face matches photo)",
          met: Boolean(application.identity_match_passed) && !pendingVideo && !removeVideo,
        });
      }
      rows.push(
        {
          label: "The box confirming the video and documents are yours",
          met: Boolean(form.identity_declaration_accepted),
        },
        {
          label: "The commitments read and ticked",
          met: Boolean(form.conduct_declaration_accepted),
        },
      );
      return rows;
    }
    return [];
  }, [
    activeStep.key,
    isMinor,
    evidence.guardianCount,
    evidence.verifiedGuardianCount,
    evidence.qualifyingCount,
    hasVerificationVideo,
    application.identity_match_passed,
    application.identity_match_same_card,
    pendingVideo,
    removeVideo,
    form.guardian_consent_accepted,
    form.identity_declaration_accepted,
    form.conduct_declaration_accepted,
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
        verification_video: `That video is larger than ${MAX_VIDEO_SIZE_MB}MB. A short clip of you saying your code is all we need — try recording it again at a lower quality.`,
      }));
      return;
    }
    setErrors((previous) => ({ ...previous, verification_video: undefined }));
    setPendingVideo(file);
    setRemoveVideo(false);
  };

  const handleRemoveVideo = () => {
    setPendingVideo(null);
    setPendingFaceStill(null);
    setRemoveVideo(true);
  };

  /**
   * Whether the step being left is finished.
   *
   * **Each step is judged where it is filled in, not at the end.** The
   * server's `missing_requirements` is still the authority and the review
   * step still prints it, but a list of ten things to go back and fix is a
   * worse way to learn that a document is missing than being told on the step
   * that asked for it — so these rules mirror
   * `student_onboarding.services.missing_requirements` one for one.
   */
  const validateStep = () => {
    const nextErrors = {};

    if (activeStep.key === "PROFILE") {
      if (!form.date_of_birth) {
        nextErrors.date_of_birth = "Add your date of birth.";
      } else {
        const birthday = new Date(`${form.date_of_birth}T00:00:00`);
        if (Number.isNaN(birthday.getTime())) {
          nextErrors.date_of_birth = "That doesn't look like a date.";
        } else if (birthday > new Date()) {
          nextErrors.date_of_birth = "That date is in the future.";
        }
      }
      if (form.about.trim().length < MIN_ABOUT_LENGTH) {
        nextErrors.about = `Write at least ${MIN_ABOUT_LENGTH} characters.`;
      }
      if (!form.country.trim()) {
        nextErrors.country = "Say which country you are in.";
      }
      // Blank is fine and complete is fine; the field itself refuses an
      // eleventh digit and supplies the country code, so the one state left
      // to catch is a number somebody started and did not finish.
      if (isPartialUsPhoneNumber(form.phone_number)) {
        nextErrors.phone_number =
          "That number isn't finished — a US number is ten digits after the +1.";
      }
    }

    if (activeStep.key === "EDUCATION") {
      if (!form.school_type) {
        nextErrors.school_type = "Say what kind of school you are at.";
      }
      // Asked of everybody who says they are at one, and of nobody who says
      // they are not.
      if (form.school_type !== NOT_IN_SCHOOL && !form.school_name.trim()) {
        nextErrors.school_name = "Name the school you are at.";
      }
      if (!form.grade_level) {
        nextErrors.grade_level = "Choose the grade or level you are at.";
      }
    }

    if (activeStep.key === "GOALS") {
      if (!form.interest_pathway) {
        nextErrors.interest_pathway = "Choose what you are hoping to work on.";
      }
      if (form.goals.length === 0) {
        nextErrors.goals = "Add at least one goal.";
      }
      if (!form.personal_statement.trim()) {
        nextErrors.personal_statement = "Choose why you are applying.";
      }
      if (!form.weekly_commitment) {
        nextErrors.weekly_commitment = "Say roughly how much time you can give.";
      }
    }

    // The only conditional step in any of the three applications: an adult
    // applicant may add somebody and is never made to.
    if (activeStep.key === "GUARDIAN" && isMinor) {
      if (evidence.guardianCount === 0) {
        nextErrors.step = `Add a parent or guardian before you continue — everyone under ${AGE_OF_MAJORITY} needs one on their application.`;
      } else if (evidence.verifiedGuardianCount === 0) {
        // The half that replaced the student's own documents: a contact row
        // alone is not evidence of who is behind the application.
        nextErrors.step = diditEnabled
          ? "Your parent or guardian still needs to finish the ID check on their phone or webcam."
          : "Your parent or guardian still needs to tick their confirmation, attach the front and back of their ID, and record a short face video. Remove the entry and add it again with them, so all of it goes in together.";
      } else if (!form.guardian_consent_accepted) {
        nextErrors.guardian_consent_accepted =
          "Tick the box to confirm they've read this and agree.";
      }
    }

    // Asked of an adult applicant and of nobody else — a minor has no
    // government ID, and the adult on the step before carries that half.
    if (activeStep.key === "DOCUMENTS" && !isMinor && diditEnabled) {
      if (application.didit_status !== "Approved") {
        nextErrors.step =
          "Complete the ID check with your phone or webcam before you continue.";
      }
    } else if (activeStep.key === "DOCUMENTS" && !isMinor) {
      if (evidence.qualifyingCount === 0) {
        nextErrors.step =
          evidence.documentCount > 0
            ? "Add clear photos of the front and back of your government ID, driver's license or passport. What you have uploaded so far is incomplete."
            : "Upload front and back photos of your government ID, driver's license or passport before you continue.";
      } else if (!application.identity_match_same_card) {
        nextErrors.step =
          "Front and back must be confirmed as the same ID card before you continue. Re-upload both sides of one card.";
      }
    }

    if (activeStep.key === "VERIFICATION") {
      if (diditEnabled && !isMinor) {
        // Adult ID and selfie are collected by Didit on the previous step.
      } else if (!isMinor && adultCameraLocked) {
        nextErrors.verification_video =
          evidence.qualifyingCount < 1
            ? "Upload the front and back of your ID on the previous step before opening the camera."
            : "Front and back must be the same ID card before the camera opens.";
      } else if (!hasVerificationVideo) {
        nextErrors.verification_video =
          "Open the camera and complete your face scan before you continue.";
      } else if (
        !isMinor &&
        !pendingVideo &&
        !application.identity_match_passed
      ) {
        // A saved clip that never passed Gemini must not unlock Continue.
        nextErrors.verification_video =
          "Your face scan must match the photo on the front of your ID. Open the camera and scan again.";
      }
      if (!form.identity_declaration_accepted) {
        nextErrors.identity_declaration_accepted =
          "Tick the box to confirm the video and documents are yours.";
      }
      if (!form.conduct_declaration_accepted) {
        nextErrors.conduct_declaration_accepted =
          "Read the commitments and tick to confirm you agree.";
      }
    }

    setErrors(nextErrors);
    return Object.keys(nextErrors).length === 0;
  };

  const buildPayload = (nextStepKey) => {
    if (activeStep.key === "PROFILE") {
      return {
        step: nextStepKey,
        date_of_birth: form.date_of_birth || null,
        phone_number: form.phone_number.trim(),
        city: form.city.trim(),
        state: form.state.trim(),
        country: form.country.trim(),
        about: form.about.trim(),
      };
    }
    if (activeStep.key === "EDUCATION") {
      return {
        step: nextStepKey,
        // Somebody who says they are not in school keeps no stale school name
        // on their application — a reviewer reading one beside "Not in school
        // right now" is reading a contradiction the applicant did not mean.
        school_name:
          form.school_type === NOT_IN_SCHOOL ? "" : form.school_name.trim(),
        school_type: form.school_type,
        grade_level: form.grade_level === "" ? null : Number(form.grade_level),
        expected_graduation_year:
          form.expected_graduation_year === ""
            ? null
            : Number(form.expected_graduation_year),
        current_focus: form.current_focus.trim(),
      };
    }
    if (activeStep.key === "GOALS") {
      return {
        step: nextStepKey,
        interest_pathway: form.interest_pathway,
        goals: form.goals,
        personal_statement: form.personal_statement.trim(),
        weekly_commitment: form.weekly_commitment,
      };
    }
    if (activeStep.key === "GUARDIAN") {
      // The guardians save themselves as they are added; only the consent and
      // the resume point belong to the step.
      return {
        step: nextStepKey,
        guardian_consent_accepted: form.guardian_consent_accepted,
      };
    }
    if (activeStep.key === "VERIFICATION") {
      return {
        multipart: true,
        file: pendingVideo,
        remove: removeVideo,
        fields: {
          step: nextStepKey,
          identity_declaration_accepted: form.identity_declaration_accepted,
          conduct_declaration_accepted: form.conduct_declaration_accepted,
        },
      };
    }
    // The documents save themselves as they are added, so for that step there
    // is only the resume point to record.
    return { step: nextStepKey };
  };

  const scrollToCard = () => {
    cardRef.current?.scrollIntoView({ behavior: "smooth", block: "start" });
  };

  const goToStep = async (index) => {
    if (index === activeIndex) return;

    // Moving backwards never validates — a half-filled step the applicant is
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

      // Adults: Gemini must confirm face matches the ID portrait before
      // leaving this step — every time, never skip on a stale pass alone.
      if (activeStep.key === "VERIFICATION" && !isMinor && !diditEnabled) {
        const failIdentity = (message) => {
          setPendingVideo(null);
          setPendingFaceStill(null);
          setRemoveVideo(true);
          setErrors((previous) => ({
            ...previous,
            verification_video: message,
          }));
          scrollToCard();
        };
        try {
          // Prefer the camera still (proves a live frame existed). Fall back
          // to the just-saved verification video on the application.
          const response = await verifyStudentIdentity({
            faceImage: pendingFaceStill || null,
            faceVideo: pendingFaceStill ? null : pendingVideo,
          });
          const result = response?.data;
          if (!result?.passed || !result?.face_match) {
            failIdentity(
              result?.reason ||
                response?.message ||
                "That face does not match the photo on the front of your ID. Open the camera and scan again.",
            );
            return;
          }
          await queryClient.invalidateQueries({ queryKey });
        } catch (error) {
          failIdentity(
            getApiErrorMessage(
              error,
              "That face does not match the photo on the front of your ID. Open the camera and scan again.",
            ),
          );
          return;
        }
      }

      setPendingVideo(null);
      setPendingFaceStill(null);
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
      // only the application would leave the applicant looking at a read-only
      // copy of what they just sent, with the portal one stale poll away.
      await Promise.all([
        queryClient.invalidateQueries({ queryKey: STUDENT_APPLICATION_QUERY_KEY }),
        queryClient.invalidateQueries({ queryKey: STUDENT_ONBOARDING_STATUS_QUERY_KEY }),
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
        eyebrow="STUDENT APPLICATION"
        title="Apply to Cool Nerdz."
        intro="Seven short steps. Your courses open once your application has been reviewed and approved."
        outro="An admin reads what you sent — your school, your ID, your video and your commitment. We'll email you the decision, and your courses open the moment you're approved."
        icon={GraduationCap}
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
              field — a guardian, a qualifying document. */}
          {errors.step && (
            <div
              role="alert"
              className="mb-6 flex items-start gap-3 rounded-xl border border-cn-p-bad-bg bg-cn-p-bad-bg p-4"
            >
              <AlertCircle className="mt-0.5 h-4 w-4 shrink-0 text-cn-p-bad" />
              <p className="text-sm leading-relaxed font-light text-cn-p-ink">
                {errors.step}
              </p>
            </div>
          )}

          {activeStep.key === "PROFILE" && (
            <StudentProfileStep
              form={form}
              errors={errors}
              onChange={updateField}
              disabled={isBusy}
              isMinor={isMinor}
            />
          )}
          {activeStep.key === "EDUCATION" && (
            <StudentEducationStep
              form={form}
              errors={errors}
              onChange={updateField}
              disabled={isBusy}
            />
          )}
          {activeStep.key === "GOALS" && (
            <StudentGoalsStep
              form={form}
              errors={errors}
              onChange={updateField}
              disabled={isBusy}
            />
          )}
          {activeStep.key === "GUARDIAN" && (
            <StudentGuardianStep
              guardians={application.guardians}
              queryKey={queryKey}
              disabled={isBusy}
              isMinor={isMinor}
              studentEmail={application.student?.email}
              diditEnabled={diditEnabled}
              consentAccepted={form.guardian_consent_accepted}
              consentError={errors.guardian_consent_accepted}
              onConsentChange={(value) =>
                updateField("guardian_consent_accepted", value)
              }
            />
          )}
          {activeStep.key === "DOCUMENTS" && diditEnabled && !isMinor && (
            <DiditVerifyPanel
              status={application.didit_status}
              disabled={isBusy}
              title="Verify your ID"
              description="Use your phone or webcam. Photograph your government ID, then take a selfie. Children are not asked for an ID."
              onUpdated={() => queryClient.invalidateQueries({ queryKey })}
            />
          )}
          {activeStep.key === "DOCUMENTS" && !(diditEnabled && !isMinor) && (
            <StudentDocumentsStep
              documents={application.documents}
              queryKey={queryKey}
              disabled={isBusy}
              isMinor={isMinor}
            />
          )}
          {activeStep.key === "VERIFICATION" && (
            <StudentVerificationStep
              form={form}
              errors={errors}
              onChange={updateField}
              onFileSelected={handleVideoSelected}
              onStillCapture={setPendingFaceStill}
              onRemoveFile={handleRemoveVideo}
              uploadedVideoUrl={removeVideo ? null : application.verification_video_url}
              uploadedVideoName={application.verification_video_name}
              pendingFile={pendingVideo}
              verificationCode={application.verification_code}
              studentName={application.student?.name}
              isMinor={isMinor}
              disabled={isBusy}
              skipFaceScan={diditEnabled && !isMinor}
              cameraLocked={adultCameraLocked}
              cameraLockedHint={
                isCheckingIdSides
                  ? "Checking that your ID front and back are the same card…"
                  : evidence.qualifyingCount < 1
                    ? "Go back and upload the front and back of your ID first. The camera stays closed until both sides are on your application."
                    : "Front and back must be the same ID card before the camera opens. Go back and upload both sides of one card."
              }
            />
          )}
          {activeStep.key === "REVIEW" && (
            <StudentReviewSubmitStep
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
            <ArrowLeft className="h-3.5 w-3.5" />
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
                  <Loader2 className="h-3.5 w-3.5 animate-spin" />
                  Saving...
                </>
              ) : (
                <>
                  Save and continue
                  <ArrowRight className="h-3.5 w-3.5" />
                </>
              )}
            </button>
          )}
        </div>
      </div>
    </div>
  );
}

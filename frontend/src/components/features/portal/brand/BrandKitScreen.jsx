"use client";

import { useEffect, useState } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { AlertCircle, RotateCcw } from "lucide-react";
import {
  createBrandKit,
  getLatestBrandKit,
  shareBrandKit,
  startSponsorMatches,
  validateBrandKit,
} from "@/services/brandValidatorService";
import { useBrandKit } from "@/hooks/student/useBrandKit";
import { kitFieldErrors, kitStage, stepWithError } from "@/lib/brandKit";
import { getApiErrorMessage } from "@/lib/apiErrors";
import { toastError, toastSuccess } from "@/lib/toast";
import Loader from "@/components/ui/Loader";
import PortalCard from "../shell/PortalCard";
import { PortalButton } from "../shell/PortalUI";
import BrandKitHistoryList from "./BrandKitHistoryList";
import BrandKitProgressPanel from "./BrandKitProgressPanel";
import BrandKitResult from "./BrandKitResult";
import BrandKitWizard from "./BrandKitWizard";

/**
 * The "build me a kit" half of the Brand Validator.
 *
 * Owns the one piece of state the screen turns on: `activeKitId`. `null` means
 * the wizard, an id means that kit — kept separate from the latest-kit query
 * so "edit my answers and rebuild" can go back to the form without throwing
 * away the kit that is already built.
 *
 * Everything the screen polls comes from one query (`useBrandKit`): the kit,
 * its review and its sponsor shortlist all travel in that payload, so there is
 * one clock rather than three.
 */
export default function BrandKitScreen() {
  const queryClient = useQueryClient();
  const [activeKitId, setActiveKitId] = useState(null);
  const [hasRestored, setHasRestored] = useState(false);
  const [draftAnswers, setDraftAnswers] = useState(null);
  const [fieldErrors, setFieldErrors] = useState({});
  const [wizardStepId, setWizardStepId] = useState(null);

  const { data: latest, isLoading: isLoadingLatest } = useQuery({
    queryKey: ["brand-kit", "latest"],
    queryFn: async () => {
      const response = await getLatestBrandKit();
      return response?.data || null;
    },
  });

  // On mount, pick up whatever the student left behind — a kit to read, or a
  // build still running after a refresh or a tab change.
  useEffect(() => {
    if (hasRestored || isLoadingLatest) return;
    if (latest?.id) {
      setActiveKitId(latest.id);
      setDraftAnswers(latest.answers || null);
    }
    setHasRestored(true);
  }, [hasRestored, isLoadingLatest, latest]);

  const { data: kit, isLoading: isLoadingKit } = useBrandKit(activeKitId);

  const refreshKit = (id) => {
    queryClient.invalidateQueries({ queryKey: ["brand-kit", id] });
    queryClient.invalidateQueries({ queryKey: ["brand-kit", "latest"] });
    queryClient.invalidateQueries({ queryKey: ["brand-kits"] });
  };

  const buildMutation = useMutation({ mutationFn: (answers) => createBrandKit(answers) });
  const validateMutation = useMutation({ mutationFn: (id) => validateBrandKit(id) });
  const matchMutation = useMutation({ mutationFn: (id) => startSponsorMatches(id) });
  const shareMutation = useMutation({
    mutationFn: ({ id, message }) => shareBrandKit(id, message),
  });

  const handleBuild = async (answers) => {
    setDraftAnswers(answers);
    setFieldErrors({});
    try {
      const response = await buildMutation.mutateAsync(answers);
      const created = response?.data;
      if (created?.id) {
        // Seed the cache so the progress panel renders immediately instead of
        // flashing a loader while the first poll lands.
        queryClient.setQueryData(["brand-kit", created.id], created);
        setActiveKitId(created.id);
      }
      toastSuccess("Building your media kit.");
      refreshKit(created?.id);
    } catch (error) {
      const errors = kitFieldErrors(error);
      if (Object.keys(errors).length > 0) {
        setFieldErrors(errors);
        // The rejected field may be three steps back; a message on a step
        // nobody can see is a form that silently refuses to submit.
        const steps = queryClient.getQueryData(["brand-kit-questions"])?.steps || [];
        setWizardStepId(stepWithError(steps, errors));
        toastError("Some answers need another look.");
        return;
      }
      toastError(getApiErrorMessage(error, "Unable to build your kit."));
    }
  };

  const handleValidate = async () => {
    try {
      await validateMutation.mutateAsync(activeKitId);
      toastSuccess("Reviewing your kit.");
      refreshKit(activeKitId);
    } catch (error) {
      toastError(getApiErrorMessage(error, "Unable to start the review."));
    }
  };

  const handleStartMatching = async () => {
    try {
      await matchMutation.mutateAsync(activeKitId);
      toastSuccess("Finding the businesses that fit your kit.");
      refreshKit(activeKitId);
    } catch (error) {
      toastError(getApiErrorMessage(error, "Unable to find sponsor matches."));
    }
  };

  const handleShare = async (message) => {
    try {
      await shareMutation.mutateAsync({ id: activeKitId, message });
      toastSuccess("Your kit is with the team.");
      refreshKit(activeKitId);
    } catch (error) {
      toastError(getApiErrorMessage(error, "Unable to share your kit."));
    }
  };

  const handleRebuild = () => {
    setDraftAnswers(kit?.answers || draftAnswers);
    setFieldErrors({});
    setWizardStepId(null);
    setActiveKitId(null);
  };

  const handleOpenKit = (id) => {
    setFieldErrors({});
    setActiveKitId(id);
  };

  const handleClearServerError = (key) =>
    setFieldErrors((current) => {
      if (!current[key]) return current;
      const { [key]: _removed, ...rest } = current;
      return rest;
    });

  if (isLoadingLatest && !hasRestored) {
    return (
      <PortalCard className="p-10">
        <Loader fullScreen={false} tone="cobalt" label="Loading your brand kit..." />
      </PortalCard>
    );
  }

  // `!kit` once the query has settled means the kit is gone — deleted
  // elsewhere, or a fetch that failed — and the form is the only safe place
  // to land, because everything below reads straight into the row.
  const showWizard = !activeKitId || (!isLoadingKit && !kit);

  if (showWizard) {
    return (
      <div className="grid items-start gap-6 xl:grid-cols-[minmax(0,2fr)_minmax(0,1fr)]">
        <div className="min-w-0">
          <BrandKitWizard
            initialAnswers={draftAnswers}
            serverErrors={fieldErrors}
            activeStepId={wizardStepId}
            onActiveStepChange={setWizardStepId}
            onClearServerError={handleClearServerError}
            onSubmit={handleBuild}
            isSubmitting={buildMutation.isPending}
          />
        </div>
        <BrandKitHistoryList onOpenKit={handleOpenKit} />
      </div>
    );
  }

  if (!kit) {
    return (
      <PortalCard className="p-10">
        <Loader fullScreen={false} tone="cobalt" label="Loading your brand kit..." />
      </PortalCard>
    );
  }

  const stage = kitStage(kit);

  if (stage === "building") {
    return <BrandKitProgressPanel />;
  }

  if (stage === "failed") {
    return (
      <PortalCard className="flex flex-col items-center gap-3 p-10 text-center">
        <span className="grid h-12 w-12 place-items-center rounded-cn-p-sm bg-cn-p-bad-bg text-cn-p-bad">
          <AlertCircle className="h-5 w-5" />
        </span>
        <h3 className="text-lg font-bold text-cn-p-ink">We couldn&apos;t build that kit</h3>
        <p className="max-w-sm text-sm leading-relaxed text-cn-p-ink-2">
          {kit.error_message || "Something went wrong while building your media kit."}
        </p>
        <PortalButton size="sm" onClick={handleRebuild}>
          <RotateCcw className="h-3.5 w-3.5" />
          Back to my answers
        </PortalButton>
      </PortalCard>
    );
  }

  return (
    <BrandKitResult
      kit={kit}
      onRebuild={handleRebuild}
      onValidate={handleValidate}
      isValidating={validateMutation.isPending}
      onStartMatching={handleStartMatching}
      isStartingMatches={matchMutation.isPending}
      onShare={handleShare}
      isSharing={shareMutation.isPending}
    />
  );
}

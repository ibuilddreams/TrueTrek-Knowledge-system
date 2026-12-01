"use client";

import { useState } from "react";
import { useMutation, useQueryClient } from "@tanstack/react-query";
import { Globe } from "lucide-react";
import {
  addTeachingPlatform,
  deleteTeachingPlatform,
  updateTeachingPlatform,
} from "@/services/teacherOnboardingService";
import { getApiErrorMessage } from "@/lib/apiErrors";
import { toastError, toastSuccess } from "@/lib/toast";
import { MAX_TEACHING_PLATFORMS } from "@/constants/teacherOnboarding";
import EmptyState from "@/components/ui/EmptyState";
import TeachingPlatformForm from "./TeachingPlatformForm";
import TeachingPlatformRow from "./TeachingPlatformRow";

/**
  * Step 3 — where the applicant teaches right now.
   *
   * Like the documents step and unlike the rest of the wizard, this one
   * writes as it goes rather than on Continue: each entry is its own request,
   * so there is nothing for the step save to batch. Every mutation
   * invalidates the application query, which is what this list and the review
   * step's checklist both re-read.
   */
export default function TeachingStep({ platforms = [], queryKey, disabled }) {
  const queryClient = useQueryClient();
  const [savingId, setSavingId] = useState(null);
  const [deletingId, setDeletingId] = useState(null);

  const invalidate = () => queryClient.invalidateQueries({ queryKey });

  const addMutation = useMutation({ mutationFn: addTeachingPlatform });
  const updateMutation = useMutation({
    mutationFn: ({ id, payload }) => updateTeachingPlatform(id, payload),
  });
  const deleteMutation = useMutation({ mutationFn: deleteTeachingPlatform });

  const handleAdd = async (payload) => {
    try {
      await addMutation.mutateAsync(payload);
      await invalidate();
      toastSuccess("Added.");
      return true;
    } catch (error) {
      toastError(getApiErrorMessage(error, "Unable to add that one."));
      return false;
    }
  };

  const handleToggleCurrent = async (platform) => {
    setSavingId(platform.id);
    try {
      await updateMutation.mutateAsync({
        id: platform.id,
        payload: { is_current: !platform.is_current },
      });
      await invalidate();
    } catch (error) {
      toastError(getApiErrorMessage(error, "Unable to save that change."));
    } finally {
      setSavingId(null);
    }
  };

  const handleDelete = async (platform) => {
    setDeletingId(platform.id);
    try {
      await deleteMutation.mutateAsync(platform.id);
      await invalidate();
      toastSuccess("Removed.");
    } catch (error) {
      toastError(getApiErrorMessage(error, "Unable to remove that one."));
    } finally {
      setDeletingId(null);
    }
  };

  const isFull = platforms.length >= MAX_TEACHING_PLATFORMS;

  return (
    <div className="space-y-5">
      <p className="text-sm text-cn-p-ink-2 font-light leading-relaxed">
        Tell us where you teach today — your Udemy or Skillshare profile, a YouTube channel,
        a school, a college, or your own tutoring practice. This is the part of your
        application the review team can look at for themselves, so at least one is required
        and online profiles need a link.
      </p>

      {platforms.length > 0 ? (
        <ul className="space-y-3">
          {platforms.map((platform) => (
            <TeachingPlatformRow
              key={platform.id}
              platform={platform}
              onToggleCurrent={handleToggleCurrent}
              onDelete={handleDelete}
              isSaving={savingId === platform.id}
              isDeleting={deletingId === platform.id}
            />
          ))}
        </ul>
      ) : (
        <EmptyState
          tone="portal"
          icon={Globe}
          label="Nowhere added yet."
          description="Add the first place you teach below."
          compact
        />
      )}

      {isFull ? (
        <p className="text-xs text-cn-p-ink-2 text-center p-4 bg-cn-p-page border border-cn-p-line rounded-xl">
          You have reached the limit of {MAX_TEACHING_PLATFORMS}. Remove one to add another.
        </p>
      ) : (
        <TeachingPlatformForm
          onAdd={handleAdd}
          isAdding={addMutation.isPending}
          disabled={disabled}
        />
      )}
    </div>
  );
}

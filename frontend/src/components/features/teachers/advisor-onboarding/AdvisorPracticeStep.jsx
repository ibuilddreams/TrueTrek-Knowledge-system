"use client";

import { useState } from "react";
import { useMutation, useQueryClient } from "@tanstack/react-query";
import { Building2 } from "lucide-react";
import {
  addAdvisorPractice,
  deleteAdvisorPractice,
  updateAdvisorPractice,
} from "@/services/advisorOnboardingService";
import { getApiErrorMessage } from "@/lib/apiErrors";
import { toastError, toastSuccess } from "@/lib/toast";
import { MAX_PRACTICES } from "@/constants/advisorOnboarding";
import EmptyState from "@/components/ui/EmptyState";
import AdvisorPracticeForm from "./AdvisorPracticeForm";
import AdvisorPracticeRow from "./AdvisorPracticeRow";

/**
 * Step 3 — where the applicant practises right now.
 *
 * Like the documents step and unlike the rest of the wizard, this one writes
 * as it goes rather than on Continue: each entry is its own request, so there
 * is nothing for the step save to batch. Every mutation invalidates the
 * application query, which is what this list and the review step's checklist
 * both re-read.
 */
export default function AdvisorPracticeStep({ practices = [], queryKey, disabled }) {
  const queryClient = useQueryClient();
  const [savingId, setSavingId] = useState(null);
  const [deletingId, setDeletingId] = useState(null);

  const invalidate = () => queryClient.invalidateQueries({ queryKey });

  const addMutation = useMutation({ mutationFn: addAdvisorPractice });
  const updateMutation = useMutation({
    mutationFn: ({ id, payload }) => updateAdvisorPractice(id, payload),
  });
  const deleteMutation = useMutation({ mutationFn: deleteAdvisorPractice });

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

  const handleToggleCurrent = async (practice) => {
    setSavingId(practice.id);
    try {
      await updateMutation.mutateAsync({
        id: practice.id,
        payload: { is_current: !practice.is_current },
      });
      await invalidate();
    } catch (error) {
      toastError(getApiErrorMessage(error, "Unable to save that change."));
    } finally {
      setSavingId(null);
    }
  };

  const handleDelete = async (practice) => {
    setDeletingId(practice.id);
    try {
      await deleteMutation.mutateAsync(practice.id);
      await invalidate();
      toastSuccess("Removed.");
    } catch (error) {
      toastError(getApiErrorMessage(error, "Unable to remove that one."));
    } finally {
      setDeletingId(null);
    }
  };

  const isFull = practices.length >= MAX_PRACTICES;

  return (
    <div className="space-y-5">
      <p className="text-sm leading-relaxed font-light text-cn-p-ink-2">
        Tell us where you work today — your firm, your own practice, the company you are
        at, a club or a board you sit on. This is the part of your application the review
        team can check for themselves, so at least one is required and{" "}
        <strong className="font-semibold text-cn-p-ink">
          every entry needs either a link or a registration number
        </strong>
        .
      </p>

      {practices.length > 0 ? (
        <ul className="space-y-3">
          {practices.map((practice) => (
            <AdvisorPracticeRow
              key={practice.id}
              practice={practice}
              onToggleCurrent={handleToggleCurrent}
              onDelete={handleDelete}
              isSaving={savingId === practice.id}
              isDeleting={deletingId === practice.id}
            />
          ))}
        </ul>
      ) : (
        <EmptyState
          tone="portal"
          icon={Building2}
          label="Nowhere added yet."
          description="Add the first place you practise below."
          compact
        />
      )}

      {isFull ? (
        <p className="rounded-xl border border-cn-p-line bg-cn-p-page p-4 text-center text-xs text-cn-p-ink-2">
          You have reached the limit of {MAX_PRACTICES}. Remove one to add another.
        </p>
      ) : (
        <AdvisorPracticeForm
          onAdd={handleAdd}
          isAdding={addMutation.isPending}
          disabled={disabled}
        />
      )}
    </div>
  );
}

"use client";

import { useState } from "react";
import { useMutation, useQueryClient } from "@tanstack/react-query";
import { ChevronDown, ChevronUp, Check, Layers3, Pencil, Plus, Trash2, X } from "lucide-react";
import ConfirmDialog from "@/components/ui/ConfirmDialog";
import {
  createPathwayTier,
  deletePathwayTier,
  reorderPathwayTiers,
  updatePathwayTier,
} from "@/services/pathwaysService";
import { getApiErrorMessage } from "@/lib/apiErrors";
import { toastError, toastSuccess } from "@/lib/toast";

// The bands inside one pathway — the middle level of Pathway > Tier > Course,
// managed from inside "Manage pathway courses" rather than from a tab of its
// own, because a tier only means anything beside the courses it holds.
//
// Not to be confused with Admin → Tiers, which is the `tiers` app: that one
// groups whole pathways into the unlock ladder and has its own screen.
//
// Reordering is up/down buttons rather than drag: there are rarely more than
// four bands, and the course list below already owns the drag gesture — two
// drag targets in one dialog is one too many.
export default function PathwayTiersPanel({ pathwayId, tiers = [], isLoading = false }) {
  const queryClient = useQueryClient();

  const [isAdding, setIsAdding] = useState(false);
  const [draft, setDraft] = useState({ name: "", focus_area: "" });
  const [editingId, setEditingId] = useState(null);
  const [editDraft, setEditDraft] = useState({ name: "", focus_area: "" });
  const [deletingTier, setDeletingTier] = useState(null);

  function refresh() {
    queryClient.invalidateQueries({ queryKey: ["pathway", pathwayId] });
    queryClient.invalidateQueries({ queryKey: ["pathways"] });
  }

  const createMutation = useMutation({
    mutationFn: (payload) => createPathwayTier(pathwayId, payload),
    onSuccess: (response) => {
      refresh();
      toastSuccess(response?.message || "Tier created successfully.");
      setDraft({ name: "", focus_area: "" });
      setIsAdding(false);
    },
    onError: (error) => toastError(getApiErrorMessage(error, "Unable to create tier.")),
  });

  const updateMutation = useMutation({
    mutationFn: ({ tierId, payload }) => updatePathwayTier(pathwayId, tierId, payload),
    onSuccess: (response) => {
      refresh();
      toastSuccess(response?.message || "Tier updated successfully.");
      setEditingId(null);
    },
    onError: (error) => toastError(getApiErrorMessage(error, "Unable to update tier.")),
  });

  const deleteMutation = useMutation({
    mutationFn: (tierId) => deletePathwayTier(pathwayId, tierId),
    onSuccess: (response) => {
      refresh();
      // The server says how many courses stayed behind, because "delete the
      // tier" and "delete its courses" are very different things.
      toastSuccess(response?.message || "Tier deleted.");
      setDeletingTier(null);
    },
    onError: (error) => toastError(getApiErrorMessage(error, "Unable to delete tier.")),
  });

  const reorderMutation = useMutation({
    mutationFn: (entries) => reorderPathwayTiers(pathwayId, entries),
    onSuccess: () => refresh(),
    onError: (error) => toastError(getApiErrorMessage(error, "Unable to reorder tiers.")),
  });

  function move(index, direction) {
    const next = [...tiers];
    const target = index + direction;
    if (target < 0 || target >= next.length) return;
    [next[index], next[target]] = [next[target], next[index]];
    reorderMutation.mutate(
      next.map((tier, position) => ({ pathwaytier_id: tier.id, order: position + 1 }))
    );
  }

  function startEditing(tier) {
    setEditingId(tier.id);
    setEditDraft({ name: tier.name || "", focus_area: tier.focus_area || "" });
  }

  const fieldClass =
    "w-full px-3 py-2 text-sm rounded-lg border border-cn-p-line bg-cn-p-page text-cn-p-ink placeholder:text-cn-p-ink-2 focus:outline-none focus:ring-2 focus:ring-cn-p-accent";
  const iconButtonClass =
    "w-7 h-7 flex items-center justify-center rounded-lg border border-cn-p-line text-cn-p-ink-2 hover:bg-cn-p-soft disabled:opacity-40 disabled:cursor-not-allowed transition cursor-pointer";

  return (
    <div>
      <div className="flex items-center justify-between mb-2">
        <p className="text-xs font-sans text-cn-p-ink-2 font-medium">
          Tiers in this pathway
        </p>
        {!isAdding && (
          <button
            type="button"
            onClick={() => setIsAdding(true)}
            className="flex items-center gap-1.5 text-[11px] font-semibold text-cn-p-accent hover:underline cursor-pointer"
          >
            <Plus className="w-3.5 h-3.5" />
            Add tier
          </button>
        )}
      </div>

      {isAdding && (
        <div className="mb-3 p-3 rounded-xl border border-cn-p-line bg-cn-p-page space-y-2">
          <input
            autoFocus
            value={draft.name}
            onChange={(event) => setDraft({ ...draft, name: event.target.value })}
            placeholder="Tier name — e.g. Tier 1: Foundations"
            className={fieldClass}
          />
          <input
            value={draft.focus_area}
            onChange={(event) => setDraft({ ...draft, focus_area: event.target.value })}
            placeholder="Focus area (optional) — e.g. Self-Mastery & Core Philosophy"
            className={fieldClass}
          />
          <div className="flex items-center gap-2">
            <button
              type="button"
              disabled={!draft.name.trim() || createMutation.isPending}
              onClick={() => createMutation.mutate(draft)}
              className="px-3 py-2 bg-cn-p-accent hover:bg-cn-p-accent-hover disabled:opacity-60 disabled:cursor-not-allowed text-white text-xs font-semibold rounded-lg transition cursor-pointer"
            >
              {createMutation.isPending ? "Adding..." : "Add tier"}
            </button>
            <button
              type="button"
              onClick={() => {
                setIsAdding(false);
                setDraft({ name: "", focus_area: "" });
              }}
              className="px-3 py-2 text-xs font-semibold text-cn-p-ink-2 hover:text-cn-p-ink transition cursor-pointer"
            >
              Cancel
            </button>
          </div>
        </div>
      )}

      {!isLoading && tiers.length === 0 && !isAdding && (
        <p className="text-xs font-light text-cn-p-ink-2 py-4 px-3 rounded-xl border border-dashed border-cn-p-line">
          This pathway has no tiers yet. Its courses show as one flat list until
          you add one.
        </p>
      )}

      {tiers.length > 0 && (
        <ul className="space-y-2">
          {tiers.map((tier, index) => (
            <li
              key={tier.id}
              className="flex items-start gap-3 p-3 rounded-xl border border-cn-p-line bg-cn-p-card"
            >
              <div className="w-9 h-9 rounded-lg bg-cn-p-soft border border-cn-p-soft text-cn-p-soft-ink flex items-center justify-center shrink-0">
                <Layers3 className="w-4 h-4" />
              </div>

              {editingId === tier.id ? (
                <div className="min-w-0 flex-1 space-y-2">
                  <input
                    autoFocus
                    value={editDraft.name}
                    onChange={(event) =>
                      setEditDraft({ ...editDraft, name: event.target.value })
                    }
                    placeholder="Tier name"
                    className={fieldClass}
                  />
                  <input
                    value={editDraft.focus_area}
                    onChange={(event) =>
                      setEditDraft({ ...editDraft, focus_area: event.target.value })
                    }
                    placeholder="Focus area (optional)"
                    className={fieldClass}
                  />
                </div>
              ) : (
                <div className="min-w-0 flex-1">
                  <p className="text-sm font-semibold text-cn-p-ink truncate">{tier.name}</p>
                  <p className="text-[11px] text-cn-p-ink-2 mt-0.5">
                    {tier.focus_area ? `${tier.focus_area} · ` : ""}
                    {tier.course_count} course{tier.course_count === 1 ? "" : "s"}
                  </p>
                </div>
              )}

              <div className="flex items-center gap-1.5 shrink-0">
                {editingId === tier.id ? (
                  <>
                    <button
                      type="button"
                      title="Save tier"
                      aria-label="Save tier"
                      disabled={!editDraft.name.trim() || updateMutation.isPending}
                      onClick={() =>
                        updateMutation.mutate({ tierId: tier.id, payload: editDraft })
                      }
                      className={iconButtonClass}
                    >
                      <Check className="w-3.5 h-3.5" />
                    </button>
                    <button
                      type="button"
                      title="Cancel"
                      aria-label="Cancel editing tier"
                      onClick={() => setEditingId(null)}
                      className={iconButtonClass}
                    >
                      <X className="w-3.5 h-3.5" />
                    </button>
                  </>
                ) : (
                  <>
                    <button
                      type="button"
                      title="Move tier up"
                      aria-label="Move tier up"
                      disabled={index === 0 || reorderMutation.isPending}
                      onClick={() => move(index, -1)}
                      className={iconButtonClass}
                    >
                      <ChevronUp className="w-3.5 h-3.5" />
                    </button>
                    <button
                      type="button"
                      title="Move tier down"
                      aria-label="Move tier down"
                      disabled={index === tiers.length - 1 || reorderMutation.isPending}
                      onClick={() => move(index, 1)}
                      className={iconButtonClass}
                    >
                      <ChevronDown className="w-3.5 h-3.5" />
                    </button>
                    <button
                      type="button"
                      title="Rename tier"
                      aria-label="Rename tier"
                      onClick={() => startEditing(tier)}
                      className={iconButtonClass}
                    >
                      <Pencil className="w-3.5 h-3.5" />
                    </button>
                    <button
                      type="button"
                      title="Delete tier"
                      aria-label="Delete tier"
                      onClick={() => setDeletingTier(tier)}
                      className="w-7 h-7 flex items-center justify-center rounded-lg border border-cn-p-line text-cn-p-bad hover:bg-cn-p-bad-bg transition cursor-pointer"
                    >
                      <Trash2 className="w-3.5 h-3.5" />
                    </button>
                  </>
                )}
              </div>
            </li>
          ))}
        </ul>
      )}

      <ConfirmDialog
        isOpen={Boolean(deletingTier)}
        onClose={() => setDeletingTier(null)}
        onConfirm={() => deleteMutation.mutate(deletingTier?.id)}
        isConfirming={deleteMutation.isPending}
        title="Delete tier"
        message={
          deletingTier?.course_count
            ? `Delete "${deletingTier?.name}"? Its ${deletingTier.course_count} course${
                deletingTier.course_count === 1 ? "" : "s"
              } stay in the pathway and become untiered.`
            : `Are you sure you want to delete "${deletingTier?.name}"?`
        }
        confirmLabel="Delete tier"
      />
    </div>
  );
}

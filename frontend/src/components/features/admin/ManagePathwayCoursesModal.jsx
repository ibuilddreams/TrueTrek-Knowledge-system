"use client";

import { useEffect, useMemo, useState } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import {
  DndContext,
  KeyboardSensor,
  PointerSensor,
  closestCenter,
  useSensor,
  useSensors,
} from "@dnd-kit/core";
import {
  SortableContext,
  arrayMove,
  sortableKeyboardCoordinates,
  verticalListSortingStrategy,
} from "@dnd-kit/sortable";
import { BookOpen, Layers, Plus } from "lucide-react";
import Modal from "@/components/ui/Modal";
import Loader from "@/components/ui/Loader";
import EmptyState from "@/components/ui/EmptyState";
import ConfirmDialog from "@/components/ui/ConfirmDialog";
import SearchableSelect from "@/components/ui/SearchableSelect";
import SortablePathwayCourseItem from "@/components/features/admin/SortablePathwayCourseItem";
import PathwayTiersPanel from "@/components/features/admin/PathwayTiersPanel";
import { getCourses } from "@/services/coursesService";
import {
  attachCourseToPathway,
  detachCourseFromPathway,
  getPathwayById,
  reorderPathwayCourses,
  setPathwayCourseTier,
} from "@/services/pathwaysService";
import { groupCoursesByTier } from "@/lib/pathwayTiers";
import { getApiErrorMessage } from "@/lib/apiErrors";
import { toastError, toastSuccess } from "@/lib/toast";

export default function ManagePathwayCoursesModal({ isOpen, onClose, pathway }) {
  const pathwayId = pathway?.id;
  const queryClient = useQueryClient();

  const [selectedCourseId, setSelectedCourseId] = useState("");
  const [selectedTierId, setSelectedTierId] = useState("");
  const [localCourseOrderIds, setLocalCourseOrderIds] = useState(null);
  const [detachingCourse, setDetachingCourse] = useState(null);

  const dndSensors = useSensors(
    useSensor(PointerSensor, { activationConstraint: { distance: 5 } }),
    useSensor(KeyboardSensor, { coordinateGetter: sortableKeyboardCoordinates })
  );

  const pathwayDetailQuery = useQuery({
    queryKey: ["pathway", pathwayId],
    queryFn: async () => {
      const response = await getPathwayById(pathwayId);
      return response?.data || null;
    },
    enabled: isOpen && Boolean(pathwayId),
  });

  const coursesQuery = useQuery({
    queryKey: ["courses", "pathwayPicker"],
    queryFn: async () => {
      const response = await getCourses({ pageSize: 100 });
      return response?.data?.results || [];
    },
    enabled: isOpen,
  });

  const attachedCourses = pathwayDetailQuery.data?.courses || [];
  // The bands inside this pathway (Pathway > Tier > Course). Deliberately
  // `pathway_tiers` and not `tiers`: the latter is on the same payload and
  // means the `tiers` app's ladder rungs this pathway hangs from.
  const pathwayTiers = pathwayDetailQuery.data?.pathway_tiers || [];
  const allCourses = coursesQuery.data || [];

  useEffect(() => {
    if (!isOpen) return;
    setSelectedCourseId("");
    setSelectedTierId("");
    setLocalCourseOrderIds(null);
    setDetachingCourse(null);
  }, [isOpen, pathwayId]);

  const attachMutation = useMutation({
    mutationFn: ({ courseId, tierId }) =>
      attachCourseToPathway(pathwayId, courseId, tierId),
    onSuccess: (response) => {
      queryClient.invalidateQueries({ queryKey: ["pathway", pathwayId] });
      queryClient.invalidateQueries({ queryKey: ["pathways"] });
      toastSuccess(response?.message || "Course attached successfully.");
      setSelectedCourseId("");
    },
    onError: (error) => {
      toastError(getApiErrorMessage(error, "Unable to attach course."));
    },
  });

  const detachMutation = useMutation({
    mutationFn: (courseId) => detachCourseFromPathway(pathwayId, courseId),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["pathway", pathwayId] });
      queryClient.invalidateQueries({ queryKey: ["pathways"] });
      toastSuccess("Course detached successfully.");
      setDetachingCourse(null);
    },
    onError: (error) => {
      toastError(getApiErrorMessage(error, "Unable to detach course."));
    },
  });

  // Moving a course between bands is two writes, and they have to happen in
  // this order: the tier first, then a full reorder that makes each band's
  // courses contiguous again and puts the moved course at the end of its new
  // one. `order` stays pathway-wide and unique, so a partial rewrite would
  // collide with the index — the reorder endpoint takes the whole list.
  const moveTierMutation = useMutation({
    mutationFn: async ({ pathwayCourse, tierId }) => {
      await setPathwayCourseTier(pathwayId, pathwayCourse.id, tierId);
      const regrouped = groupCoursesByTier(
        attachedCourses.map((entry) =>
          entry.id === pathwayCourse.id ? { ...entry, tier: tierId } : entry
        ),
        pathwayTiers
      );
      const flat = regrouped.flatMap((group) => {
        // The moved course goes last in the band it was just put into,
        // which is where an admin who just filed it expects to find it.
        const others = group.courses.filter((entry) => entry.id !== pathwayCourse.id);
        const moved = group.courses.filter((entry) => entry.id === pathwayCourse.id);
        return [...others, ...moved];
      });
      return reorderPathwayCourses(
        pathwayId,
        flat.map((entry, index) => ({ pathwaycourse_id: entry.id, order: index + 1 }))
      );
    },
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["pathway", pathwayId] });
      queryClient.invalidateQueries({ queryKey: ["pathways"] });
      setLocalCourseOrderIds(null);
      toastSuccess("Course moved successfully.");
    },
    onError: (error) => {
      toastError(getApiErrorMessage(error, "Unable to move this course."));
    },
  });

  const reorderMutation = useMutation({
    mutationFn: (entries) => reorderPathwayCourses(pathwayId, entries),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["pathway", pathwayId] });
    },
    onError: (error) => {
      toastError(getApiErrorMessage(error, "Unable to reorder courses."));
    },
  });

  const displayCourses = useMemo(() => {
    if (!localCourseOrderIds) return attachedCourses;
    const currentIds = attachedCourses.map((pc) => pc.id);
    const sameSet =
      localCourseOrderIds.length === currentIds.length &&
      localCourseOrderIds.every((id) => currentIds.includes(id));
    if (!sameSet) return attachedCourses;
    const pathwayCourseById = new Map(attachedCourses.map((pc) => [pc.id, pc]));
    return localCourseOrderIds.map((id) => pathwayCourseById.get(id));
  }, [attachedCourses, localCourseOrderIds]);

  // The flat list drawn under the bands it belongs to. The server already
  // sorts `courses` band-first, so grouping here only has to split it.
  const displayGroups = useMemo(
    () => groupCoursesByTier(displayCourses, pathwayTiers),
    [displayCourses, pathwayTiers]
  );

  const availableCourseOptions = useMemo(() => {
    const attachedCourseIds = new Set(attachedCourses.map((pc) => pc.course?.id));
    return allCourses
      .filter((course) => !attachedCourseIds.has(course.id))
      .map((course) => ({
        value: course.id,
        label: course.code ? `${course.title} (${course.code})` : course.title,
      }));
  }, [allCourses, attachedCourses]);

  const handleDragEnd = (event) => {
    const { active, over } = event;
    if (!over || active.id === over.id) return;

    // A drag reorders *within* one band. Crossing a band boundary is refused
    // rather than guessed at: it would have to mean both "move to that tier"
    // and "take that position", and the tier picker on the row is the
    // unambiguous way to say the first.
    const groupOf = (id) =>
      displayGroups.find((group) => group.courses.some((entry) => entry.id === id));
    const fromGroup = groupOf(active.id);
    const toGroup = groupOf(over.id);
    if (!fromGroup || !toGroup || fromGroup.key !== toGroup.key) return;

    const groupIds = fromGroup.courses.map((entry) => entry.id);
    const oldIndex = groupIds.indexOf(active.id);
    const newIndex = groupIds.indexOf(over.id);
    if (oldIndex === -1 || newIndex === -1) return;
    const movedIds = arrayMove(groupIds, oldIndex, newIndex);

    // `order` is pathway-wide and uniquely indexed, so the whole list is
    // resent with this band's new sequence spliced into it.
    const newOrderIds = displayGroups.flatMap((group) =>
      group.key === fromGroup.key ? movedIds : group.courses.map((entry) => entry.id)
    );
    setLocalCourseOrderIds(newOrderIds);

    const payload = newOrderIds.map((id, index) => ({ pathwaycourse_id: id, order: index + 1 }));
    reorderMutation.mutate(payload);
  };

  const handleAttach = () => {
    if (!selectedCourseId) return;
    // Attaching straight into the band the admin picked, so a course does not
    // have to be filed in a second step. "No tier" is a real answer and is
    // what every attachment did before tiers existed.
    attachMutation.mutate({
      courseId: selectedCourseId,
      tierId: selectedTierId ? Number(selectedTierId) : null,
    });
  };

  const handleDetachConfirm = async () => {
    if (!detachingCourse) return;
    detachMutation.mutate(detachingCourse.course?.id);
  };

  const handleClose = () => {
    onClose();
  };

  const isLoading = pathwayDetailQuery.isLoading;

  return (
    <Modal
      isOpen={isOpen}
      onClose={handleClose}
      icon={Layers}
      title="Manage pathway structure"
      subtitle={
        pathway?.name
          ? `Tiers and the courses inside them — ${pathway.name}`
          : "Tiers and the courses inside them"
      }
      maxWidth="max-w-2xl"
    >
      <div className="space-y-5">
        <PathwayTiersPanel
          pathwayId={pathwayId}
          tiers={pathwayTiers}
          isLoading={isLoading}
        />

        <div className="flex flex-col sm:flex-row sm:items-end gap-3">
          <div className="flex-1 min-w-0">
            <SearchableSelect tone="cobalt" size="lg"
              label="Add a course"
              placeholder="Select a course to attach"
              searchPlaceholder="Search courses..."
              options={availableCourseOptions}
              value={selectedCourseId}
              onChange={setSelectedCourseId}
              loading={coursesQuery.isLoading}
              disabled={attachMutation.isPending}
              emptyLabel="No more courses available to attach."
            />
          </div>
          {pathwayTiers.length > 0 && (
            <div className="sm:w-48 shrink-0">
              <label
                htmlFor="pathway-attach-tier"
                className="block text-xs font-sans text-cn-p-ink-2 mb-2 font-medium"
              >
                Into tier
              </label>
              <select
                id="pathway-attach-tier"
                value={selectedTierId}
                onChange={(event) => setSelectedTierId(event.target.value)}
                disabled={attachMutation.isPending}
                className="w-full px-3 py-3 text-sm rounded-cn-p-sm border border-cn-p-line bg-cn-p-page text-cn-p-ink disabled:opacity-60 cursor-pointer"
              >
                <option value="">No tier</option>
                {pathwayTiers.map((tier) => (
                  <option key={tier.id} value={tier.id}>
                    {tier.name}
                  </option>
                ))}
              </select>
            </div>
          )}
          <button
            type="button"
            onClick={handleAttach}
            disabled={!selectedCourseId || attachMutation.isPending}
            className="px-4 py-3 bg-cn-p-accent hover:bg-cn-p-accent-hover disabled:opacity-60 disabled:cursor-not-allowed text-white text-sm font-semibold rounded-cn-p-sm transition-all flex items-center justify-center gap-2 shrink-0"
          >
            <Plus className="w-4 h-4" />
            {attachMutation.isPending ? "Attaching..." : "Attach"}
          </button>
        </div>

        <div>
          <p className="text-xs font-sans text-cn-p-ink-2 mb-2 font-medium">
            Attached courses, by tier
          </p>

          {isLoading ? (
            <Loader tone="cobalt" fullScreen={false} label="Loading courses..." />
          ) : displayCourses.length === 0 ? (
            <EmptyState tone="portal" size="lg"
              icon={BookOpen}
              label="No courses attached yet."
              description="Use the picker above to attach a course to this pathway."
            />
          ) : (
            <DndContext sensors={dndSensors} collisionDetection={closestCenter} onDragEnd={handleDragEnd}>
              <div className="space-y-4">
                {displayGroups.map((group) => (
                  <div key={group.key}>
                    {group.label && (
                      <div className="mb-2 flex flex-wrap items-baseline justify-between gap-x-3 gap-y-1">
                        <p className="text-xs font-semibold text-cn-p-ink">{group.label}</p>
                        <span className="text-[11px] font-light text-cn-p-ink-2">
                          {group.courses.length} course{group.courses.length === 1 ? "" : "s"}
                        </span>
                      </div>
                    )}
                    {group.courses.length === 0 ? (
                      <p className="text-[11px] font-light text-cn-p-ink-2 py-3 px-3 rounded-xl border border-dashed border-cn-p-line">
                        No courses in this tier yet.
                      </p>
                    ) : (
                      <SortableContext
                        items={group.courses.map((pc) => pc.id)}
                        strategy={verticalListSortingStrategy}
                      >
                        <ul className="space-y-2">
                          {group.courses.map((pathwayCourse) => (
                            <SortablePathwayCourseItem
                              key={pathwayCourse.id}
                              pathwayCourse={pathwayCourse}
                              onDetach={setDetachingCourse}
                              tiers={pathwayTiers}
                              isMoving={moveTierMutation.isPending}
                              onChangeTier={(entry, tierId) =>
                                moveTierMutation.mutate({ pathwayCourse: entry, tierId })
                              }
                            />
                          ))}
                        </ul>
                      </SortableContext>
                    )}
                  </div>
                ))}
              </div>
            </DndContext>
          )}
        </div>
      </div>

      <ConfirmDialog
        isOpen={Boolean(detachingCourse)}
        onClose={() => setDetachingCourse(null)}
        onConfirm={handleDetachConfirm}
        isConfirming={detachMutation.isPending}
        title="Detach course"
        message={`Are you sure you want to detach "${detachingCourse?.course?.title}" from this pathway?`}
        confirmLabel="Detach"
      />
    </Modal>
  );
}

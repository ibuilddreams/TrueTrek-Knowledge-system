"use client";

import { useSortable } from "@dnd-kit/sortable";
import { CSS } from "@dnd-kit/utilities";
import { BookOpen, GripVertical, Trash2 } from "lucide-react";
import StatusBadge from "@/components/ui/StatusBadge";
import { formatAmount } from "@/lib/adminFormatters";

export default function SortablePathwayCourseItem({
  pathwayCourse,
  onDetach,
  // The pathway's own tiers, offered as a picker on each row. Moving a course
  // between bands is a one-row change, which is why it is a select rather
  // than a drag — dragging across a group boundary would have to mean both
  // "change tier" and "change position", and reads as neither.
  tiers = [],
  onChangeTier,
  isMoving = false,
}) {
  const { attributes, listeners, setNodeRef, transform, transition, isDragging } = useSortable({
    id: pathwayCourse.id,
  });

  const style = {
    transform: CSS.Transform.toString(transform),
    transition,
  };

  const course = pathwayCourse.course;

  return (
    <li
      ref={setNodeRef}
      style={style}
      className={`flex items-center gap-3 p-3 rounded-xl border border-cn-p-line bg-cn-p-card ${ isDragging ? "z-10 shadow-lg opacity-90" : "" }`}
    >
      <span
        {...attributes}
        {...listeners}
        className="text-cn-p-ink-2 cursor-grab shrink-0 touch-none"
        title="Drag to reorder"
        aria-hidden="true"
      >
        <GripVertical className="w-4 h-4" />
      </span>
      <div className="w-9 h-9 rounded-lg bg-cn-p-soft border border-cn-p-soft text-cn-p-soft-ink flex items-center justify-center shrink-0 overflow-hidden">
        {course?.image ? (
          <img src={course.image} alt="" className="w-full h-full object-cover" />
        ) : (
          <BookOpen className="w-4 h-4" />
        )}
      </div>
      <div className="min-w-0 flex-1">
        <div className="flex items-center gap-2">
          <p className="text-sm font-semibold text-cn-p-ink truncate">{course?.title}</p>
          {course?.status && <StatusBadge tone="cobalt" size="lg" status={course.status} />}
        </div>
        <p className="text-[11px] text-cn-p-ink-2 mt-0.5">
          {course?.code ? `${course.code} · ` : ""}
          {formatAmount(course?.amount)} · Order {pathwayCourse.order}
        </p>
      </div>
      <div className="flex items-center gap-1.5 shrink-0">
        {tiers.length > 0 && onChangeTier && (
          <select
            value={pathwayCourse.tier ?? ""}
            onChange={(event) =>
              onChangeTier(pathwayCourse, event.target.value ? Number(event.target.value) : null)
            }
            disabled={isMoving}
            aria-label={`Tier for ${course?.title || "this course"}`}
            title="Move this course to another tier"
            className="max-w-[9rem] px-2 py-1.5 text-[11px] font-medium rounded-lg border border-cn-p-line bg-cn-p-page text-cn-p-ink disabled:opacity-60 cursor-pointer"
          >
            <option value="">No tier</option>
            {tiers.map((tier) => (
              <option key={tier.id} value={tier.id}>
                {tier.name}
              </option>
            ))}
          </select>
        )}
        <button
          type="button"
          onClick={() => onDetach(pathwayCourse)}
          title="Detach course"
          aria-label="Detach course"
          className="w-7 h-7 flex items-center justify-center rounded-lg border border-cn-p-line text-cn-p-bad hover:bg-cn-p-bad-bg transition cursor-pointer"
        >
          <Trash2 className="w-3.5 h-3.5" />
        </button>
      </div>
    </li>
  );
}

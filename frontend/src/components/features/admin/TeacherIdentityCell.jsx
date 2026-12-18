"use client";

import AdvisorAvatar from "@/components/ui/AdvisorAvatar";
import Tooltip from "@/components/ui/Tooltip";

/**
 * A teacher's face, name and (when flagged) advisor chip in one table cell.
 *
 * Matches `AdvisorIdentityCell`: photograph through `AdvisorAvatar` so a
 * teacher with no portrait renders their initial in the same box instead of
 * a blank name. The initial comes from the account's display name — the same
 * name they signed up / log in with — falling back to username then email.
 */
export default function TeacherIdentityCell({ teacher }) {
  const name =
    teacher.full_name || teacher.username || teacher.email || "Teacher";

  return (
    <span className="flex items-center gap-3">
      <AdvisorAvatar
        name={name}
        src={teacher.avatar}
        className="h-9 w-9 flex-none rounded-full object-cover text-sm"
        fallbackClassName="bg-cn-p-soft text-cn-p-soft-ink"
      />
      <span className="min-w-0 inline-flex items-center gap-2">
        <span className="truncate font-semibold text-cn-p-ink">{name}</span>
        {teacher.is_advisor && (
          // An advisor is a teacher account carrying `is_advisor`, not a
          // fourth role — so the chip has to say what the extra capability
          // actually is, or it reads as a second kind of teacher.
          <Tooltip label="Also on the advisory council: students can book one-to-one meetings with this teacher and message them for advice.">
            <span className="shrink-0 px-2 py-0.5 rounded-full bg-cn-p-soft text-cn-p-accent text-[10px]">
              Advisor
            </span>
          </Tooltip>
        )}
      </span>
    </span>
  );
}

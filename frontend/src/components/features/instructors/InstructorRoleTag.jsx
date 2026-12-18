const ROLE_LABELS = {
  Teacher: "Teacher",
  Expert: "Expert",
  Both: "Both",
};

/**
 * Public chip on expert / instructor profiles: Teacher, Expert, or Both.
 *
 * Comes from the API as `profile_role` (teacher role + `is_advisor`). Same
 * wording on the homepage card and the instructor page so they never disagree.
 */
export default function InstructorRoleTag({
  role,
  tone = "paper",
  className = "",
}) {
  const label = ROLE_LABELS[role] || ROLE_LABELS.Teacher;
  const onInk = tone === "ink";

  return (
    <span
      className={[
        "inline-flex items-center rounded-cn-sm px-2.5 py-1 text-[11px] font-semibold tracking-[0.06em] uppercase",
        onInk
          ? "border border-white/25 bg-white/10 text-cn-on-ink"
          : "border border-cn-rule bg-cn-paper-2 text-cn-accent",
        className,
      ]
        .filter(Boolean)
        .join(" ")}
    >
      {label}
    </span>
  );
}

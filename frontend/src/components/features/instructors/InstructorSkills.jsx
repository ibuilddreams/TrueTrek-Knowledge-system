// "Skills I teach": the card that overlaps the hero's bottom edge, in the
// cobalt design's white-on-ink treatment. Hidden when the instructor hasn't
// listed any.
export default function InstructorSkills({ skills }) {
  if (!skills?.length) return null;

  return (
    <section
      aria-labelledby="instructor-skills-heading"
      className="relative z-10 -mt-12 rounded-cn-lg border border-cn-rule bg-white p-6 shadow-cn-3 md:-mt-14 md:p-8"
    >
      <h2
        id="instructor-skills-heading"
        className="text-center text-cn-xs font-semibold tracking-[0.2em] text-cn-muted uppercase"
      >
        Skills I teach
      </h2>
      <ul className="m-0 mt-5 flex list-none flex-wrap justify-center gap-2.5 p-0">
        {skills.map((skill) => (
          <li
            key={skill}
            className="rounded-full border border-cn-rule bg-cn-paper-2 px-4 py-2 text-cn-sm font-medium text-cn-ink"
          >
            {skill}
          </li>
        ))}
      </ul>
    </section>
  );
}

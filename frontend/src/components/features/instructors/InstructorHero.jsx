import Link from "next/link";
import { BookOpen, Star, Users } from "lucide-react";
import AdvisorAvatar from "@/components/ui/AdvisorAvatar";
import { pluralize } from "@/lib/courseOutline";
import { ROUTES } from "@/constants/routes";
import InstructorRoleTag from "./InstructorRoleTag";
import InstructorSocialLinks from "./InstructorSocialLinks";

function Stat({ icon: Icon, children }) {
  return (
    <li className="flex items-center gap-1.5">
      <Icon
        className="h-4 w-4 flex-none text-cn-accent-soft"
        strokeWidth={1.9}
        aria-hidden="true"
      />
      {children}
    </li>
  );
}

// The top of the instructor page: name, headline, headline numbers, links and
// photograph, on the cobalt design's ink band.
//
// It is the same band `/courses/<slug>` opens with (`CourseDetailHero`), and
// deliberately so — an instructor page is reached from a course page and from
// the homepage's expert strip, and a visitor crossing between them should not
// feel they have left the site. The skills card below overlaps its bottom edge.
export default function InstructorHero({ instructor }) {
  const { stats } = instructor;

  return (
    <header className="bg-cn-ink py-14 text-cn-on-ink md:py-16">
      <div className="cn-container grid grid-cols-1 items-center gap-10 md:grid-cols-[minmax(0,1fr)_auto] md:gap-14">
        <div className="grid min-w-0 gap-4">
          <nav
            aria-label="Breadcrumb"
            className="flex flex-wrap items-center gap-2 text-cn-sm font-semibold text-cn-on-ink-2"
          >
            <Link
              href={ROUTES.CURRICULUM}
              className="text-cn-accent-soft no-underline hover:underline"
            >
              Curriculum
            </Link>
            <span aria-hidden="true">/</span>
            <span>Instructor</span>
          </nav>

          <div className="flex flex-wrap items-center gap-3">
            <h1 className="text-[clamp(2rem,2.4vw_+_1rem,3.25rem)] leading-[1.08] font-extrabold tracking-[-0.03em] text-balance text-cn-on-ink">
              {instructor.name}
            </h1>
            <InstructorRoleTag role={instructor.profile_role} tone="ink" />
          </div>

          {instructor.headline && (
            <p className="max-w-[52ch] text-cn-lg leading-[1.55] text-cn-on-ink-2">
              {instructor.headline}
            </p>
          )}

          <ul className="m-0 flex list-none flex-wrap items-center gap-x-6 gap-y-3 p-0 text-cn-sm text-cn-on-ink-2">
            <Stat icon={BookOpen}>{pluralize(stats.courses, "course")}</Stat>
            {stats.students > 0 && (
              <Stat icon={Users}>{pluralize(stats.students, "learner")}</Stat>
            )}
            {stats.rating != null && (
              <Stat icon={Star}>
                <span className="font-semibold text-cn-on-ink">
                  {stats.rating.toFixed(1)}
                </span>
                <span>({pluralize(stats.reviews, "review")})</span>
              </Stat>
            )}
          </ul>

          <InstructorSocialLinks instructor={instructor} tone="ink" />
        </div>

        {/* The same 4:5 portrait the homepage's expert card shows, so the face
            a visitor clicked is the face that greets them here. */}
        <AdvisorAvatar
          name={instructor.name}
          src={instructor.avatar}
          className="aspect-[4/5] w-40 shrink-0 justify-self-start rounded-cn-lg object-cover object-[50%_22%] shadow-cn-3 md:w-56 md:justify-self-end lg:w-64"
          fallbackClassName="bg-[linear-gradient(135deg,var(--color-cn-paper-3),var(--color-cn-paper-4)_60%,var(--color-cn-accent-soft))] text-[clamp(3rem,6vw,5rem)] leading-none tracking-[-0.03em] text-white"
        />
      </div>
    </header>
  );
}

"use client";

import Link from "next/link";
import { ArrowRight, BookOpen, Star, Users } from "lucide-react";
import AdvisorAvatar from "@/components/ui/AdvisorAvatar";
import InstructorRoleTag from "@/components/features/instructors/InstructorRoleTag";
import { pluralize } from "@/lib/courseOutline";
import { ROUTES } from "@/constants/routes";

// One headline number under a teacher's name. The three it prints, and the
// conditions each appears under, are `InstructorHero`'s — this card is a
// preview of that page, so the two must not disagree about which figures a
// teacher is introduced by.
function ExpertStat({ icon: Icon, children }) {
  return (
    <span className="inline-flex items-center gap-1.5 text-cn-xs text-cn-muted">
      <Icon className="h-3.5 w-3.5 shrink-0 text-cn-accent" aria-hidden="true" />
      {children}
    </span>
  );
}

/**
 * A teacher's public profile as a card, linking to the profile itself.
 *
 * Everything on it is already public: it comes from `/instructors/public/`,
 * which serves the same fields `/instructors/<id>` does and no contact detail
 * of any kind. So the card is readable signed out, which is the point — it is
 * shown to visitors who have no account yet.
 *
 * The photograph goes through `AdvisorAvatar` because that is this app's one
 * "a face, or an initial where no photograph exists" component, not because
 * the person is an advisor — a teacher with no photo uploaded yet must get the
 * same lettered tile rather than a broken image frame.
 */
export default function ExpertCard({ instructor, index = 0 }) {
  const stats = instructor.stats || {};

  return (
    <Link
      href={`${ROUTES.INSTRUCTORS}/${instructor.id}`}
      data-cn-reveal
      // The reveal is staggered down the row rather than firing as one block,
      // which is the motion every other cobalt grid on this page uses.
      style={{ "--cn-d": index % 4 }}
      className="cn-reveal group flex flex-col overflow-hidden rounded-cn-lg border border-cn-rule bg-white shadow-cn-1 transition-[transform,box-shadow,border-color] duration-300 ease-cn-out hover:-translate-y-1 hover:border-cn-rule-strong hover:shadow-cn-3"
    >
      <AdvisorAvatar
        name={instructor.name}
        src={instructor.avatar}
        // Portrait rather than square, cropped a little above centre: a head
        // sits in the top third of most photographs, and dead-centre cover
        // crops foreheads.
        //
        // The height cap applies to the one-column phone layout only, where a
        // 4:5 box on a full-width card is taller than the card's own text and
        // eight of them turn one section into half the page. From `sm:` up the
        // columns are narrow enough that the ratio never reaches it.
        className="aspect-[4/5] max-h-[320px] w-full object-cover object-[50%_22%] transition-transform duration-700 ease-cn-out group-hover:scale-[1.04] sm:max-h-none"
        fallbackClassName="bg-[linear-gradient(135deg,var(--color-cn-paper-3),var(--color-cn-paper-4)_60%,var(--color-cn-accent-soft))] text-[clamp(2.5rem,5vw,3.25rem)] leading-none tracking-[-0.03em] text-white"
      />

      <div className="flex flex-1 flex-col p-5">
        <div className="flex flex-wrap items-center gap-2">
          <h3 className="text-cn-lg font-bold tracking-[-0.02em] text-cn-ink">
            {instructor.name}
          </h3>
          <InstructorRoleTag role={instructor.profile_role} />
        </div>
        {instructor.headline && (
          <p className="mt-1.5 line-clamp-2 text-cn-sm text-cn-muted">
            {instructor.headline}
          </p>
        )}

        <div className="mt-auto pt-5">
          <div className="flex flex-wrap items-center gap-x-3 gap-y-1.5 border-t border-cn-rule pt-4">
            <ExpertStat icon={BookOpen}>
              {pluralize(stats.courses || 0, "course")}
            </ExpertStat>
            {stats.students > 0 && (
              <ExpertStat icon={Users}>
                {pluralize(stats.students, "learner")}
              </ExpertStat>
            )}
            {stats.rating != null && (
              <ExpertStat icon={Star}>
                <span className="font-semibold text-cn-ink">
                  {stats.rating.toFixed(1)}
                </span>
                <span>({stats.reviews})</span>
              </ExpertStat>
            )}
          </div>

          <span className="mt-4 inline-flex items-center gap-1.5 text-cn-xs font-semibold tracking-[0.08em] text-cn-accent uppercase">
            View profile
            <ArrowRight
              className="h-3.5 w-3.5 transition-transform duration-300 ease-cn-out group-hover:translate-x-1"
              aria-hidden="true"
            />
          </span>
        </div>
      </div>
    </Link>
  );
}

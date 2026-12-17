"use client";

import {
  BookOpen,
  CalendarCheck,
  Gift,
  MessageCircle,
  Video,
} from "lucide-react";
import { useAuth } from "@/hooks/useAuth";
import PortalCard from "@/components/features/portal/shell/PortalCard";

/**
 * The student dashboard for somebody whose application has not been decided.
 *
 * It exists for the reason `DashboardTab`'s `AwaitingApprovalDashboard` does:
 * **every figure on the real dashboard is built from courses, assignments and
 * streaks that an unapproved account has none of**, so the ordinary screen is
 * a wall of zeros under a banner explaining them. Worse, its headings —
 * "Continue learning", "Due this week" — read as things the student is behind
 * on, which is the opposite of true: nothing here is waiting on them.
 *
 * So this says **what opens** rather than what is missing, and names the two
 * surfaces that stay open meanwhile (`STUDENT_PENDING_APPROVAL_SLUGS`). It
 * takes no data and makes no request — there is nothing to fetch for an
 * account with no enrolments, and a spinner over an empty state is a second
 * way of saying the same thing.
 *
 * The accent welcome matches the approved dashboard / advisor invite hero so
 * login still greets them by name while they wait. `StudentApplicationBanner`
 * above this is what says where the review has got to; this does not repeat that.
 */
export default function AwaitingApprovalDashboard() {
  const { user } = useAuth();
  const studentFirstName = (user?.name || "").trim().split(" ")[0] || "";

  const opens = [
    {
      icon: BookOpen,
      title: "Your courses",
      text: "Pick a pathway, start your first course, and work through it at your own pace.",
    },
    {
      icon: CalendarCheck,
      title: "The daily drill and quests",
      text: "A scenario a day and real-world tasks to go and do — this is where your streak and your points come from.",
    },
    {
      icon: Video,
      title: "Live classes",
      text: "Your teachers' video classrooms, with the recording and written-up notes afterwards.",
    },
    {
      icon: MessageCircle,
      title: "Advisors and the war room",
      text: "Ask a question, book a meeting, and talk to everyone else working through the same pathway.",
    },
    {
      icon: Gift,
      title: "Rewards",
      text: "What your points buy once you have earned some.",
    },
  ];

  return (
    <div className="grid gap-5">
      {/* Same hero shape as the enrolled StudentDashboard (before courses unlock). */}
      <PortalCard tone="accent" className="relative overflow-hidden p-8">
        <p className="text-xs font-bold tracking-[0.12em] text-white uppercase">
          Welcome back{studentFirstName ? `, ${studentFirstName}` : ""}
        </p>
        <h2 className="mt-2 max-w-[22ch] text-[32px] leading-[1.12] font-extrabold tracking-[-0.02em] text-white">
          Your courses open as soon as you are approved.
        </h2>
        <p className="mt-3 max-w-[46ch] text-white/80">
          Nothing here is waiting on you — a reviewer is reading your
          application. Messages and your profile stay open in the meantime.
        </p>
      </PortalCard>

      <PortalCard className="p-8 sm:p-10">
        <h3 className="text-base font-bold tracking-[-0.01em] text-cn-p-ink">
          What opens when you are approved
        </h3>
        <p className="mt-1 max-w-[58ch] text-sm leading-relaxed font-light text-cn-p-ink-2">
          Everything on the full dashboard comes from courses you have joined,
          so there is nothing to fill in yet. This is what unlocks with the
          decision.
        </p>

        <div className="mt-6 grid gap-3 sm:grid-cols-2">
          {opens.map((item) => (
            <div
              key={item.title}
              className="flex items-start gap-3 rounded-xl border border-cn-p-line bg-cn-p-page p-4"
            >
              <span className="grid h-9 w-9 flex-none place-items-center rounded-lg border border-cn-p-line bg-cn-p-card text-cn-p-accent">
                <item.icon className="h-[18px] w-[18px]" />
              </span>
              <div className="min-w-0">
                <p className="text-[13px] font-semibold text-cn-p-ink">
                  {item.title}
                </p>
                <p className="mt-0.5 text-xs leading-relaxed font-light text-cn-p-ink-2">
                  {item.text}
                </p>
              </div>
            </div>
          ))}
        </div>
      </PortalCard>
    </div>
  );
}

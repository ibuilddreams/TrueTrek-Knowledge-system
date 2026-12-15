"use client";

import { useMutation, useQueryClient } from "@tanstack/react-query";
import {
  BadgeCheck,
  Building2,
  CalendarClock,
  FileText,
  Handshake,
  Loader2,
  ShieldCheck,
  Video,
} from "lucide-react";
import { startMyAdvisorApplication } from "@/services/advisorOnboardingService";
import { getApiErrorMessage } from "@/lib/apiErrors";
import { toastError } from "@/lib/toast";
import { useAuth } from "@/hooks/useAuth";
import { SAFEGUARDING_COMMITMENTS } from "@/constants/advisorOnboarding";
import PortalCard from "@/components/features/portal/shell/PortalCard";
import { PortalButton } from "@/components/features/portal/shell/PortalUI";
import {
  ADVISOR_APPLICATION_QUERY_KEY,
  ADVISOR_ONBOARDING_STATUS_QUERY_KEY,
} from "./queryKeys";

/**
 * What a teacher who has never applied is asked before anything is created.
 *
 * It is a page rather than a button on its own because an advisory seat is
 * not the same job as teaching, and somebody should be able to decide against
 * it without having started an application: an advisor sits alone on video
 * with one young person and answers questions about their money, their
 * contracts, their health or their family. So this says what the seat is, what
 * the six steps will ask for — the four kinds of evidence, which are
 * the part people need notice of, since a licence and a recorded video are not
 * things anybody has to hand — and, in full, the way of working they will be
 * asked to commit to. The commitments are printed here rather than left to the
 * step that asks for them so that nobody reaches them for the first time five
 * steps in, having already filled the rest of it out.
 *
 * Pressing the button is the only thing that creates a row, and creating one
 * takes nothing away: an existing teacher's application gates nothing
 * (`AdvisorOnboarding.Origin`), so their courses, their classes and the rest of
 * this portal carry on exactly as they are while it is read, and a refusal
 * leaves them as they were.
 */
export default function AdvisorApplicationInvite() {
  const queryClient = useQueryClient();
  const { user } = useAuth();
  const rawFirstName = (user?.name || "").trim().split(" ")[0] || "";
  const teacherFirstName = rawFirstName
    ? rawFirstName.charAt(0).toUpperCase() + rawFirstName.slice(1)
    : "";

  const startMutation = useMutation({
    mutationFn: startMyAdvisorApplication,
    onSuccess: async () => {
      // Both: the application query is what the wizard renders from, and the
      // status query is what the rail and this screen's own branch read. One
      // without the other leaves the screen a poll behind what just happened.
      await Promise.all([
        queryClient.invalidateQueries({ queryKey: ADVISOR_APPLICATION_QUERY_KEY }),
        queryClient.invalidateQueries({ queryKey: ADVISOR_ONBOARDING_STATUS_QUERY_KEY }),
      ]);
    },
    onError: (error) => {
      toastError(
        getApiErrorMessage(error, "Unable to start your advisor application."),
      );
    },
  });

  return (
    <div className="space-y-6">
      {/* Same accent hero band as the teacher dashboard welcome. */}
      <PortalCard tone="accent" className="p-8">
        <p className="text-[32px] leading-[1.2] font-extrabold tracking-[-0.02em] text-white sm:text-[36px]">
          Welcome{teacherFirstName ? `, ${teacherFirstName}` : ""}
        </p>
        <h2 className="mt-2 text-[22px] leading-[1.25] font-bold tracking-[-0.015em] text-white sm:text-[26px]">
          Earn extra money as an advisor
        </h2>
        <p className="mt-2 max-w-[58ch] text-white/80">
          Serve as an advisor and answer student questions for a certain number
          of hours a day.
        </p>
      </PortalCard>

      <PortalCard className="overflow-hidden">
        <div className="flex flex-col gap-5 p-6 sm:flex-row sm:items-start sm:p-8">
          <span className="grid h-14 w-14 flex-none place-items-center rounded-cn-p-sm bg-cn-p-soft text-cn-p-soft-ink">
            <Handshake aria-hidden="true" className="h-6 w-6" />
          </span>
          <div className="min-w-0 flex-1">
            <h2 className="text-xl font-bold tracking-[-0.015em] text-cn-p-ink sm:text-2xl">
              Take a seat on the advisory council
            </h2>
            <p className="mt-2 max-w-[68ch] text-sm leading-relaxed font-light text-cn-p-ink-2">
              Advisors answer students’ questions and meet them one to one on
              video — about contracts and NIL, money, health, school, a career
              after sport. It is a different job from teaching a course: there
              is no curriculum and no roster, just a student with a question
              that matters to them and an hour of your time a month, or as much
              as you want to give.
            </p>
            <p className="mt-3 max-w-[68ch] text-sm leading-relaxed font-light text-cn-p-ink-2">
              Applying changes nothing about your teaching. Your courses, your
              classes and the rest of this portal carry on exactly as they are
              while an admin reads it, and if it isn’t approved you are left
              where you started.
            </p>

            <div className="mt-6">
              <PortalButton
                onClick={() => startMutation.mutate()}
                disabled={startMutation.isPending}
              >
                {startMutation.isPending ? (
                  <>
                    <Loader2 aria-hidden="true" className="h-4 w-4 animate-spin" />
                    Starting...
                  </>
                ) : (
                  <>
                    Start my application
                    <Handshake aria-hidden="true" className="h-4 w-4" />
                  </>
                )}
              </PortalButton>
              <p className="mt-2.5 text-xs font-light text-cn-p-ink-2">
                Six steps, saved as you go. You can stop part-way and come back
                to it from this tab.
              </p>
            </div>
          </div>
        </div>
      </PortalCard>

      <PortalCard className="p-6 sm:p-8">
        <h3 className="text-base font-bold tracking-[-0.01em] text-cn-p-ink">
          What you’ll be asked for
        </h3>
        <p className="mt-1 max-w-[68ch] text-sm font-light text-cn-p-ink-2">
          Worth knowing before you start — two of these are not things most
          people have to hand.
        </p>

        <ul className="mt-5 grid list-none gap-4 p-0 sm:grid-cols-2">
          {REQUIREMENTS.map(({ icon: Icon, title, body }) => (
            <li
              key={title}
              className="flex gap-3 rounded-cn-p-sm border border-cn-p-line bg-cn-p-page p-4"
            >
              <span className="grid h-9 w-9 flex-none place-items-center rounded-cn-p-sm bg-cn-p-soft text-cn-p-soft-ink">
                <Icon aria-hidden="true" className="h-[18px] w-[18px]" />
              </span>
              <span className="min-w-0">
                <b className="block text-sm font-semibold text-cn-p-ink">{title}</b>
                <span className="mt-1 block text-[13px] leading-relaxed font-light text-cn-p-ink-2">
                  {body}
                </span>
              </span>
            </li>
          ))}
        </ul>
      </PortalCard>

      <PortalCard className="p-6 sm:p-8">
        <div className="flex items-start gap-3">
          <span className="grid h-9 w-9 flex-none place-items-center rounded-cn-p-sm bg-cn-p-soft text-cn-p-soft-ink">
            <ShieldCheck aria-hidden="true" className="h-[18px] w-[18px]" />
          </span>
          <div className="min-w-0">
            <h3 className="text-base font-bold tracking-[-0.01em] text-cn-p-ink">
              How advisors work with young people
            </h3>
            <p className="mt-1 max-w-[68ch] text-sm font-light text-cn-p-ink-2">
              The last step asks you to commit to these in your own name. They
              are here so you read them now rather than at the end.
            </p>
          </div>
        </div>

        <ul className="mt-5 grid list-none gap-3 p-0">
          {SAFEGUARDING_COMMITMENTS.map((commitment) => (
            <li key={commitment} className="flex gap-3">
              <BadgeCheck
                aria-hidden="true"
                className="mt-0.5 h-4 w-4 flex-none text-cn-p-accent"
              />
              <span className="text-[13px] leading-relaxed font-light text-cn-p-ink-2">
                {commitment}
              </span>
            </li>
          ))}
        </ul>
      </PortalCard>
    </div>
  );
}

/**
 * The four kinds of evidence, in the order the wizard asks for them.
 *
 * Deliberately not derived from `ONBOARDING_STEPS`: that list is a contents
 * page for somebody already inside the application, while this one answers
 * "will I be able to finish this today" — which is why the video and the
 * licence get a sentence each and the two steps that are only typing are
 * folded into one line.
 */
const REQUIREMENTS = [
  {
    icon: FileText,
    title: "Your licence or your resume",
    body: "Either one. A professional registration a regulator issued you, or a resume showing the work — a degree on its own doesn’t stand in for them. PDF, Word or a photo.",
  },
  {
    icon: Building2,
    title: "Somewhere you practice now",
    body: "Your firm, your own practice, the company you work for. Each one needs a page we can open or a registration number and who issued it, so a reviewer can check it.",
  },
  {
    icon: Video,
    title: "A short video of you",
    body: "Your own face, reading out a code we generate for your application. A phone is fine. There is no link option — the point is that it was recorded for this.",
  },
  {
    icon: CalendarClock,
    title: "A speciality, and your time",
    body: "Which seat you’re applying for, the questions you can take, how you’d answer a sixteen-year-old, and roughly how much time you can give.",
  },
];

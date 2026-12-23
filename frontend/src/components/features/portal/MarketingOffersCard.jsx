"use client";

import { useState } from "react";
import { useQuery, useQueryClient } from "@tanstack/react-query";
import { Check } from "lucide-react";
import { useAuth } from "@/hooks/useAuth";
import {
  getActivationCalendar,
  getMyMarketing,
  saveCoachContact,
  saveWeeklyTarget,
} from "@/services/marketingService";
import { ROUTES } from "@/constants/routes";
import { formatCoursePrice } from "@/lib/store";
import { getApiErrorMessage } from "@/lib/apiErrors";
import { toastError } from "@/lib/toast";
import PortalCard from "./shell/PortalCard";
import { PortalButton } from "./shell/PortalUI";

function StepMark({ done, number }) {
  if (done) {
    return (
      <span className="grid h-7 w-7 flex-none place-items-center rounded-full bg-cn-p-ok-bg text-cn-p-ok">
        <Check className="h-4 w-4" strokeWidth={2.4} />
      </span>
    );
  }
  return (
    <span className="grid h-7 w-7 flex-none place-items-center rounded-full bg-cn-p-soft text-xs font-bold text-cn-p-accent">
      {number}
    </span>
  );
}

export default function MarketingOffersCard() {
  const { user } = useAuth();
  const queryClient = useQueryClient();
  const firstName = (user?.name || "").trim().split(" ")[0] || "";
  const [coachEmail, setCoachEmail] = useState("");
  const [weeklyHours, setWeeklyHours] = useState("");
  const [editingGoal, setEditingGoal] = useState(false);
  const [savingCoach, setSavingCoach] = useState(false);
  const [savingHours, setSavingHours] = useState(false);
  const [coachSaved, setCoachSaved] = useState(false);
  const [copied, setCopied] = useState(false);
  const { data } = useQuery({
    queryKey: ["my-marketing"],
    queryFn: async () => (await getMyMarketing())?.data || null,
  });

  if (!data) return null;

  const activation = data.activation;
  const firstWeek = Boolean(activation?.in_first_week);
  const quizDone = Boolean(activation?.diagnostic_complete);
  const drillDone = Boolean(activation?.day1_drill_complete);
  const goalDone = activation?.weekly_hours != null;
  const stepsDone = [quizDone, drillDone, goalDone].filter(Boolean).length;
  const hoursValue =
    weeklyHours !== ""
      ? weeklyHours
      : activation?.weekly_hours != null
        ? String(activation.weekly_hours)
        : "";
  const passAmount = Number(data.referral_pass_amount || 0);

  const refresh = () => queryClient.invalidateQueries({ queryKey: ["my-marketing"] });

  const addToCalendar = async () => {
    try {
      const response = await getActivationCalendar();
      const url = response?.data?.google_url;
      if (!url) {
        toastError("Could not open the calendar.");
        return;
      }
      window.open(url, "_blank", "noopener,noreferrer");
    } catch (error) {
      toastError(getApiErrorMessage(error, "Could not open the calendar."));
    }
  };

  return (
    <div className="grid w-full grid-cols-1 gap-5 min-[720px]:grid-cols-2">
      {firstWeek && activation && (
        <PortalCard className="flex w-full flex-col p-5 min-[720px]:col-span-2">
          <h2 className="text-base font-bold tracking-[-0.01em] text-cn-p-ink">Get started</h2>
          <p className="mt-1 text-sm text-cn-p-ink-2">
            Welcome{firstName ? `, ${firstName}` : ""}. Let&apos;s get you started.
          </p>
          <p className="mt-3 text-[13px] font-semibold text-cn-p-accent">
            {stepsDone} of 3 steps done
          </p>
          <span className="mt-2 block h-1.5 w-full overflow-hidden rounded-full bg-cn-p-track">
            <span
              className="block h-full rounded-full bg-cn-p-accent"
              style={{ width: `${(stepsDone / 3) * 100}%` }}
            />
          </span>

          <ol className="mt-5 flex list-none flex-col gap-4 p-0">
            <li className="flex flex-col gap-3 min-[720px]:flex-row min-[720px]:items-center">
              <div className="flex min-w-0 flex-1 items-start gap-3">
                <StepMark done={quizDone} number="1" />
                <div className="min-w-0">
                  <p className="text-sm font-semibold text-cn-p-ink">Take the diagnostic quiz</p>
                  <p className="text-[13px] text-cn-p-muted">Your answer sets up Day 1.</p>
                </div>
              </div>
              {!quizDone && (
                <PortalButton as="link" href={`${ROUTES.PATHWAYS}/diagnostic`} className="w-full min-[720px]:w-auto">
                  Start quiz
                </PortalButton>
              )}
            </li>

            <li className="flex flex-col gap-3 min-[720px]:flex-row min-[720px]:items-center">
              <div className="flex min-w-0 flex-1 items-start gap-3">
                <StepMark done={drillDone} number="2" />
                <div className="min-w-0">
                  <p className="text-sm font-semibold text-cn-p-ink">Your Day 1 drill</p>
                  <p className="text-[13px] text-cn-p-muted">
                    {quizDone
                      ? drillDone
                        ? "Day 1 drill is done."
                        : "Your Day 1 drill is ready."
                      : "This shows up after the quiz."}
                  </p>
                </div>
              </div>
              {quizDone && !drillDone && (
                <PortalButton
                  as="link"
                  href={`${ROUTES.STUDENT_PORTAL}/daily`}
                  variant="sec"
                  className="w-full min-[720px]:w-auto"
                >
                  Open drill
                </PortalButton>
              )}
            </li>

            <li className="flex flex-col gap-3">
              <div className="flex items-start gap-3">
                <StepMark done={goalDone} number="3" />
                <div className="min-w-0 flex-1">
                  <p className="text-sm font-semibold text-cn-p-ink">Your weekly goal</p>
                  <p className="text-[13px] text-cn-p-muted">
                    {goalDone
                      ? `${activation.weekly_hours} hour${activation.weekly_hours === 1 ? "" : "s"} a week`
                      : "Set how many hours you want to study each week."}
                  </p>
                </div>
              </div>
              <div className="flex w-full flex-col gap-3 pl-0 min-[720px]:flex-row min-[720px]:flex-wrap min-[720px]:items-center min-[720px]:pl-10">
                {editingGoal || !goalDone ? (
                  <form
                    className="flex w-full flex-col gap-3 min-[720px]:w-auto min-[720px]:flex-row min-[720px]:items-center"
                    onSubmit={async (event) => {
                      event.preventDefault();
                      setSavingHours(true);
                      try {
                        await saveWeeklyTarget(Number(hoursValue));
                        setWeeklyHours("");
                        setEditingGoal(false);
                        await refresh();
                      } catch (error) {
                        toastError(getApiErrorMessage(error, "Could not save the weekly goal."));
                      } finally {
                        setSavingHours(false);
                      }
                    }}
                  >
                    <input
                      id="weekly-hours"
                      type="number"
                      min="1"
                      max="168"
                      inputMode="numeric"
                      aria-label="Weekly hours"
                      value={hoursValue}
                      onChange={(event) => setWeeklyHours(event.target.value)}
                      className="h-11 w-full rounded-cn-p-sm border border-cn-p-line px-3 min-[720px]:w-[160px]"
                    />
                    <PortalButton type="submit" disabled={savingHours || !hoursValue} className="w-full min-[720px]:w-auto">
                      Save
                    </PortalButton>
                  </form>
                ) : (
                  <PortalButton
                    variant="sec"
                    className="w-full min-[720px]:w-auto"
                    onClick={() => {
                      setWeeklyHours(String(activation.weekly_hours));
                      setEditingGoal(true);
                    }}
                  >
                    Edit
                  </PortalButton>
                )}
                <PortalButton variant="sec" className="w-full min-[720px]:w-auto" onClick={addToCalendar}>
                  Add to calendar
                </PortalButton>
              </div>
            </li>
          </ol>
        </PortalCard>
      )}

      {!firstWeek && data.upgrade_offer && (
        <PortalCard className="flex w-full flex-col p-5 min-[720px]:col-span-2">
          <h2 className="text-base font-bold tracking-[-0.01em] text-cn-p-ink">Keep going</h2>
          <p className="mt-2 text-sm text-cn-p-ink-2">
            {formatCoursePrice(data.upgrade_offer.credit_amount)} from your course can go toward{" "}
            {data.upgrade_offer.pathway}.
          </p>
          <PortalButton
            as="link"
            href={`${ROUTES.PATHWAYS}/${data.upgrade_offer.slug}`}
            className="mt-4 w-full min-[720px]:w-auto"
          >
            Upgrade to the pathway
          </PortalButton>
        </PortalCard>
      )}

      <PortalCard className="flex w-full flex-col p-5">
        <h2 className="text-base font-bold tracking-[-0.01em] text-cn-p-ink">Refer a friend</h2>
        <p className="mt-2 text-sm text-cn-p-ink-2">
          Give a friend ${passAmount.toFixed(0)} off a course. When they buy a pathway, you get credit.
        </p>
        <div className="mt-4 flex w-full flex-col gap-3 min-[720px]:flex-row min-[720px]:items-center">
          <p className="min-w-0 flex-1 break-all rounded-cn-p-sm bg-cn-p-page px-3 py-3 text-sm font-semibold text-cn-p-ink">
            {data.referral_code}
          </p>
          <PortalButton
            variant="sec"
            className="w-full min-[720px]:w-auto"
            onClick={async () => {
              try {
                await navigator.clipboard.writeText(data.referral_link || data.referral_code);
                setCopied(true);
              } catch {
                toastError("Could not copy the link.");
              }
            }}
          >
            Copy link
          </PortalButton>
        </div>
        {copied && <p className="mt-2 text-sm font-semibold text-cn-p-ok">Copied</p>}
      </PortalCard>

      <PortalCard className="flex w-full flex-col p-5">
        <h2 className="text-base font-bold tracking-[-0.01em] text-cn-p-ink">Progress updates</h2>
        <p className="mt-2 text-sm text-cn-p-ink-2">
          Send a weekly progress summary to your coach or parent.
        </p>
        <form
          className="mt-4 flex w-full flex-col gap-3 min-[720px]:flex-row min-[720px]:items-center"
          onSubmit={async (event) => {
            event.preventDefault();
            const email = (coachEmail || data.coach_email || "").trim();
            if (!email) {
              toastError("Enter a coach or parent email.");
              return;
            }
            setSavingCoach(true);
            setCoachSaved(false);
            try {
              await saveCoachContact({ coach_email: email });
              setCoachEmail(email);
              await refresh();
              setCoachSaved(true);
            } catch (error) {
              toastError(getApiErrorMessage(error, "Could not save the email."));
            } finally {
              setSavingCoach(false);
            }
          }}
        >
          <input
            id="coach-email"
            type="email"
            aria-label="Coach or parent email"
            placeholder="Coach or parent email"
            value={coachEmail || data.coach_email || ""}
            onChange={(event) => {
              setCoachEmail(event.target.value);
              setCoachSaved(false);
            }}
            className="h-11 w-full min-w-0 flex-1 rounded-cn-p-sm border border-cn-p-line px-3"
          />
          <PortalButton type="submit" disabled={savingCoach} className="w-full min-[720px]:w-auto">
            Save
          </PortalButton>
        </form>
        {coachSaved && <p className="mt-2 text-sm font-semibold text-cn-p-ok">Saved</p>}
      </PortalCard>

      {data.trial_lesson && (
        <PortalCard className="flex w-full flex-col p-5 min-[720px]:col-span-2">
          <h2 className="text-base font-bold tracking-[-0.01em] text-cn-p-ink">Try a lesson</h2>
          <p className="mt-2 text-sm text-cn-p-ink-2">
            Open one lesson from {data.trial_lesson.pathway} before you buy.
          </p>
          <PortalButton
            as="link"
            href={`${ROUTES.PATHWAYS}/trial`}
            className="mt-4 w-full min-[720px]:w-auto"
          >
            Open the trial lesson
          </PortalButton>
        </PortalCard>
      )}
    </div>
  );
}

"use client";

import { useState } from "react";
import { useQuery, useQueryClient } from "@tanstack/react-query";
import Link from "next/link";
import {
  getActivationCalendar,
  getMyMarketing,
  saveCoachContact,
} from "@/services/marketingService";
import { ROUTES } from "@/constants/routes";
import { formatCoursePrice } from "@/lib/store";
import PortalCard, { PortalCardHead } from "./shell/PortalCard";

function downloadCalendar(ics) {
  const blob = new Blob([ics], { type: "text/calendar" });
  const url = URL.createObjectURL(blob);
  const link = document.createElement("a");
  link.href = url;
  link.download = "cool-nerds-daily-drill.ics";
  link.click();
  URL.revokeObjectURL(url);
}

export default function MarketingOffersCard() {
  const queryClient = useQueryClient();
  const [coachEmail, setCoachEmail] = useState("");
  const { data } = useQuery({
    queryKey: ["my-marketing"],
    queryFn: async () => (await getMyMarketing())?.data || null,
  });

  if (!data) return null;

  return (
    <PortalCard className="flex flex-col">
      <PortalCardHead title="Offers" />
      <div className="flex flex-col gap-3 p-5 text-sm text-cn-p-ink">
        <p>
          Referral code <b>{data.referral_code}</b>
        </p>
        <p className="break-all text-cn-p-muted">{data.referral_link}</p>
        <p className="text-cn-p-muted">
          A friend can use it for one ${Number(data.referral_pass_amount).toFixed(0)} course.
          {data.referral_pass_available
            ? " Your own referral course pass is still unused."
            : ""}
        </p>
        {Number(data.credit_balance) > 0 && (
          <p>Account credit: {formatCoursePrice(data.credit_balance)}</p>
        )}
        {(data.vouchers || []).map((voucher) => (
          <p key={voucher.code}>
            {voucher.discount_percent}% off {voucher.target_pathway} with {voucher.code}.{" "}
            <Link
              href={`${ROUTES.PATHWAYS}/${voucher.target_slug}`}
              className="font-semibold text-cn-p-accent"
            >
              Open pathway
            </Link>
          </p>
        ))}
        {(data.credentials || []).map((credential) => (
          <p key={credential.code}>
            Pathway credential {credential.code} for {credential.pathway}.{" "}
            <Link href={`${ROUTES.STUDENT_PORTAL}/certificates`} className="font-semibold text-cn-p-accent">
              Print or share
            </Link>
          </p>
        ))}
        {data.mentor_addon && (
          <p>
            Your multi-pathway cart includes a Founding Advisor Review or live Q&A seat.{" "}
            <Link href={`${ROUTES.STUDENT_PORTAL}/advisor`} className="font-semibold text-cn-p-accent">
              Book advisor review
            </Link>
            {" · "}
            <Link href={`${ROUTES.STUDENT_PORTAL}/warroom-live`} className="font-semibold text-cn-p-accent">
              Live Q&A
            </Link>
          </p>
        )}
        {data.seasonal_sprint && (
          <p>
            {data.seasonal_sprint.name}: same sticker price, with a 30-day {data.seasonal_sprint.bundle.replaceAll("_", " ").toLowerCase()}.
            {data.seasonal_sprint.enrolled ? " You are in this sprint." : " Buying a pathway during the sprint adds you."}
            {data.seasonal_sprint.live_session_id ? (
              <>
                {" "}
                <Link href={`${ROUTES.STUDENT_PORTAL}/warroom-live`} className="font-semibold text-cn-p-accent">
                  Open the sprint live session
                </Link>
              </>
            ) : null}
          </p>
        )}
        {data.activation && (
          <div className="flex flex-col gap-1">
            <p>Day 1 Daily Drill is set. Weekly target: {data.activation.weekly_target}.</p>
            {!data.activation.diagnostic_complete && data.activation.diagnostic_available && (
              <Link href={`${ROUTES.PATHWAYS}/diagnostic`} className="font-semibold text-cn-p-accent">
                Take the diagnostic quiz
              </Link>
            )}
            <button
              type="button"
              className="self-start font-semibold text-cn-p-accent"
              onClick={async () => {
                const response = await getActivationCalendar();
                if (response?.data?.ics) downloadCalendar(response.data.ics);
              }}
            >
              Add calendar reminder
            </button>
          </div>
        )}
        {data.upgrade_offer && (
          <p>
            Course credit of {formatCoursePrice(data.upgrade_offer.credit_amount)} applies to {data.upgrade_offer.pathway}.{" "}
            <Link
              href={`${ROUTES.PATHWAYS}/${data.upgrade_offer.slug}`}
              className="font-semibold text-cn-p-accent"
            >
              Upgrade to the pathway
            </Link>
          </p>
        )}
        {data.trial_lesson && (
          <p>
            Your 1-lesson trial is open.{" "}
            <Link href={`${ROUTES.PATHWAYS}/trial`} className="font-semibold text-cn-p-accent">
              Open the trial lesson
            </Link>
          </p>
        )}
        {data.refresher_available && (
          <p>
            A 10-minute refresher drill is ready.{" "}
            <Link href={`${ROUTES.PATHWAYS}/refresher`} className="font-semibold text-cn-p-accent">
              Open the refresher drill
            </Link>
          </p>
        )}
        <form
          className="flex flex-col gap-2"
          onSubmit={async (event) => {
            event.preventDefault();
            await saveCoachContact({ coach_email: coachEmail || data.coach_email });
            queryClient.invalidateQueries({ queryKey: ["my-marketing"] });
          }}
        >
          <label className="text-cn-p-muted" htmlFor="coach-email">
            Coach email for the progress digest
          </label>
          <input
            id="coach-email"
            type="email"
            value={coachEmail || data.coach_email || ""}
            onChange={(event) => setCoachEmail(event.target.value)}
            className="rounded-lg border border-cn-p-line px-3 py-2"
          />
          <button type="submit" className="self-start font-semibold text-cn-p-accent">
            Save coach email
          </button>
        </form>
        {data.membership_status === "PAUSED" && (
          <p>Membership is paused. Resume it from pricing when you are ready.</p>
        )}
        {data.membership_status === "EXPIRED" && (
          <p>
            Membership ended.{" "}
            <Link href={ROUTES.PRICING} className="font-semibold text-cn-p-accent">
              Reactivate, switch to Personal, or choose a single course
            </Link>
          </p>
        )}
      </div>
    </PortalCard>
  );
}

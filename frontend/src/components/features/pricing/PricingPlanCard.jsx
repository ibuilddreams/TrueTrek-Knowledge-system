"use client";

import Link from "next/link";
import { Sparkles } from "lucide-react";
import { CN_BTN_PRIMARY, CN_BTN_SECONDARY } from "@/components/ui/cobaltStyles";
import { formatCoursePrice } from "@/lib/store";
import {
  BILLING_INTERVALS,
  planPrice,
  planPriceSuffix,
  planWasPrice,
  planYearlySaving,
} from "@/data/pricingPlans";
import { membershipCourseOfferText } from "@/data/membershipOffer";
import PlanTagBadge from "@/components/ui/PlanTagBadge";
import { useMembershipPurchase } from "@/hooks/useMembershipPurchase";
import SignInModal from "@/components/features/auth/SignInModal";
import { ROUTES } from "@/constants/routes";
import MembershipCheckoutModal from "./MembershipCheckoutModal";

function MembershipPlanAction({ plan, interval, selected }) {
  const purchase = useMembershipPurchase(plan, interval);
  const isLink = Boolean(purchase.href);
  const actionClass = selected ? CN_BTN_PRIMARY : CN_BTN_SECONDARY;

  return (
    <>
      {isLink ? (
        <Link
          href={purchase.href}
          className={`${actionClass} w-full no-underline`}
        >
          {purchase.label}
        </Link>
      ) : (
        <button
          type="button"
          onClick={purchase.act}
          disabled={purchase.isDisabled}
          className={`${actionClass} w-full`}
        >
          {purchase.label}
        </button>
      )}

      <SignInModal
        isOpen={purchase.isSignInOpen}
        onClose={purchase.closeSignIn}
        onSignedIn={purchase.closeSignIn}
        nextPath={ROUTES.PRICING}
        context={{
          eyebrow: "Sign in to subscribe",
          title: plan.name,
        }}
      />

      <MembershipCheckoutModal
        isOpen={purchase.isCheckoutOpen}
        plan={plan}
        interval={interval}
        price={purchase.price}
        isSubmitting={purchase.isSubmitting}
        onClose={purchase.closeCheckout}
        onConfirm={purchase.confirmCheckout}
      />

      {purchase.canPause && (
        <button
          type="button"
          onClick={purchase.pause}
          disabled={purchase.isPausing}
          className="text-center text-cn-xs font-semibold text-cn-muted underline-offset-2 hover:text-cn-ink hover:underline disabled:opacity-60"
        >
          {purchase.isPausing ? "Pausing…" : "Pause membership"}
        </button>
      )}
      {purchase.canResume && (
        <button
          type="button"
          onClick={purchase.resume}
          disabled={purchase.isResuming}
          className="text-center text-cn-xs font-semibold text-cn-muted underline-offset-2 hover:text-cn-ink hover:underline disabled:opacity-60"
        >
          {purchase.isResuming ? "Resuming…" : "Resume membership"}
        </button>
      )}
      {purchase.canCancel && (
        <button
          type="button"
          onClick={purchase.cancel}
          disabled={purchase.isCancelling}
          className="text-center text-cn-xs font-semibold text-cn-muted underline-offset-2 hover:text-cn-ink hover:underline disabled:opacity-60"
        >
          {purchase.isCancelling ? "Cancelling…" : "Cancel membership"}
        </button>
      )}
      {purchase.membership?.is_current && purchase.membership?.plan === "ALL_ACCESS" && (
        <p className="text-center text-cn-xs text-cn-muted">
          You can switch to Personal instead of leaving.
        </p>
      )}
    </>
  );
}

export default function PricingPlanCard({
  plan,
  interval = BILLING_INTERVALS.MONTHLY,
  revealDelay = 0,
  selected = false,
  onSelect,
}) {
  const isMembership = Boolean(plan.plan);
  const membershipPrice = isMembership ? planPrice(plan, interval) : null;
  const isLink = plan.isAvailable && plan.href && !isMembership;

  // What the plan used to cost, printed struck through ahead of the price.
  // A membership only has one on the monthly interval (`planWasPrice`), and
  // the one-time card carries its own already-formatted string, so neither
  // is ever formatted twice.
  const wasPrice = isMembership
    ? planWasPrice(plan, interval)
    : plan.wasPrice || null;
  const wasPriceLabel = isMembership
    ? wasPrice && formatCoursePrice(wasPrice)
    : wasPrice;

  // The plan's own sentence when it has one, and otherwise what a year
  // actually saves — never a fixed "N months free", which stops being true
  // the moment a yearly figure is set to anything but a multiple of the
  // monthly one. `planYearlySaving` returns null when yearly is no cheaper,
  // which is the one case there is nothing to claim.
  const saving = planYearlySaving(plan);
  const yearlyNote =
    plan.yearlyNote ||
    (saving
      ? `Save ${formatCoursePrice(saving)} compared with paying monthly`
      : null);
  const priceNote =
    interval === BILLING_INTERVALS.YEARLY
      ? yearlyNote
      : plan.yearlyPrice
        ? `Or ${formatCoursePrice(plan.yearlyPrice)} a year`
        : null;

  return (
    <article
      id={`pricing-plan-${plan.id}`}
      data-cn-reveal
      style={{ "--cn-d": revealDelay }}
      aria-pressed={selected}
      tabIndex={0}
      onClick={onSelect}
      onKeyDown={(event) => {
        if (event.key !== "Enter" && event.key !== " ") return;
        if (event.target !== event.currentTarget) return;
        event.preventDefault();
        onSelect?.();
      }}
      className={`cn-reveal flex cursor-pointer flex-col gap-4 rounded-cn-lg bg-white p-8 transition-[border-color,box-shadow] duration-150 ${
        selected
          ? "border-2 border-cn-accent shadow-cn-3"
          : "border-2 border-cn-rule shadow-cn-1"
      }`}
    >
      <PlanTagBadge label={plan.tag} tier={plan.tier} />

      <div className="grid gap-1.5">
        <h3 className="text-cn-xl font-bold tracking-[-0.02em] text-cn-ink">
          {plan.name}
        </h3>
        <p className="text-cn-sm text-cn-ink-2">{plan.summary}</p>
      </div>

      <div>
        <p className="flex flex-wrap items-baseline gap-2">
          {wasPriceLabel && (
            <span className="text-cn-lg font-semibold text-cn-muted line-through tabular-nums">
              {wasPriceLabel}
            </span>
          )}
          <span className="text-cn-3xl font-extrabold tracking-[-0.03em] text-cn-ink tabular-nums">
            {isMembership ? formatCoursePrice(membershipPrice) : plan.price}
          </span>
          <span className="text-cn-sm font-medium text-cn-muted">
            {isMembership ? planPriceSuffix(interval) : plan.priceSuffix}
          </span>
        </p>
        {isMembership ? (
          // Nothing is printed when a yearly plan has nothing to claim, so a
          // plan priced at twelve months' money leaves a gap rather than an
          // empty line of body copy under its price.
          priceNote && (
            <p className="mt-1 text-cn-sm text-cn-muted">{priceNote}</p>
          )
        ) : (
          plan.priceNote && (
            <p className="mt-1 text-cn-sm text-cn-muted">{plan.priceNote}</p>
          )
        )}

        {/* The one-time plan's own version of the line every pathway carries:
            a bundle is "$59 a month with membership", and a single course is
            what that works out at per course. Printed on this card only —
            on a membership card it would be the plan quoting itself. The
            figures come from `data/membershipOffer.js`, so this and the
            pathway surfaces cannot drift. */}
        {!isMembership && membershipCourseOfferText() && (
          <p className="mt-1.5 flex items-start gap-1.5 text-cn-xs font-semibold text-cn-accent">
            <Sparkles aria-hidden="true" className="mt-px h-3.5 w-3.5 shrink-0" />
            <span>{membershipCourseOfferText()}</span>
          </p>
        )}
      </div>

      <ul className="m-0 grid list-none gap-2.5 p-0 text-cn-sm text-cn-ink-2">
        {plan.features.map((feature) => (
          <li key={feature} className="flex items-start gap-3">
            <span
              aria-hidden="true"
              className="mt-[7px] h-1.5 w-1.5 flex-none rounded-full bg-cn-accent"
            />
            {feature}
          </li>
        ))}
      </ul>

      <div className="mt-auto grid gap-2 pt-2">
        {isMembership ? (
          <MembershipPlanAction plan={plan} interval={interval} selected={selected} />
        ) : isLink ? (
          <Link
            href={plan.href}
            className={`${selected ? CN_BTN_PRIMARY : CN_BTN_SECONDARY} w-full no-underline`}
          >
            {plan.actionLabel}
          </Link>
        ) : null}
      </div>
    </article>
  );
}

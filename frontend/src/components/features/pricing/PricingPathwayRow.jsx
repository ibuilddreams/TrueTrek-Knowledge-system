"use client";

import Link from "next/link";
import { ROUTES } from "@/constants/routes";
import { formatCoursePrice } from "@/lib/store";
import { usePathwayPurchase } from "@/components/features/pathways/detail/usePathwayPurchase";
import PathwayCheckoutModal from "@/components/features/pathways/PathwayCheckoutModal";
import SignInToSelectModal from "@/components/features/pathways/SignInToSelectModal";

// One pathway in the pricing page's price list: what it costs and the one
// action that buys it.
//
// The purchase is not a second checkout. `usePathwayPurchase` is the same hook
// the pathway's own page uses, so the states (loading, staff, owned, guest,
// buy), the dummy-card dialog and the enrollment fan-out behind it are
// identical here — a student who buys from this row is enrolled in every
// published course of the bundle exactly as if they had bought it from
// /pathways/<slug>. Each row owns its own hook instance, which is why this is
// a component rather than markup inside the table.
//
// The price is **shown to everybody**, and this is the one pathway surface
// where that is true — every other one withholds it from guests behind
// `usePathwayPricing`. The exception is the page itself: a pricing page whose
// prices need an account is not a pricing page, and somebody deciding whether
// to apply at all is exactly the reader these figures are for. Nothing is
// disclosed by it that the catalog did not already publish — `base_price` has
// always travelled in the public `/pathways/public/` payload, so withholding
// it was a presentation rule rather than a boundary.
//
// Buying still needs an account, so a guest's CTA is "Sign in to enroll" and
// opens the usual prompt. That half is unchanged.
export default function PricingPathwayRow({ pathway }) {
  const purchase = usePathwayPurchase(pathway);

  const courseCount = pathway.course_count ?? 0;

  // One wrapping element per pathway, not a fragment: the list divides its
  // children with a rule, and a dialog rendered as a sibling of the row would
  // take a border of its own across the top of its full-screen overlay.
  return (
    <div>
      <div className="grid items-center gap-4 px-6 py-5 sm:grid-cols-[minmax(0,1fr)_auto_auto] sm:gap-6">
        <div className="min-w-0">
          <Link
            href={`${ROUTES.PATHWAYS}/${pathway.slug}`}
            className="text-cn-base font-semibold text-cn-ink no-underline transition-colors duration-150 hover:text-cn-accent"
          >
            {pathway.name}
          </Link>
          <p className="mt-1 text-cn-sm text-cn-muted">
            {courseCount} course{courseCount === 1 ? "" : "s"}, billed once
          </p>
        </div>

        {/* No session gate and no skeleton: the figure is catalog data that
            arrived with the row, so it does not wait on who is looking. */}
        <div className="sm:text-right">
          <span className="text-cn-xl font-extrabold tracking-[-0.02em] text-cn-ink tabular-nums">
            {formatCoursePrice(pathway.base_price)}
          </span>
        </div>

        <div className="sm:justify-self-end">
          {purchase.href ? (
            <Link
              href={purchase.href}
              className="inline-flex h-11 w-full items-center justify-center rounded-cn-sm border border-cn-rule-strong bg-white px-5 text-cn-sm font-semibold text-cn-ink no-underline shadow-cn-1 transition-[border-color,transform] duration-150 ease-cn-out hover:-translate-y-px hover:border-cn-ink sm:w-auto"
            >
              {purchase.label}
            </Link>
          ) : (
            <button
              type="button"
              onClick={purchase.act}
              disabled={purchase.isDisabled}
              className="inline-flex h-11 w-full items-center justify-center rounded-cn-sm bg-cn-accent px-5 text-cn-sm font-semibold text-white transition-[background-color,transform] duration-150 ease-cn-out enabled:hover:-translate-y-px enabled:hover:bg-cn-accent-2 disabled:cursor-not-allowed disabled:opacity-60 sm:w-auto"
            >
              {purchase.label}
            </button>
          )}
        </div>
      </div>

      {/* `next` is this page, so a guest who signs in from here lands back on
          the price list they were reading. */}
      <SignInToSelectModal
        isOpen={purchase.isSignInOpen}
        onClose={purchase.closeSignIn}
        pathwayName={pathway.name}
        intent={purchase.signInIntent}
        nextPath={ROUTES.PRICING}
      />

      <PathwayCheckoutModal
        tone="cobalt"
        isOpen={purchase.isCheckoutOpen}
        pathways={[pathway]}
        isSubmitting={purchase.isSubmitting}
        onClose={purchase.closeCheckout}
        onConfirm={purchase.confirmCheckout}
      />
    </div>
  );
}

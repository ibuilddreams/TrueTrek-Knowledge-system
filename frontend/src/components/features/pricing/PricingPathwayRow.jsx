"use client";

import Link from "next/link";
import { ROUTES } from "@/constants/routes";
import { formatCoursePrice } from "@/lib/store";
import { costPerCourse } from "@/data/pathwayBundles";
import { pathwayImage } from "@/data/pathwayImages";
import { CN_BTN_PRIMARY, CN_BTN_SECONDARY } from "@/components/ui/cobaltStyles";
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
  const perCourse = costPerCourse(pathway.base_price, courseCount);
  const image = pathwayImage(pathway.slug);

  // One wrapping element per pathway, so the card and its dialogs stay
  // together. The hover lift lives on the card, and the dialogs sit outside
  // it: a transform on an ancestor would make that ancestor the containing
  // block for the fixed checkout and sign-in overlays.
  return (
    <div>
      <div className="grid grid-cols-[4.5rem_minmax(0,1fr)] items-center gap-x-4 gap-y-3 rounded-cn-lg border border-cn-rule bg-white p-4 shadow-cn-1 transition-[transform,border-color,box-shadow] duration-200 ease-cn-out hover:-translate-y-1 hover:border-cn-rule-strong hover:shadow-cn-3 sm:grid-cols-[4.5rem_minmax(0,1fr)_7.5rem_12.5rem] sm:gap-6 sm:px-5 sm:py-4">
        <span className="row-span-2 h-[4.5rem] w-[4.5rem] overflow-hidden rounded-cn border border-cn-rule bg-linear-135 from-cn-paper-3 via-cn-paper-4 to-cn-accent-soft sm:row-span-1">
          {image && (
            <img
              src={image}
              alt=""
              width={144}
              height={144}
              loading="lazy"
              className="h-full w-full object-cover"
            />
          )}
        </span>

        <div className="min-w-0">
          <Link
            href={`${ROUTES.PATHWAYS}/${pathway.slug}`}
            className="text-cn-lg font-semibold tracking-[-0.015em] text-cn-ink no-underline transition-colors duration-150 hover:text-cn-accent"
          >
            {pathway.name}
          </Link>
          <p className="mt-1 text-cn-sm text-cn-muted">
            {courseCount} course{courseCount === 1 ? "" : "s"}
            {perCourse ? ` · about ${formatCoursePrice(perCourse)} a course` : ""}
          </p>
        </div>

        {/* No session gate and no skeleton: the figure is catalog data that
            arrived with the row, so it does not wait on who is looking. */}
        <div className="col-start-2 flex items-baseline gap-1.5 sm:col-start-auto sm:justify-end">
          <span className="text-cn-2xl font-extrabold tracking-[-0.03em] text-cn-ink tabular-nums">
            {formatCoursePrice(pathway.base_price)}
          </span>
          <span className="text-cn-sm font-medium text-cn-muted">once</span>
        </div>

        <div className="col-span-2 sm:col-span-1">
          {purchase.href ? (
            <Link
              href={purchase.href}
              className={`${CN_BTN_SECONDARY} w-full no-underline`}
            >
              {purchase.label}
            </Link>
          ) : (
            <button
              type="button"
              onClick={purchase.act}
              disabled={purchase.isDisabled}
              className={`${CN_BTN_PRIMARY} w-full`}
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
        discountPercent={purchase.discountPercent}
        isSubmitting={purchase.isSubmitting}
        onClose={purchase.closeCheckout}
        onConfirm={purchase.confirmCheckout}
      />
    </div>
  );
}

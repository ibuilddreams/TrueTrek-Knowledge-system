"use client";

import { ROUTES } from "@/constants/routes";
import { formatCoursePrice } from "@/lib/store";
import { CN_BTN_PRIMARY } from "@/components/ui/cobaltStyles";
import { usePricingBundlePurchase } from "@/hooks/usePricingBundlePurchase";
import PathwayCheckoutModal from "@/components/features/pathways/PathwayCheckoutModal";
import SignInToSelectModal from "@/components/features/pathways/SignInToSelectModal";
import Link from "next/link";

export default function PricingBundleCard({ bundle, included = [] }) {
  const purchase = usePricingBundlePurchase(bundle, included);

  return (
    <div className="h-full">
      <article
        id={`pricing-bundle-${bundle.id}`}
        className="flex h-full flex-col gap-4 rounded-cn-lg border-2 border-cn-rule bg-white p-8 shadow-cn-1"
      >
        <span className="inline-flex w-fit items-center rounded-full bg-cn-paper-2 px-3 py-1 text-cn-xs font-semibold tracking-[0.08em] text-cn-ink-2 uppercase">
          Pathway bundle
        </span>
        <div className="grid gap-1.5">
          <h3 className="text-cn-xl font-bold tracking-[-0.02em] text-cn-ink">
            {bundle.name}
          </h3>
          <p className="text-cn-sm text-cn-ink-2">{bundle.summary}</p>
        </div>
        <div>
          <p className="flex flex-wrap items-baseline gap-2">
            <span className="text-cn-3xl font-extrabold tracking-[-0.03em] text-cn-ink tabular-nums">
              {formatCoursePrice(bundle.price)}
            </span>
            <span className="text-cn-sm font-medium text-cn-muted">once</span>
          </p>
          <p className="mt-1 text-cn-sm text-cn-muted">
            Each pathway below shows its own cost per course.
          </p>
        </div>
        <p className="text-cn-sm text-cn-ink-2">{bundle.includes}</p>
        {included.length > 0 && (
          <ul className="m-0 grid list-none gap-2 p-0 text-cn-sm text-cn-ink-2">
            {included.map((pathway) => (
              <li key={pathway.id} className="flex items-start gap-3">
                <span
                  aria-hidden="true"
                  className="mt-[7px] h-1.5 w-1.5 flex-none rounded-full bg-cn-accent"
                />
                {pathway.name}
              </li>
            ))}
          </ul>
        )}
        <div className="mt-auto grid gap-2">
          {purchase.href ? (
            <Link
              href={purchase.href}
              className={`${CN_BTN_PRIMARY} w-full no-underline`}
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
          <a
            href="#pricing-pathway-table"
            className="inline-flex h-11 items-center justify-center rounded-cn-sm border border-cn-rule-strong bg-white px-5 text-cn-sm font-semibold text-cn-ink no-underline"
          >
            See pathway prices
          </a>
        </div>
      </article>

      <SignInToSelectModal
        isOpen={purchase.isSignInOpen}
        onClose={purchase.closeSignIn}
        pathwayName={bundle.name}
        intent={purchase.signInIntent}
        nextPath={ROUTES.PRICING}
      />

      <PathwayCheckoutModal
        tone="cobalt"
        isOpen={purchase.isCheckoutOpen}
        pathways={included}
        total={bundle.price}
        showLinePrices={false}
        isSubmitting={purchase.isSubmitting}
        onClose={purchase.closeCheckout}
        onConfirm={purchase.confirmCheckout}
      />
    </div>
  );
}

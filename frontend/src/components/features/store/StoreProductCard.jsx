"use client";

import Link from "next/link";
import { Check, ShoppingBag } from "lucide-react";
import { ROUTES } from "@/constants/routes";
import {
  formatOptionSummary,
  formatProductPrice,
  formatProductPriceRange,
} from "@/lib/products";

// One listing in the store grid.
//
// The photograph is the product, so it takes the whole top of the card at 1:1
// — merch is photographed square, and letterboxing a mug into 16:9 crops the
// handle off. `object-contain` over paper rather than `object-cover` for the
// same reason: these are catalog shots on a white sweep, and filling the box
// would cut the garment.
export default function StoreProductCard({
  product,
  onAddToCart,
  isInCart = false,
  revealDelay = 0,
}) {
  const href = `${ROUTES.STORE}/${product.slug}`;
  const optionSummary = formatOptionSummary(product.option_summary);
  // A listing with options cannot be added to the bag from a grid — which
  // size, which colour? — so those cards send the buyer to the page that asks.
  const needsOptions =
    (product.option_summary?.colors || 0) > 0 ||
    (product.option_summary?.sizes || 0) > 0;
  const isSoldOut = product.in_stock === false;

  return (
    <article
      id={`store-product-card-${product.id}`}
      data-cn-reveal
      style={{ "--cn-d": revealDelay }}
      className="cn-reveal group flex flex-col overflow-hidden rounded-cn-lg border border-cn-rule bg-white transition-[transform,box-shadow,border-color] duration-200 ease-cn-out hover:-translate-y-1 hover:border-transparent hover:shadow-cn-3"
    >
      <Link
        href={href}
        aria-label={`View details for ${product.name}`}
        className="relative block focus:outline-none focus-visible:outline-2 focus-visible:-outline-offset-2 focus-visible:outline-cn-accent"
      >
        <figure className="m-0 aspect-square overflow-hidden bg-cn-paper-2">
          {product.image ? (
            <img
              src={product.image}
              alt={product.name}
              loading="lazy"
              className="h-full w-full object-contain transition-transform duration-[900ms] ease-cn-out group-hover:scale-[1.04]"
              referrerPolicy="no-referrer"
            />
          ) : (
            <div className="flex h-full w-full items-center justify-center bg-linear-135 from-cn-paper-3 via-cn-paper-4 to-cn-accent-soft">
              <ShoppingBag className="h-10 w-10 text-cn-accent" strokeWidth={1.5} />
            </div>
          )}
        </figure>

        {product.has_discount && (
          <span className="absolute top-3 left-3 rounded-full bg-cn-accent px-2.5 py-1 text-cn-xs font-semibold text-white">
            Sale
          </span>
        )}
        {isSoldOut && (
          <span className="absolute top-3 right-3 rounded-full bg-cn-ink px-2.5 py-1 text-cn-xs font-semibold text-white">
            Sold out
          </span>
        )}
      </Link>

      <div className="flex flex-1 flex-col gap-1.5 px-5 py-4">
        <span className="text-cn-sm font-semibold text-cn-accent">
          {product.category_name}
        </span>

        <h3 className="text-cn-base leading-[1.3] font-bold tracking-[-0.015em] text-cn-ink">
          <Link
            href={href}
            className="line-clamp-2 no-underline transition-colors duration-150 hover:text-cn-accent"
          >
            {product.name}
          </Link>
        </h3>

        {optionSummary && (
          <p className="text-[13px] leading-[1.55] text-cn-muted">{optionSummary}</p>
        )}

        {/* `mt-auto` keeps every card's footer on one baseline however long
            the name above it runs. */}
        <div className="mt-auto grid gap-3 border-t border-cn-rule pt-3">
          <div className="flex flex-wrap items-baseline gap-x-2 gap-y-0.5">
            <b className="text-cn-xl leading-[1.55] font-extrabold tracking-[-0.03em] tabular-nums text-cn-ink">
              {formatProductPriceRange(product)}
            </b>
            {product.has_discount && (
              <s className="text-cn-sm tabular-nums text-cn-muted">
                {formatProductPrice(product.compare_at_price)}
              </s>
            )}
          </div>

          <div className="grid grid-cols-2 gap-2">
            <Link
              href={href}
              className="inline-flex h-11 items-center justify-center rounded-cn-sm border border-cn-rule-strong bg-white px-2.5 text-cn-sm font-semibold whitespace-nowrap text-cn-ink no-underline shadow-cn-1 transition-colors duration-150 ease-cn-out hover:border-cn-ink"
            >
              View details
            </Link>

            {needsOptions || isSoldOut ? (
              <Link
                href={href}
                aria-disabled={isSoldOut}
                className={`inline-flex h-11 items-center justify-center rounded-cn-sm px-2.5 text-cn-sm font-semibold whitespace-nowrap no-underline transition-[background-color,transform] duration-150 ease-cn-out ${
                  isSoldOut
                    ? "cursor-not-allowed bg-cn-paper-3 text-cn-muted"
                    : "bg-cn-accent text-white hover:-translate-y-px hover:bg-cn-accent-2"
                }`}
              >
                {isSoldOut ? "Sold out" : "Choose options"}
              </Link>
            ) : (
              <button
                id={`add-to-bag-${product.id}`}
                type="button"
                onClick={() => onAddToCart?.(product)}
                className="inline-flex h-11 items-center justify-center gap-1.5 rounded-cn-sm bg-cn-accent px-2.5 text-cn-sm font-semibold whitespace-nowrap text-white transition-[background-color,transform] duration-150 ease-cn-out hover:-translate-y-px hover:bg-cn-accent-2"
              >
                {isInCart ? (
                  <>
                    <Check className="h-4 w-4" />
                    In bag
                  </>
                ) : (
                  "Add to bag"
                )}
              </button>
            )}
          </div>
        </div>
      </div>
    </article>
  );
}

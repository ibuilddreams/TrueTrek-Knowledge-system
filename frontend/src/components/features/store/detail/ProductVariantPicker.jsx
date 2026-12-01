"use client";

import { formatProductPrice } from "@/lib/products";

/**
 * Picks which variant of a product is being bought.
 *
 * One chip per variant, labelled with the variant's own label, rather than a
 * grid of colour chips crossed with size chips. A crossed grid has to offer
 * combinations that may not exist — "Black" and "XXL" are both real, "Black /
 * XXL" may never have been made — and every store that draws it then has to
 * grey half of them out. One chip per thing you can actually buy cannot be
 * wrong, and the catalog these pages serve is a handful of options deep.
 *
 * The heading names the axis when there is only one, so a tee reads "Size" and
 * a tumbler reads "Color" rather than both reading "Options".
 */
function headingFor(variants) {
  const hasColor = variants.some((variant) => variant.color);
  const hasSize = variants.some((variant) => variant.size);
  if (hasColor && !hasSize) return "Color";
  if (hasSize && !hasColor) return "Size";
  return "Options";
}

export default function ProductVariantPicker({
  variants = [],
  selectedId,
  onSelect,
  showPrices = false,
}) {
  if (variants.length === 0) return null;

  return (
    <fieldset className="m-0 grid gap-2 border-0 p-0">
      <legend className="mb-1 p-0 text-cn-sm font-bold text-cn-ink">
        {headingFor(variants)}
      </legend>
      <div className="flex flex-wrap gap-2">
        {variants.map((variant) => {
          const isSelected = variant.id === selectedId;
          const isSoldOut = variant.in_stock === false;
          return (
            <button
              key={variant.id}
              type="button"
              onClick={() => onSelect?.(variant)}
              disabled={isSoldOut}
              aria-pressed={isSelected}
              className={`inline-grid h-11 shrink-0 place-items-center rounded-full border px-4 text-sm font-medium transition-colors duration-150 focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-cn-accent ${
                isSoldOut
                  ? "cursor-not-allowed border-cn-rule bg-cn-paper-2 text-cn-muted line-through"
                  : isSelected
                    ? "border-cn-ink bg-cn-ink text-white"
                    : "border-cn-rule-strong bg-white text-cn-ink-2 hover:border-cn-ink hover:text-cn-ink"
              }`}
            >
              {variant.label}
              {showPrices && (
                <span className="sr-only">
                  {` — ${formatProductPrice(variant.unit_price)}`}
                </span>
              )}
            </button>
          );
        })}
      </div>
    </fieldset>
  );
}

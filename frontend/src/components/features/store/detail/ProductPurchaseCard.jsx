"use client";

import { useEffect, useMemo, useState } from "react";
import { Check, Minus, Plus, ShieldCheck, ShoppingBag, Truck } from "lucide-react";
import { formatProductPrice } from "@/lib/products";
import { cartLineKey, MAX_LINE_QUANTITY } from "@/lib/productCart";
import { useProductCart } from "@/hooks/useProductCart";
import { toastSuccess } from "@/lib/toast";
import ProductVariantPicker from "./ProductVariantPicker";

/**
 * The right-hand column of a product page: price, options, quantity, and the
 * one button that puts it in the bag.
 *
 * The price shown is always the price of what is *selected*, not the listing's
 * floor — once a buyer has picked "Grey / L" the number above the button has
 * to be what that costs, or the bag will disagree with the page it came from.
 */
export default function ProductPurchaseCard({ product, onOpenCart }) {
  const { items, add } = useProductCart();

  const variants = useMemo(() => product.variants || [], [product.variants]);
  const firstAvailable = useMemo(
    () => variants.find((variant) => variant.in_stock !== false) || variants[0] || null,
    [variants],
  );

  const [selected, setSelected] = useState(firstAvailable);
  const [quantity, setQuantity] = useState(1);

  // A different product (the "you might also like" row navigates between them
  // without unmounting this) starts over at its own first option.
  useEffect(() => {
    setSelected(firstAvailable);
    setQuantity(1);
  }, [product.id, firstAvailable]);

  const unitPrice = selected ? selected.unit_price : product.base_price;
  const isSoldOut = selected
    ? selected.in_stock === false
    : product.in_stock === false;
  const isInCart = items.some(
    (line) => line.key === cartLineKey(product.id, selected?.id),
  );

  function handleAdd() {
    add(product, selected, quantity);
    toastSuccess(
      `${product.name}${selected ? ` — ${selected.label}` : ""} added to your bag.`,
    );
    onOpenCart?.();
  }

  return (
    <div className="grid gap-5 rounded-cn-lg border border-cn-rule bg-white p-6 shadow-cn-1">
      <div className="grid gap-1">
        <div className="flex flex-wrap items-baseline gap-x-3 gap-y-1">
          <b className="text-cn-3xl leading-[1.04] font-extrabold tracking-[-0.03em] tabular-nums text-cn-ink">
            {formatProductPrice(unitPrice)}
          </b>
          {product.has_discount && (
            <s className="text-cn-base tabular-nums text-cn-muted">
              {formatProductPrice(product.compare_at_price)}
            </s>
          )}
        </div>
        <span className="text-cn-sm text-cn-muted">
          One-time purchase · taxes and postage confirmed by email
        </span>
      </div>

      {variants.length > 0 && (
        <ProductVariantPicker
          variants={variants}
          selectedId={selected?.id}
          onSelect={(variant) => {
            setSelected(variant);
            setQuantity(1);
          }}
          showPrices={product.has_price_range}
        />
      )}

      <div className="grid gap-2">
        <span className="text-cn-sm font-bold text-cn-ink">Quantity</span>
        <div className="inline-flex w-fit items-center rounded-cn-sm border border-cn-rule-strong">
          <button
            type="button"
            onClick={() => setQuantity((current) => Math.max(1, current - 1))}
            disabled={quantity <= 1}
            aria-label="Decrease quantity"
            className="grid h-11 w-11 place-items-center text-cn-ink-2 transition-colors hover:text-cn-ink disabled:opacity-40"
          >
            <Minus className="h-4 w-4" />
          </button>
          <span className="min-w-10 text-center font-semibold tabular-nums text-cn-ink">
            {quantity}
          </span>
          <button
            type="button"
            onClick={() =>
              setQuantity((current) => Math.min(MAX_LINE_QUANTITY, current + 1))
            }
            disabled={quantity >= MAX_LINE_QUANTITY}
            aria-label="Increase quantity"
            className="grid h-11 w-11 place-items-center text-cn-ink-2 transition-colors hover:text-cn-ink disabled:opacity-40"
          >
            <Plus className="h-4 w-4" />
          </button>
        </div>
      </div>

      <button
        type="button"
        onClick={handleAdd}
        disabled={isSoldOut}
        className="inline-flex h-[50px] w-full items-center justify-center gap-2 rounded-cn-sm bg-cn-accent px-6 text-sm font-semibold text-white transition-[background-color,transform] duration-150 ease-cn-out enabled:hover:-translate-y-px enabled:hover:bg-cn-accent-2 disabled:cursor-not-allowed disabled:bg-cn-paper-3 disabled:text-cn-muted"
      >
        {isSoldOut ? (
          "Sold out"
        ) : isInCart ? (
          <>
            <Check className="h-4 w-4" />
            Add another
          </>
        ) : (
          <>
            <ShoppingBag className="h-4 w-4" />
            Add to bag
          </>
        )}
      </button>

      <ul className="m-0 grid list-none gap-2.5 border-t border-cn-rule p-0 pt-4 text-cn-sm text-cn-ink-2">
        <li className="flex items-start gap-2.5">
          <Truck aria-hidden="true" className="mt-0.5 h-4 w-4 flex-none text-cn-accent" />
          Made to order and posted from our supplier.
        </li>
        <li className="flex items-start gap-2.5">
          <ShieldCheck
            aria-hidden="true"
            className="mt-0.5 h-4 w-4 flex-none text-cn-accent"
          />
          No card is taken online — we confirm postage and payment by email.
        </li>
      </ul>
    </div>
  );
}

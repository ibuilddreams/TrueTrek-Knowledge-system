"use client";

import { useState } from "react";
import { ShoppingBag } from "lucide-react";
import { useProductCart } from "@/hooks/useProductCart";
import CartDrawer from "./CartDrawer";

/**
 * The bag in the site header, and the drawer it opens.
 *
 * It owns its own open state rather than taking one from the navbar, because
 * the navbar has no other dialog and threading a second piece of UI state
 * through it would make every page that renders the bar care about the store.
 *
 * The count is read through `useSyncExternalStore`, whose server snapshot is
 * an empty bag — so the server render and the first client render agree and
 * the badge appears on the pass that can actually read the browser's storage.
 */
export default function StoreCartButton() {
  const { count } = useProductCart();
  const [isOpen, setIsOpen] = useState(false);

  return (
    <>
      <button
        id="nav-cart-btn"
        type="button"
        onClick={() => setIsOpen(true)}
        className="relative grid h-11 w-11 place-items-center rounded-cn-sm text-cn-ink transition-[background-color,transform] duration-150 ease-cn-out hover:-translate-y-px hover:bg-cn-paper-2 focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-cn-accent"
        title="Open your shopping bag"
        aria-label={
          count > 0 ? `Open your shopping bag, ${count} item${count === 1 ? "" : "s"}` : "Open your shopping bag"
        }
      >
        <ShoppingBag className="h-[21px] w-[21px]" strokeWidth={1.9} />
        {count > 0 && (
          <span
            aria-hidden="true"
            className="absolute top-1 right-0.5 grid min-w-[18px] place-items-center rounded-full bg-cn-accent px-1 text-[11px] leading-[18px] font-bold text-white tabular-nums"
          >
            {count > 99 ? "99+" : count}
          </span>
        )}
      </button>

      <CartDrawer isOpen={isOpen} onClose={() => setIsOpen(false)} />
    </>
  );
}

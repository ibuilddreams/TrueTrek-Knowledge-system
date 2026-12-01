"use client";

import { useEffect, useState } from "react";
import { createPortal } from "react-dom";
import Link from "next/link";
import { AnimatePresence, motion } from "motion/react";
import { Minus, Plus, ShoppingBag, Trash2, X } from "lucide-react";
import { ROUTES } from "@/constants/routes";
import { formatProductPrice } from "@/lib/products";
import { MAX_LINE_QUANTITY } from "@/lib/productCart";
import { useProductCart } from "@/hooks/useProductCart";
import ProductCheckoutModal from "./ProductCheckoutModal";

// The bag, as a right-hand slide-over.
//
// Portalled to `document.body` so it sits over the sticky navbar that opened
// it rather than inside its stacking context, which is the same reason
// `SearchableSelect` and `DateTimePicker` portal their popups.
export default function CartDrawer({ isOpen, onClose }) {
  const { items, count, subtotal, remove, setQuantity } = useProductCart();
  const [isCheckoutOpen, setIsCheckoutOpen] = useState(false);
  const [isMounted, setIsMounted] = useState(false);

  useEffect(() => setIsMounted(true), []);

  useEffect(() => {
    if (!isOpen) return undefined;
    const onKeyDown = (event) => {
      // Escape closes the drawer, but not while the checkout form is over it —
      // that dialog owns the key, and closing both would lose a half-typed
      // address.
      if (event.key === "Escape" && !isCheckoutOpen) onClose();
    };
    window.addEventListener("keydown", onKeyDown);
    return () => window.removeEventListener("keydown", onKeyDown);
  }, [isOpen, isCheckoutOpen, onClose]);

  if (!isMounted) return null;

  return createPortal(
    <>
      <AnimatePresence>
        {isOpen && (
          <motion.div
            initial={{ opacity: 0 }}
            animate={{ opacity: 1 }}
            exit={{ opacity: 0 }}
            transition={{ duration: 0.18 }}
            role="dialog"
            aria-modal="true"
            aria-label="Your bag"
            onClick={onClose}
            // Below every dialog and above the sticky navbar. The bag is a
            // panel that dialogs open *over* — its own checkout form is a
            // shared `Modal`, which sits at z-100 — so anything from z-100 up
            // would put this overlay's dim and blur on top of the form it
            // just opened. The navbar is z-50, which is the floor.
            className="fixed inset-0 z-[90] flex justify-end bg-cn-ink/60 backdrop-blur-xs"
          >
            <motion.aside
              initial={{ x: 32, opacity: 0 }}
              animate={{ x: 0, opacity: 1 }}
              exit={{ x: 32, opacity: 0 }}
              transition={{ duration: 0.2, ease: "easeOut" }}
              onClick={(event) => event.stopPropagation()}
              className="flex h-full w-full max-w-[440px] flex-col bg-white shadow-cn-3"
            >
              <header className="flex items-center justify-between gap-4 border-b border-cn-rule px-6 py-5">
                <h2 className="flex items-center gap-2 text-cn-xl font-extrabold tracking-[-0.02em] text-cn-ink">
                  <ShoppingBag className="h-5 w-5 text-cn-accent" />
                  Your bag
                  {count > 0 && (
                    <span className="rounded-full bg-cn-paper-3 px-2 py-0.5 text-cn-sm font-semibold text-cn-accent-3">
                      {count}
                    </span>
                  )}
                </h2>
                <button
                  type="button"
                  onClick={onClose}
                  aria-label="Close bag"
                  className="grid h-9 w-9 place-items-center rounded-cn-sm bg-cn-paper-2 text-cn-ink-2 transition-colors duration-150 hover:bg-cn-paper-3 hover:text-cn-ink"
                >
                  <X className="h-4 w-4" />
                </button>
              </header>

              {items.length === 0 ? (
                <div className="grid flex-1 place-items-center px-6 text-center">
                  <div className="grid justify-items-center gap-3">
                    <div className="grid h-14 w-14 place-items-center rounded-cn bg-cn-paper-3 text-cn-accent">
                      <ShoppingBag className="h-6 w-6" />
                    </div>
                    <p className="font-semibold text-cn-ink">Your bag is empty</p>
                    <p className="max-w-[28ch] text-cn-sm text-cn-ink-2">
                      Add something from the store and it will wait for you here.
                    </p>
                    <Link
                      href={ROUTES.STORE}
                      onClick={onClose}
                      className="mt-1 inline-flex h-11 items-center rounded-cn-sm bg-cn-accent px-5 text-cn-sm font-semibold text-white no-underline transition-colors duration-150 hover:bg-cn-accent-2"
                    >
                      Browse the store
                    </Link>
                  </div>
                </div>
              ) : (
                <>
                  <ul className="m-0 flex-1 list-none overflow-y-auto p-0">
                    {items.map((line) => (
                      <li
                        key={line.key}
                        className="flex gap-4 border-b border-cn-rule px-6 py-4"
                      >
                        <figure className="m-0 h-20 w-20 flex-none overflow-hidden rounded-cn-sm bg-cn-paper-2">
                          {line.image ? (
                            <img
                              src={line.image}
                              alt={line.name}
                              className="h-full w-full object-contain"
                              referrerPolicy="no-referrer"
                            />
                          ) : (
                            <div className="grid h-full w-full place-items-center text-cn-muted">
                              <ShoppingBag className="h-5 w-5" />
                            </div>
                          )}
                        </figure>

                        <div className="grid min-w-0 flex-1 content-start gap-1">
                          <Link
                            href={`${ROUTES.STORE}/${line.slug}`}
                            onClick={onClose}
                            className="line-clamp-2 text-cn-sm font-bold text-cn-ink no-underline hover:text-cn-accent"
                          >
                            {line.name}
                          </Link>
                          {line.variantLabel && (
                            <span className="text-cn-sm text-cn-muted">
                              {line.variantLabel}
                            </span>
                          )}

                          <div className="mt-1 flex items-center justify-between gap-3">
                            <div className="inline-flex items-center rounded-cn-sm border border-cn-rule-strong">
                              <button
                                type="button"
                                onClick={() => setQuantity(line.key, line.quantity - 1)}
                                aria-label={`Decrease quantity of ${line.name}`}
                                className="grid h-9 w-9 place-items-center text-cn-ink-2 transition-colors hover:text-cn-ink"
                              >
                                <Minus className="h-3.5 w-3.5" />
                              </button>
                              <span className="min-w-8 text-center text-cn-sm font-semibold tabular-nums text-cn-ink">
                                {line.quantity}
                              </span>
                              <button
                                type="button"
                                onClick={() => setQuantity(line.key, line.quantity + 1)}
                                disabled={line.quantity >= MAX_LINE_QUANTITY}
                                aria-label={`Increase quantity of ${line.name}`}
                                className="grid h-9 w-9 place-items-center text-cn-ink-2 transition-colors hover:text-cn-ink disabled:opacity-40"
                              >
                                <Plus className="h-3.5 w-3.5" />
                              </button>
                            </div>

                            <b className="tabular-nums text-cn-ink">
                              {formatProductPrice(line.unitPrice * line.quantity)}
                            </b>
                          </div>
                        </div>

                        <button
                          type="button"
                          onClick={() => remove(line.key)}
                          aria-label={`Remove ${line.name} from your bag`}
                          className="grid h-9 w-9 flex-none place-items-center self-start rounded-cn-sm text-cn-muted transition-colors hover:bg-cn-paper-2 hover:text-cn-live"
                        >
                          <Trash2 className="h-4 w-4" />
                        </button>
                      </li>
                    ))}
                  </ul>

                  <footer className="grid gap-3 border-t border-cn-rule px-6 py-5">
                    <div className="flex items-center justify-between gap-4">
                      <b className="text-cn-ink">Subtotal</b>
                      <b className="text-cn-xl font-extrabold tracking-[-0.02em] tabular-nums text-cn-ink">
                        {formatProductPrice(subtotal)}
                      </b>
                    </div>
                    {/* Said here rather than on the confirmation, because a
                        buyer deciding to check out should know the figure in
                        front of them is not the final one. */}
                    <p className="text-cn-sm text-cn-muted">
                      Shipping is confirmed by email before your order is sent.
                    </p>
                    <button
                      type="button"
                      onClick={() => setIsCheckoutOpen(true)}
                      className="inline-flex h-[50px] w-full items-center justify-center rounded-cn-sm bg-cn-accent px-6 text-sm font-semibold text-white transition-[background-color,transform] duration-150 ease-cn-out hover:-translate-y-px hover:bg-cn-accent-2"
                    >
                      Checkout
                    </button>
                  </footer>
                </>
              )}
            </motion.aside>
          </motion.div>
        )}
      </AnimatePresence>

      <ProductCheckoutModal
        isOpen={isCheckoutOpen}
        onClose={() => setIsCheckoutOpen(false)}
        onPlaced={() => {
          setIsCheckoutOpen(false);
          onClose();
        }}
      />
    </>,
    document.body,
  );
}

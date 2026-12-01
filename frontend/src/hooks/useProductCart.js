"use client";

import { useCallback, useMemo, useSyncExternalStore } from "react";
import {
  addToCart,
  cartItemCount,
  cartSubtotal,
  cartToOrderItems,
  clearCart,
  getCartServerSnapshot,
  getCartSnapshot,
  removeCartLine,
  setCartLineQuantity,
  subscribeToCart,
} from "@/lib/productCart";

/**
 * The store's bag, as React sees it.
 *
 * Every caller reads the one browser-side store (`lib/productCart.js`), so the
 * navbar badge, the drawer and the product page can never disagree about what
 * is in it. The actions are stable identities, which keeps them safe in a
 * dependency array.
 */
export function useProductCart() {
  const items = useSyncExternalStore(
    subscribeToCart,
    getCartSnapshot,
    getCartServerSnapshot,
  );

  const count = useMemo(() => cartItemCount(items), [items]);
  const subtotal = useMemo(() => cartSubtotal(items), [items]);
  const orderItems = useMemo(() => cartToOrderItems(items), [items]);

  const add = useCallback(
    (product, variant, quantity) => addToCart(product, variant, quantity),
    [],
  );
  const setQuantity = useCallback(
    (key, quantity) => setCartLineQuantity(key, quantity),
    [],
  );
  const remove = useCallback((key) => removeCartLine(key), []);
  const clear = useCallback(() => clearCart(), []);

  return { items, count, subtotal, orderItems, add, setQuantity, remove, clear };
}

export default useProductCart;

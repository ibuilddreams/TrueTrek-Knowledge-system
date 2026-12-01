// The store's shopping bag.
//
// It lives in the browser, for everyone, signed in or not: merch is sold to
// visitors with no account (`products.ProductOrderCreateView` is AllowAny), so
// a server-side bag would make an account a condition of shopping. Nothing in
// here is trusted at checkout — the order endpoint takes ids and quantities
// only and re-prices every line from the catalog itself, so a bag holding a
// stale price sells at the real one.
//
// Shaped as an external store (`subscribe`/`getSnapshot`) rather than React
// state so the navbar's count and the drawer read the same bag without a
// provider wrapped around the whole site, and so a second tab's change shows
// up in this one.

const STORAGE_KEY = "coolnerdz_product_cart_v1";
const EMPTY = Object.freeze([]);

/** Two lines are the same line when they are the same product *and* option. */
export function cartLineKey(productId, variantId) {
  return `${productId}:${variantId ?? ""}`;
}

/** A bag never holds more than this of one line — the API refuses more. */
export const MAX_LINE_QUANTITY = 99;

let cachedRaw;
let cachedItems = EMPTY;
let memoryOnly = false;
const listeners = new Set();

function readRaw() {
  try {
    return window.localStorage.getItem(STORAGE_KEY);
  } catch {
    return null;
  }
}

function isValidLine(line) {
  return Boolean(
    line &&
      Number.isFinite(Number(line.productId)) &&
      line.name &&
      Number.isFinite(Number(line.quantity)) &&
      Number(line.quantity) > 0,
  );
}

/**
 * Referentially stable until the stored value changes, as
 * `useSyncExternalStore` requires — returning a fresh array every call would
 * re-render every subscriber on every render.
 */
export function getCartSnapshot() {
  if (typeof window === "undefined") return EMPTY;
  if (memoryOnly) return cachedItems;

  const raw = readRaw();
  if (raw === cachedRaw) return cachedItems;

  cachedRaw = raw;
  try {
    const parsed = JSON.parse(raw || "[]");
    cachedItems = Array.isArray(parsed) ? parsed.filter(isValidLine) : EMPTY;
  } catch {
    cachedItems = EMPTY;
  }
  return cachedItems;
}

/** The server render has no browser storage; an empty bag is the honest answer. */
export function getCartServerSnapshot() {
  return EMPTY;
}

export function subscribeToCart(listener) {
  listeners.add(listener);
  const onStorage = (event) => {
    if (event.key === STORAGE_KEY) listener();
  };
  window.addEventListener("storage", onStorage);
  return () => {
    listeners.delete(listener);
    window.removeEventListener("storage", onStorage);
  };
}

function persist(items) {
  try {
    window.localStorage.setItem(STORAGE_KEY, JSON.stringify(items));
    memoryOnly = false;
    cachedRaw = undefined;
  } catch {
    // Storage blocked or full (a private window, a full disk). The bag keeps
    // working for this session in memory rather than silently losing items.
    memoryOnly = true;
    cachedItems = items;
  }
  listeners.forEach((listener) => listener());
}

function clampQuantity(value) {
  const quantity = Math.round(Number(value) || 0);
  return Math.min(MAX_LINE_QUANTITY, Math.max(1, quantity));
}

/**
 * Add a product (optionally one of its variants) to the bag.
 *
 * Everything stored is a snapshot taken for rendering the drawer — the name,
 * the photograph, the price as it was. The checkout sends ids.
 */
export function addToCart(product, variant, quantity = 1) {
  if (!product?.id) return;
  const key = cartLineKey(product.id, variant?.id);
  const items = getCartSnapshot();
  const existing = items.find((line) => line.key === key);

  if (existing) {
    persist(
      items.map((line) =>
        line.key === key
          ? { ...line, quantity: clampQuantity(line.quantity + quantity) }
          : line,
      ),
    );
    return;
  }

  persist([
    ...items,
    {
      key,
      productId: product.id,
      slug: product.slug,
      name: product.name,
      image: product.image || null,
      variantId: variant?.id ?? null,
      variantLabel: variant?.label || "",
      unitPrice: Number(variant?.unit_price ?? product.price_from ?? product.base_price ?? 0),
      quantity: clampQuantity(quantity),
    },
  ]);
}

export function setCartLineQuantity(key, quantity) {
  const items = getCartSnapshot();
  if (Number(quantity) <= 0) {
    removeCartLine(key);
    return;
  }
  persist(
    items.map((line) =>
      line.key === key ? { ...line, quantity: clampQuantity(quantity) } : line,
    ),
  );
}

export function removeCartLine(key) {
  persist(getCartSnapshot().filter((line) => line.key !== key));
}

export function clearCart() {
  persist([]);
}

export function cartItemCount(items) {
  return items.reduce((total, line) => total + Number(line.quantity || 0), 0);
}

export function cartSubtotal(items) {
  return items.reduce(
    (total, line) => total + Number(line.unitPrice || 0) * Number(line.quantity || 0),
    0,
  );
}

/** The `items` an order POST carries: ids and quantities, never prices. */
export function cartToOrderItems(items) {
  return items.map((line) => ({
    product: line.productId,
    ...(line.variantId ? { variant: line.variantId } : {}),
    quantity: line.quantity,
  }));
}

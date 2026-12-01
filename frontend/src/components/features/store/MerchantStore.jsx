"use client";

import { useEffect, useMemo, useRef, useState } from "react";
import { keepPreviousData, useQuery } from "@tanstack/react-query";
import {
  AlertCircle,
  RefreshCw,
  RotateCcw,
  Search,
  SearchX,
  ShoppingBag,
  Store,
  Truck,
} from "lucide-react";
import {
  getPublicProductFilters,
  getPublicProducts,
} from "@/services/productsService";
import { getApiErrorMessage } from "@/lib/apiErrors";
import { cartLineKey } from "@/lib/productCart";
import { useProductCart } from "@/hooks/useProductCart";
import { useDebouncedValue } from "@/hooks/useDebouncedValue";
import { usePaginationAnchor } from "@/hooks/usePaginationAnchor";
import useScrollReveal from "@/hooks/useScrollReveal";
import { toastSuccess } from "@/lib/toast";
import EmptyState from "@/components/ui/EmptyState";
import Loader from "@/components/ui/Loader";
import Pagination from "@/components/ui/Pagination";
import StoreProductCard from "./StoreProductCard";
import StoreAdvisorSuite from "./StoreAdvisorSuite";

// Twelve a page: the grid is three columns at its widest, so twelve fills four
// even rows rather than leaving one card alone on a row of its own.
const PAGE_SIZE = 12;

// The AI Advisor suite is fully built but its recommendations are still
// grounded in a hardcoded catalog — kept available in its own file, just not
// rendered until it's rewired.
const SHOW_PROCUREMENT_ADVISOR = false;

// Deliberately only the orderings the API actually implements
// (`products/views.py::PRODUCT_ORDERING`); offering one it does not would
// silently reorder nothing.
const SORT_OPTIONS = [
  { value: "name", label: "Name: A to Z" },
  { value: "-name", label: "Name: Z to A" },
  { value: "price", label: "Price: low to high" },
  { value: "-price", label: "Price: high to low" },
  { value: "newest", label: "Newest first" },
];

// A row in the filter rail: full width, 44px tall, and filled with the
// design's paper-3 when it is the one narrowing the catalog.
const FILTER_ROW =
  "flex min-h-11 w-full items-center justify-between gap-2 rounded-cn-sm px-3 text-left text-cn-sm transition-colors duration-150 focus-visible:outline-2 focus-visible:outline-offset-1 focus-visible:outline-cn-accent max-lg:w-auto max-lg:border max-lg:border-cn-rule";
const FILTER_ROW_ON = "bg-cn-paper-3 font-semibold text-cn-accent-3";
const FILTER_ROW_OFF =
  "font-medium text-cn-ink-2 hover:bg-cn-paper-2 hover:text-cn-ink";

export default function MerchantStore() {
  const pageRef = useRef(null);
  const { items: cartItems, add } = useProductCart();

  const [category, setCategory] = useState("");
  const [sort, setSort] = useState(SORT_OPTIONS[0].value);
  const [search, setSearch] = useState("");
  const [page, setPage] = useState(1);
  const [resultsRef, changePage] = usePaginationAnchor(setPage);

  // Debounced so typing doesn't fire a request per keystroke; trimmed so
  // trailing whitespace doesn't look like a different search to the query cache.
  const searchTerm = useDebouncedValue(search).trim();

  // Deep link from anywhere that points at one category: /store?category=BAGS.
  useEffect(() => {
    const categoryParam = new URLSearchParams(window.location.search).get(
      "category",
    );
    // A slug, verbatim — categories are rows an admin names, so there is no
    // fixed vocabulary to normalise against. An unknown one matches nothing,
    // which is what the empty state is for.
    if (categoryParam) setCategory(categoryParam);
  }, []);

  function handleSelectCategory(value) {
    setCategory(value);
    setPage(1);
  }

  function handleSearchChange(value) {
    setSearch(value);
    setPage(1);
  }

  function handleClearFilters() {
    setCategory("");
    setSearch("");
    setPage(1);
  }

  const { data, isLoading, isFetching, isError, error, refetch } = useQuery({
    queryKey: ["store-products", page, category, sort, searchTerm],
    queryFn: async () => {
      const response = await getPublicProducts({
        page,
        pageSize: PAGE_SIZE,
        search: searchTerm || undefined,
        category: category || undefined,
        sort,
      });
      return response?.data || { results: [], count: 0 };
    },
    placeholderData: keepPreviousData,
    // A page number past the end answers 404 and cannot succeed on a retry,
    // and every attempt is another second of the pager showing a number the
    // grid underneath it does not match. Everything else retries as usual.
    retry: (failureCount, requestError) =>
      requestError?.status !== 404 && failureCount < 3,
  });

  const products = data?.results || [];
  const totalProducts = data?.count || 0;
  const totalPages = Math.max(1, Math.ceil(totalProducts / PAGE_SIZE));

  // The category rail, from the dedicated filters endpoint — deriving it
  // from a page of products would drop any category whose products fall
  // outside that page.
  const { data: facets } = useQuery({
    queryKey: ["public-product-filters"],
    queryFn: async () => (await getPublicProductFilters())?.data || {},
    staleTime: 5 * 60 * 1000,
  });
  const categories = facets?.categories || [];
  const catalogSize = facets?.total ?? totalProducts;

  // Which cards should read "In bag" — a product with options is never added
  // from the grid, so only the optionless key can match.
  const cartKeys = useMemo(
    () => new Set(cartItems.map((line) => line.key)),
    [cartItems],
  );

  function handleAddToCart(product) {
    add(product, null, 1);
    toastSuccess(`${product.name} added to your bag.`);
  }

  const activeFilterCount = [category, search.trim()].filter(Boolean).length;
  // When the search box is the only thing narrowing results, the empty state
  // talks about the search instead of "filters" — no category is involved.
  const isSearchOnly = Boolean(search.trim()) && !category;

  // A 404 from this endpoint means the page number is past the end of the
  // results — any other failure is a real error the reader should see and be
  // able to retry, so it must not be mistaken for one.
  const isPagePastEnd = isError && error?.status === 404;

  // The page a reader is on can stop existing underneath them when the catalog
  // shrinks. Stepping back a page rather than jumping to page 1 keeps them
  // roughly where they were reading; page 1 is the floor.
  useEffect(() => {
    if (isLoading || isFetching || page <= 1) return;
    if (isPagePastEnd) setPage((current) => Math.max(1, current - 1));
    // Only a *successful* response can shrink the page count. On any other
    // failure `data` is undefined, which collapses `totalPages` to 1 — without
    // this guard a transient 500 would quietly throw the reader back to page 1
    // instead of showing them the error and its retry.
    else if (!isError && page > totalPages) setPage(totalPages);
  }, [isLoading, isFetching, isError, isPagePastEnd, page, totalPages]);

  // Each page of the grid reveals as it is scrolled to, and is swept again
  // when a new page or a new filter brings different cards in.
  useScrollReveal(pageRef, [isLoading, products.length, page, category, sort]);

  return (
    <div
      id="merchant-store-container"
      ref={pageRef}
      className="min-h-screen bg-cn-paper pb-24 text-cn-ink"
    >
      {/* The design's store hero: centred over a paper-3 -> paper wash, with
          the search box as a wide pill.
          The bottom padding is smaller than the top on purpose. The course
          store carried a row of bundle chips under the search box, and the
          padding was sized around them; with the search box as the last thing
          in the band, the old spacing left a hand's width of empty wash
          between it and the grid. */}
      <header
        id="store-banner-layout"
        className="relative overflow-hidden bg-[linear-gradient(180deg,var(--color-cn-paper-3),var(--color-cn-paper)_85%)] pt-24 pb-10"
      >
        <div className="cn-container grid justify-items-center gap-6 text-center">
          <div>
            <h1 className="cn-enter text-cn-display-s font-extrabold tracking-[-0.035em] text-cn-ink">
              The Cool Nerdz shop.
            </h1>
            <p className="cn-enter mx-auto mt-4 max-w-[46ch] text-cn-lg leading-[1.55] text-cn-ink-2">
              Tees, mugs, tumblers and bags, built to wear the badge. Add what
              you want to your bag and check out in one go.
            </p>
          </div>

          <label
            className="cn-enter flex h-[60px] w-[min(640px,100%)] items-center gap-2 rounded-full border border-cn-rule bg-white px-6 text-cn-muted shadow-cn-2 focus-within:outline-2 focus-within:outline-offset-1 focus-within:outline-cn-accent"
            style={{ "--cn-delay": "90ms" }}
          >
            <Search aria-hidden="true" className="h-5 w-5 flex-none" />
            <input
              id="store-search"
              type="search"
              aria-label="Search products"
              value={search}
              onChange={(event) => handleSearchChange(event.target.value)}
              placeholder="Search tees, mugs, tumblers, bags"
              className="w-full border-0 bg-transparent text-cn-base text-cn-ink outline-none"
            />
          </label>
        </div>
      </header>

      <div className="cn-container mt-8 grid items-start gap-10 lg:grid-cols-[260px_minmax(0,1fr)] lg:gap-16">
        {SHOW_PROCUREMENT_ADVISOR && <StoreAdvisorSuite />}

        {/* The filter rail. Sticky on a wide screen so it stays reachable
            down a long grid; static below that, where it sits above it. */}
        <aside
          aria-label="Filters"
          className="grid gap-10 lg:sticky lg:top-[100px]"
        >
          <div className="grid gap-1">
            <h2 className="mb-2 text-cn-sm leading-[1.04] font-bold text-cn-ink">
              Category
            </h2>
            <div
              role="group"
              aria-label="Category"
              className="grid gap-1 max-lg:flex max-lg:flex-wrap max-lg:gap-1.5"
            >
              <button
                id="store-cat-btn-all"
                type="button"
                aria-pressed={category === ""}
                onClick={() => handleSelectCategory("")}
                className={`${FILTER_ROW} ${category === "" ? FILTER_ROW_ON : FILTER_ROW_OFF}`}
              >
                <span>All</span>
                <span className="text-cn-xs tabular-nums text-cn-muted">
                  {catalogSize}
                </span>
              </button>
              {categories.map((option) => (
                <button
                  id={`store-cat-btn-${option.value}`}
                  key={option.value}
                  type="button"
                  aria-pressed={category === option.value}
                  onClick={() => handleSelectCategory(option.value)}
                  className={`${FILTER_ROW} ${category === option.value ? FILTER_ROW_ON : FILTER_ROW_OFF}`}
                >
                  <span>{option.label}</span>
                  <span className="text-cn-xs tabular-nums text-cn-muted">
                    {option.count}
                  </span>
                </button>
              ))}
            </div>
          </div>

          <p className="flex gap-3 rounded-cn bg-cn-paper-2 p-4 text-cn-sm text-cn-ink-2">
            <Truck
              aria-hidden="true"
              className="mt-0.5 h-[18px] w-[18px] flex-none text-cn-accent"
            />
            Everything is made to order. We email you to confirm postage and
            take payment before anything is sent.
          </p>
        </aside>

        <div>
          {/* Count on the left, sort on the right, over one rule. */}
          <div
            ref={resultsRef}
            className="mb-6 flex scroll-mt-28 items-center justify-between gap-4 border-b border-cn-rule pb-4"
          >
            <span
              id="store-results-summary"
              aria-live="polite"
              className="font-semibold text-cn-ink"
            >
              {isLoading
                ? "Loading products…"
                : `${totalProducts} product${totalProducts === 1 ? "" : "s"}`}
            </span>

            <div className="flex items-center gap-3">
              {activeFilterCount > 0 && (
                <button
                  id="store-clear-filters"
                  type="button"
                  onClick={handleClearFilters}
                  className="flex shrink-0 items-center gap-2 rounded-cn-sm px-2 py-1 text-cn-sm font-semibold text-cn-accent hover:underline"
                >
                  <RotateCcw className="h-4 w-4" />
                  {isSearchOnly ? "Clear search" : "Clear filters"}
                </button>
              )}
              <label className="flex items-center gap-3 text-cn-sm text-cn-muted">
                Sort by
                <select
                  id="store-sort"
                  value={sort}
                  onChange={(event) => {
                    setSort(event.target.value);
                    setPage(1);
                  }}
                  className="h-11 rounded-cn-sm border border-cn-muted bg-white px-4 text-cn-sm text-cn-ink transition-colors duration-150 hover:border-cn-ink-2 focus-visible:outline-2 focus-visible:outline-offset-1 focus-visible:outline-cn-accent"
                >
                  {SORT_OPTIONS.map((option) => (
                    <option key={option.value} value={option.value}>
                      {option.label}
                    </option>
                  ))}
                </select>
              </label>
            </div>
          </div>

          {isLoading && (
            <div
              className="flex min-h-[40vh] items-center justify-center"
              aria-busy="true"
            >
              <Loader fullScreen={false} tone="cobalt" label="Loading store..." />
            </div>
          )}

          {isError && !isPagePastEnd && (
            <div className="mx-auto max-w-lg rounded-cn-lg border border-cn-rule bg-white p-10 text-center shadow-cn-1">
              <div className="mx-auto mb-5 grid h-12 w-12 place-items-center rounded-cn bg-cn-paper-3 text-cn-live">
                <AlertCircle className="h-6 w-6" />
              </div>
              <h2 className="mb-2 text-cn-xl font-bold tracking-[-0.015em] text-cn-ink">
                Failed to load the store
              </h2>
              <p className="mb-6 text-sm leading-relaxed text-cn-ink-2">
                {getApiErrorMessage(error, "Unable to load the store right now.")}
              </p>
              <button
                type="button"
                onClick={() => refetch()}
                className="inline-flex h-[50px] items-center gap-2 rounded-cn-sm bg-cn-accent px-6 text-sm font-semibold text-white transition-[background-color,transform] duration-150 ease-cn-out hover:-translate-y-px hover:bg-cn-accent-2"
              >
                <RefreshCw className="h-4 w-4" />
                Retry
              </button>
            </div>
          )}

          {!isLoading && !isError && products.length === 0 && (
            <div className="rounded-cn-lg border border-dashed border-cn-rule-strong bg-cn-paper-2">
              <EmptyState
                tone="cobalt"
                icon={activeFilterCount > 0 ? SearchX : Store}
                label={
                  activeFilterCount > 0
                    ? "No matching products"
                    : "Nothing in the shop yet"
                }
                description={
                  activeFilterCount > 0
                    ? isSearchOnly
                      ? "Try a different search term or clear your search."
                      : "Try a different search term or clear your filters."
                    : "Check back soon — new drops are added regularly."
                }
                action={
                  activeFilterCount > 0 ? (
                    <button
                      type="button"
                      onClick={handleClearFilters}
                      className="inline-flex h-11 items-center gap-2 rounded-cn-sm bg-cn-accent px-5 text-sm font-semibold text-white transition-[background-color,transform] duration-150 ease-cn-out hover:-translate-y-px hover:bg-cn-accent-2"
                    >
                      <RotateCcw className="h-4 w-4" />
                      {isSearchOnly ? "Clear search" : "Clear filters"}
                    </button>
                  ) : undefined
                }
                size="lg"
              />
            </div>
          )}

          {!isLoading && !isError && products.length > 0 && (
            <>
              <div
                id="store-grid-layout"
                className={`grid grid-cols-1 gap-4 transition-opacity duration-200 sm:grid-cols-2 lg:grid-cols-3 ${
                  isFetching ? "opacity-60" : "opacity-100"
                }`}
              >
                {products.map((product, index) => (
                  <StoreProductCard
                    key={product.id}
                    product={product}
                    revealDelay={index % 3}
                    isInCart={cartKeys.has(cartLineKey(product.id, null))}
                    onAddToCart={handleAddToCart}
                  />
                ))}
              </div>

              <div className="mt-10">
                <Pagination
                  page={page}
                  totalPages={totalPages}
                  onPageChange={changePage}
                  totalLabel={`${totalProducts} product${totalProducts === 1 ? "" : "s"}`}
                  size="lg"
                  tone="cobalt"
                />
              </div>
            </>
          )}
        </div>
      </div>

      {/* A quiet pointer back to the catalog for anyone who arrived here
          looking for a course — the Store used to be where they lived. */}
      <div className="cn-container mt-16">
        <p className="flex items-center justify-center gap-2 text-cn-sm text-cn-muted">
          <ShoppingBag aria-hidden="true" className="h-4 w-4" />
          Looking for courses? They live in the{" "}
          <a
            href="/curriculum"
            className="font-semibold text-cn-accent no-underline hover:underline"
          >
            curriculum
          </a>
          .
        </p>
      </div>
    </div>
  );
}

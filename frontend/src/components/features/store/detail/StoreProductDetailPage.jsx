"use client";

import { useState } from "react";
import Link from "next/link";
import { useQuery } from "@tanstack/react-query";
import { ArrowLeft } from "lucide-react";
import { ROUTES } from "@/constants/routes";
import { getPublicProductBySlug } from "@/services/productsService";
import { getApiErrorMessage } from "@/lib/apiErrors";
import { formatOptionSummary } from "@/lib/products";
import { toastSuccess } from "@/lib/toast";
import { useProductCart } from "@/hooks/useProductCart";
import Loader from "@/components/ui/Loader";
import CartDrawer from "../CartDrawer";
import ProductGallery from "./ProductGallery";
import ProductMoreLikeThis from "./ProductMoreLikeThis";
import ProductPurchaseCard from "./ProductPurchaseCard";

// The product page a store card's "View details" opens: the photographs on the
// left, everything a buyer decides with on the right, the description under
// both, and the rest of the category below that.
export default function StoreProductDetailPage({ slug }) {
  const { add } = useProductCart();
  const [isCartOpen, setIsCartOpen] = useState(false);

  const query = useQuery({
    queryKey: ["public-product-detail", slug],
    queryFn: async () => (await getPublicProductBySlug(slug)).data,
    retry: (count, error) => error?.status !== 404 && count < 2,
  });

  const product = query.data;

  if (query.isLoading) {
    return (
      <div className="bg-cn-paper pb-24 text-cn-ink">
        <div
          className="cn-container flex min-h-[60vh] items-center justify-center"
          aria-busy="true"
        >
          <Loader fullScreen={false} tone="cobalt" label="Loading product..." />
        </div>
      </div>
    );
  }

  if (query.isError || !product) {
    const isNotFound = query.error?.status === 404;
    return (
      <div className="bg-cn-paper py-16 text-cn-ink">
        <div className="cn-container">
          <Link
            href={ROUTES.STORE}
            className="inline-flex items-center gap-2 text-cn-sm font-semibold text-cn-accent no-underline hover:underline"
          >
            <ArrowLeft className="h-4 w-4" />
            Back to the shop
          </Link>
          <div
            role="alert"
            className="mt-6 rounded-cn-lg border border-cn-rule bg-white p-10 shadow-cn-1"
          >
            <h1 className="text-cn-2xl leading-[1.04] font-extrabold tracking-[-0.02em] text-cn-ink">
              {isNotFound ? "Product not found" : "Unable to load this product"}
            </h1>
            <p className="mt-3 max-w-[60ch] text-cn-ink-2">
              {isNotFound
                ? "This product may no longer be available. Head back to the shop to see what else is there."
                : getApiErrorMessage(query.error, "Please try again.")}
            </p>
            {!isNotFound && (
              <button
                type="button"
                onClick={() => query.refetch()}
                className="mt-5 text-cn-sm font-semibold text-cn-accent underline"
              >
                Retry
              </button>
            )}
          </div>
        </div>
      </div>
    );
  }

  const optionSummary = formatOptionSummary(product.option_summary);

  function handleAddRelated(related) {
    add(related, null, 1);
    toastSuccess(`${related.name} added to your bag.`);
    setIsCartOpen(true);
  }

  return (
    <div id="store-product-detail" className="bg-cn-paper pb-24 text-cn-ink">
      <div className="cn-container pt-10">
        <nav
          aria-label="Breadcrumb"
          className="flex flex-wrap items-center gap-2 text-cn-sm font-semibold text-cn-muted"
        >
          <Link href={ROUTES.STORE} className="text-cn-accent no-underline hover:underline">
            Shop
          </Link>
          <span aria-hidden="true">/</span>
          <Link
            href={`${ROUTES.STORE}?category=${product.category_slug}`}
            className="text-cn-accent no-underline hover:underline"
          >
            {product.category_name}
          </Link>
        </nav>

        <div className="mt-6 grid items-start gap-10 lg:grid-cols-[minmax(0,7fr)_minmax(0,5fr)] lg:gap-14">
          <ProductGallery images={product.images || []} name={product.name} />

          <div className="grid gap-6">
            <div className="grid gap-2">
              <span className="text-cn-sm font-semibold text-cn-accent">
                {product.category_name}
              </span>
              <h1 className="text-cn-3xl leading-[1.06] font-extrabold tracking-[-0.03em] text-cn-ink">
                {product.name}
              </h1>
              {optionSummary && (
                <p className="text-cn-base text-cn-ink-2">{optionSummary}</p>
              )}
            </div>

            <ProductPurchaseCard
              product={product}
              onOpenCart={() => setIsCartOpen(true)}
            />
          </div>
        </div>

        {product.description && (
          <section
            aria-labelledby="product-description"
            className="mt-14 max-w-[70ch] grid gap-4"
          >
            <h2
              id="product-description"
              className="text-cn-2xl leading-[1.04] font-extrabold tracking-[-0.02em] text-cn-ink"
            >
              About this product
            </h2>
            {/* The description is plain text an admin typed into a textarea, so
                its paragraph breaks are what it has — rendered as paragraphs
                rather than one run-on block, and never as HTML. */}
            {product.description
              .split(/\n{2,}/)
              .filter((paragraph) => paragraph.trim())
              .map((paragraph, index) => (
                <p
                  key={index}
                  className="whitespace-pre-line text-cn-base leading-[1.65] text-cn-ink-2"
                >
                  {paragraph.trim()}
                </p>
              ))}
          </section>
        )}

        <div className="mt-16">
          <ProductMoreLikeThis slug={slug} onAddToCart={handleAddRelated} />
        </div>
      </div>

      {/* Adding something opens the bag, so a buyer sees where it went and can
          check out without hunting for the icon in the bar above.

          This is a second `CartDrawer` — the navbar's bag button owns one too
          — rather than state threaded up through the site shell. Both read the
          one browser-side store, only one is ever open, and a closed drawer
          renders nothing, so the duplicate costs a hook and no markup. */}
      <CartDrawer isOpen={isCartOpen} onClose={() => setIsCartOpen(false)} />
    </div>
  );
}

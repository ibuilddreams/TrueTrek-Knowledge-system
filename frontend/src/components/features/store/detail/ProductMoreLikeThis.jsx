"use client";

import { useQuery } from "@tanstack/react-query";
import { getRelatedProducts } from "@/services/productsService";
import StoreProductCard from "../StoreProductCard";

/**
 * "You might also like", under a product page.
 *
 * Renders nothing at all while it is loading or when it comes back empty — a
 * heading over an empty row is worse than no row, and the shop is small
 * enough that a category of one is an ordinary state.
 */
export default function ProductMoreLikeThis({ slug, onAddToCart }) {
  const { data } = useQuery({
    queryKey: ["related-products", slug],
    queryFn: async () => (await getRelatedProducts(slug))?.data || [],
    enabled: Boolean(slug),
    staleTime: 5 * 60 * 1000,
  });

  const products = data || [];
  if (products.length === 0) return null;

  return (
    <section aria-labelledby="more-like-this" className="grid gap-5">
      <h2
        id="more-like-this"
        className="text-cn-2xl leading-[1.04] font-extrabold tracking-[-0.02em] text-cn-ink"
      >
        You might also like
      </h2>
      <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 lg:grid-cols-3">
        {products.map((product) => (
          <StoreProductCard
            key={product.id}
            product={product}
            onAddToCart={onAddToCart}
          />
        ))}
      </div>
    </section>
  );
}

"use client";

import { pathwayImage } from "@/data/pathwayImages";

/**
 * The picture beside a purchase, with a fallback that is never a broken image.
 *
 * Three sources, in order, because the four things this product sells keep
 * their artwork in three different places:
 *
 * 1. `image_url` — a product's card photograph or a course's thumbnail, which
 *    the server resolves (`backend/payments/assets.py`);
 * 2. `pathwayImage(slug)` — a pathway has no image column at all, so its
 *    artwork is a file the frontend ships, keyed by slug;
 * 3. the kind's own icon on a soft tile — a membership has no picture, and
 *    neither does a product whose gallery is empty or a course with no
 *    thumbnail.
 *
 * The fallback is the point. A purchase row that rendered a broken image
 * would be worse than one that never tried, so the tile is a real third state
 * rather than an `onError` patch — it is chosen before anything is requested.
 *
 * `next/image` is deliberately not used: these are user-uploaded files served
 * from the API's own origin, which the optimiser would need configuring for
 * per deployment, and they render at 44px where optimisation buys nothing.
 */
export default function PurchaseThumbnail({
  item,
  icon: Icon,
  alt,
  size = "h-11 w-11",
}) {
  const source =
    item?.image_url ||
    (item?.reference_type === "pathway" && item?.reference_slug
      ? pathwayImage(item.reference_slug)
      : null);

  if (source) {
    return (
      <span
        className={`${size} flex-none overflow-hidden rounded-cn-p-sm border border-cn-p-line bg-cn-p-page`}
      >
        {/* eslint-disable-next-line @next/next/no-img-element */}
        <img
          src={source}
          alt={alt || item?.label || ""}
          loading="lazy"
          className="h-full w-full object-cover"
        />
      </span>
    );
  }

  return (
    <span
      aria-hidden="true"
      className={`${size} grid flex-none place-items-center rounded-cn-p-sm bg-cn-p-soft text-cn-p-soft-ink`}
    >
      {Icon && <Icon className="h-[18px] w-[18px]" />}
    </span>
  );
}

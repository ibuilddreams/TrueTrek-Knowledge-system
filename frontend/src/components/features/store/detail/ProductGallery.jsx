"use client";

import { useEffect, useState } from "react";
import { ShoppingBag } from "lucide-react";

/**
 * The product page's photographs: one large frame and a strip of thumbnails.
 *
 * `object-contain` over paper rather than `object-cover`, for the same reason
 * the card uses it — these are catalog shots on a white sweep, and filling the
 * frame would crop the garment.
 */
export default function ProductGallery({ images = [], name }) {
  const [activeIndex, setActiveIndex] = useState(0);

  // A product whose gallery changes under the viewer (an admin removing a
  // photograph while the page is open) must not be left pointing past its end.
  useEffect(() => {
    if (activeIndex > images.length - 1) setActiveIndex(0);
  }, [images.length, activeIndex]);

  const active = images[activeIndex];

  return (
    <div className="grid gap-3">
      <figure className="m-0 aspect-square overflow-hidden rounded-cn-lg border border-cn-rule bg-white">
        {active ? (
          <img
            src={active.image}
            alt={active.alt_text || name}
            className="h-full w-full object-contain"
            referrerPolicy="no-referrer"
          />
        ) : (
          <div className="grid h-full w-full place-items-center bg-linear-135 from-cn-paper-3 via-cn-paper-4 to-cn-accent-soft">
            <ShoppingBag className="h-12 w-12 text-cn-accent" strokeWidth={1.5} />
          </div>
        )}
      </figure>

      {images.length > 1 && (
        <ul
          className="m-0 flex list-none gap-2 overflow-x-auto p-0"
          aria-label={`${name} photographs`}
        >
          {images.map((image, index) => (
            <li key={image.id}>
              <button
                type="button"
                onClick={() => setActiveIndex(index)}
                aria-label={`Show photograph ${index + 1} of ${images.length}`}
                aria-current={index === activeIndex}
                className={`h-20 w-20 overflow-hidden rounded-cn-sm border bg-white transition-colors duration-150 focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-cn-accent ${
                  index === activeIndex
                    ? "border-cn-accent"
                    : "border-cn-rule hover:border-cn-ink-2"
                }`}
              >
                <img
                  src={image.image}
                  alt=""
                  loading="lazy"
                  className="h-full w-full object-contain"
                  referrerPolicy="no-referrer"
                />
              </button>
            </li>
          ))}
        </ul>
      )}
    </div>
  );
}

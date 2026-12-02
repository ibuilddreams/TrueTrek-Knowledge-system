"use client";

import { useQuery } from "@tanstack/react-query";
import { getBrandKit } from "@/services/brandValidatorService";

export const BRAND_KIT_POLL_MS = 2500;

/**
 * Whether anything on the Brand Kit screen is still moving.
 *
 * Read off the server's own `is_working` rather than derived from three
 * statuses in the browser: a kit generates, its review starts by itself a
 * second later and sponsor matching runs after that, and the backend is the
 * only place that knows all three (see `BrandKitSerializer.get_is_working`).
 */
export function isKitWorking(kit) {
  return Boolean(kit?.is_working);
}

/**
 * Polls one kit while anything about it is still running, then stops.
 *
 * One query rather than three, because the kit payload nests its review and
 * its latest sponsor-match run — the same arrangement `useMediaKitReview`
 * uses for a single review row.
 */
export function useBrandKit(kitId, { enabled = true } = {}) {
  return useQuery({
    queryKey: ["brand-kit", kitId],
    queryFn: async () => {
      const response = await getBrandKit(kitId);
      return response?.data || null;
    },
    enabled: enabled && Boolean(kitId),
    refetchInterval: (query) => (isKitWorking(query.state.data) ? BRAND_KIT_POLL_MS : false),
  });
}

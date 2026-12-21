"use client";

import Link from "next/link";
import { Lock } from "lucide-react";
import styles from "./PathwayCard.module.css";
import { ROUTES } from "@/constants/routes";
import { formatCoursePrice } from "@/lib/store";
import { usePathwayPricing } from "@/hooks/usePathwayPricing";

// The bundle price in a pathway card's footer, in its three states: the price
// itself, the locked chip a guest gets instead, and a neutral placeholder
// while the session is still being restored.
//
// Shared by PathwayCard (the /pathways store) and AudiencePathwayCard (the
// audience pages) — both render inside PathwayCard.module.css, and a guest
// should be told the same thing wherever a pathway is shown.
//
// The chip takes a guest to the pricing page, where every bundle's figure is
// published to everybody, rather than opening a sign-in prompt.
export default function PathwayPriceTag({ price }) {
  const { canSeePrice, isResolved } = usePathwayPricing();

  return (
    <>
      <span className={styles.priceLabel}>Bundle price</span>

      {!isResolved ? (
        <span aria-hidden="true" className={styles.pricePlaceholder} />
      ) : canSeePrice ? (
        <span className={styles.price}>{formatCoursePrice(price)}</span>
      ) : (
        // Carries its own stacking context in CSS so it sits above the card's
        // stretched link — the card opens the pathway, this opens /pricing.
        <Link href={ROUTES.PRICING} className={styles.lockedPrice}>
          <Lock aria-hidden="true" className="h-3.5 w-3.5" />
          Sign in to view price
        </Link>
      )}
    </>
  );
}

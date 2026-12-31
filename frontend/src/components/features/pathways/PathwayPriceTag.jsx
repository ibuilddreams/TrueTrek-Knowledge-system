"use client";

import Link from "next/link";
import { Lock, Sparkles } from "lucide-react";
import styles from "./PathwayCard.module.css";
import { ROUTES } from "@/constants/routes";
import { formatCoursePrice } from "@/lib/store";
import {
  formatListPrice,
  membershipOfferShortText,
  pathwayListPrice,
} from "@/data/membershipOffer";
import { usePathwayPricing } from "@/hooks/usePathwayPricing";

// The bundle price in a pathway card's footer, in its three states: the price
// itself, the locked chip a guest gets instead, and a neutral placeholder
// while the session is still being restored.
//
// Rendered by PathwayCard, the /pathways store's card, through
// PathwayCard.module.css. A guest should be told the same thing wherever a
// pathway is shown, which is why this is its own component rather than markup
// in that card.
//
// The chip takes a guest to the pricing page, where every bundle's figure is
// published to everybody, rather than opening a sign-in prompt.
//
// **The membership offer is printed here rather than through the shared
// `PathwayMembershipOffer`**, which every other pathway surface uses. That
// component carries Tailwind classes, and this footer is laid out by a CSS
// module whose colours are re-pointed per tone (`--pc-*`, and the `.cobalt`
// block) — mixing the two would give this one card a line that ignores the
// skin around it. The figures and the wording still come from
// `data/membershipOffer.js`, so the two renderings can only ever say the same
// thing.
//
// Both halves are shown only to a reader who is being shown a price at all:
// an anchor over a withheld figure advertises a discount on a number we are
// not telling them.
export default function PathwayPriceTag({ price, pathway }) {
  const { canSeePrice, isResolved } = usePathwayPricing();

  // `pathway` is what decides whether an anchor is honest (a custom bundle is
  // priced by adding its own courses up and is never quoted against it). The
  // callers that have only a figure still work: `price` alone is read as an
  // ordinary catalog pathway.
  const listPrice = pathwayListPrice(pathway ?? { base_price: price });
  const memberText = membershipOfferShortText();

  return (
    <>
      <span className={styles.priceLabel}>Bundle price</span>

      {!isResolved ? (
        <span aria-hidden="true" className={styles.pricePlaceholder} />
      ) : canSeePrice ? (
        <>
          {listPrice !== null && (
            <s className={styles.listPrice}>
              <span className="sr-only">Usual price </span>
              {formatListPrice()}
            </s>
          )}
          <span className={styles.price}>{formatCoursePrice(price)}</span>
          {memberText && (
            <Link href={ROUTES.PRICING} className={styles.memberNote}>
              <Sparkles aria-hidden="true" className="h-3 w-3 shrink-0" />
              {memberText}
            </Link>
          )}
        </>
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

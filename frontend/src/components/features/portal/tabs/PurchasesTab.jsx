"use client";

import { useState } from "react";
import Link from "next/link";
import { ROUTES } from "@/constants/routes";
import PortalCard from "../shell/PortalCard";
import { PortalPageHead, PortalTabs } from "../shell/PortalUI";
import PurchaseHistoryTable from "../PurchaseHistoryTable";
import StoreOrdersTable from "../StoreOrdersTable";

/**
 * Everything the student has bought, and where each of it has got to.
 *
 * Shaped like `RewardsTab`: one page head, then a card whose tabs swap the
 * two lists. They render *bare* — this screen owns the card they sit in, as
 * the design's `.card.p0` does — so the tab strip and the table read as one
 * surface rather than a bar floating above a second box.
 *
 * **Two tabs rather than one merged list**, and the reason is that they answer
 * two different questions. "Purchases" is the receipt book: every course,
 * pathway, membership and store order this account has paid for, with what it
 * cost and a link to the Stripe receipt. "Store orders" is the parcel tracker:
 * only merch, and about delivery rather than money. A tee bought today appears
 * in both, which is right — being charged and being posted are separate
 * things, and the second takes days longer than the first.
 *
 * Merging them would also have cost something concrete: an order placed before
 * the checkout went through Stripe has no payment behind it, and would simply
 * have vanished from a list built only out of payments.
 */
export default function PurchasesTab() {
  const [tab, setTab] = useState("purchases");

  return (
    <div className="grid grid-cols-[minmax(0,1fr)] gap-6">
      <PortalPageHead
        title="Purchases"
        subtitle="Every course, pathway, membership and store order you've paid for — what it cost, and where it has got to."
      />

      <PortalCard>
        <div className="px-4">
          <PortalTabs
            ariaLabel="Purchase sections"
            options={[
              { value: "purchases", label: "All purchases" },
              { value: "orders", label: "Store orders" },
            ]}
            value={tab}
            onChange={setTab}
          />
        </div>

        {tab === "purchases" && <PurchaseHistoryTable />}
        {tab === "orders" && <StoreOrdersTable />}
      </PortalCard>

      <p className="text-[13px] text-cn-p-muted">
        Something not right?{" "}
        {/* The portal's own inbox rather than an email address: a student
            writing from here is already identified, and the thread sits beside
            the purchase an admin is being asked about. */}
        <Link
          href={`${ROUTES.STUDENT_PORTAL}/messages`}
          className="font-semibold text-cn-p-accent no-underline hover:underline"
        >
          Message us
        </Link>{" "}
        with the reference and we&apos;ll sort it out.
      </p>
    </div>
  );
}

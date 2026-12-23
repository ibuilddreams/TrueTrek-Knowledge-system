"use client";

import { ExternalLink, Receipt } from "lucide-react";
import Modal from "@/components/ui/Modal";
import { formatDateTime } from "@/lib/adminFormatters";
import {
  formatPaymentAmount,
  formatPaymentMethod,
  paymentKindMeta,
} from "@/lib/payments";
import { orderTrackingState } from "@/lib/products";
import OrderTrackingSteps from "./OrderTrackingSteps";
import PurchaseAmountBand from "./PurchaseAmountBand";
import PurchaseDetailsList from "./PurchaseDetailsList";
import PurchaseLineItems from "./PurchaseLineItems";
import PurchaseSection from "./PurchaseSection";

/**
 * One purchase, as the person who paid for it reads it.
 *
 * The admin's version (`admin/PaymentDetailModal`) is a ledger entry: Stripe
 * ids, the fulfilment error, a retry button. This one is a receipt, and the
 * difference is not styling — the server's `MyPaymentSerializer` never sends a
 * student a session id or a payment intent, so there is nothing here to
 * withhold by hand.
 *
 * A merch purchase carries its parcel, because "where is it" is the question
 * a student opens a purchase to ask, and a receipt that answered only "you
 * were charged" would send them to Messages.
 *
 * **The heading is deliberately short.** It used to be the payment's own
 * description, which for merch is "Store order CN-QUR3E8L8" — and a browser
 * breaks a line after a hyphen, so the dialog opened with the reference split
 * across two lines of 28px extrabold type. The identifiers moved to the
 * subtitle and the details list, where an id belongs and where it can be read
 * without being shouted.
 */
export default function PurchaseDetailModal({ isOpen, purchase, onClose }) {
  if (!purchase) return null;

  const kind = paymentKindMeta(purchase.kind);
  const order = purchase.order;
  const tracking = order ? orderTrackingState(order.status) : null;

  // Merch is identified by its order number, so the kind alone is the title
  // and the number goes below it. Everything else is identified by what it
  // is — a course or a pathway name is the one useful heading it could have.
  const title = order ? kind.label : purchase.description || kind.label;
  const subtitle = [
    order ? order.reference : kind.label,
    formatDateTime(purchase.created_at),
  ]
    .filter(Boolean)
    .join(" · ");

  const lines = (purchase.items || []).map((item) => ({
    key: item.id,
    name: item.label,
    quantity: item.quantity,
    amount: formatPaymentAmount(item.line_total, purchase.currency),
    item,
    icon: kind.icon,
  }));

  return (
    <Modal
      isOpen={isOpen}
      onClose={onClose}
      icon={kind.icon}
      title={title}
      subtitle={subtitle}
      maxWidth="max-w-lg"
    >
      <div className="grid gap-5">
        <PurchaseAmountBand
          amount={formatPaymentAmount(purchase.amount, purchase.currency)}
          status={order ? order.status : purchase.status}
        />

        {purchase.buyer_message && (
          <p className="rounded-cn-p-sm border border-cn-p-line bg-cn-p-page p-3.5 text-[13px] leading-relaxed text-cn-p-ink-2">
            {purchase.buyer_message}
          </p>
        )}

        {purchase.is_working && (
          <p className="rounded-cn-p-sm bg-cn-p-warn-bg p-3.5 text-[13px] leading-relaxed text-cn-p-ink-2">
            This purchase is still being confirmed. It will finish on its own —
            there is nothing for you to do.
          </p>
        )}

        <PurchaseSection
          title="What you bought"
          aside={
            lines.length > 1
              ? `${lines.length} items`
              : null
          }
        >
          <PurchaseLineItems lines={lines} />
        </PurchaseSection>

        {order && (
          <PurchaseSection
            title="Where it is"
            aside={
              tracking.position ? `Step ${tracking.position} of ${tracking.total}` : null
            }
          >
            <OrderTrackingSteps status={order.status} />
          </PurchaseSection>
        )}

        <PurchaseSection title="Details" bare>
          <PurchaseDetailsList
            items={[
              { label: "Payment reference", value: purchase.reference, mono: true },
              order && { label: "Order number", value: order.reference, mono: true },
              {
                label: "Paid",
                value: purchase.paid_at ? formatDateTime(purchase.paid_at) : "Not yet",
              },
              { label: "Paid with", value: formatPaymentMethod(purchase) },
            ].filter(Boolean)}
          />
        </PurchaseSection>

        {purchase.receipt_url && (
          <a
            href={purchase.receipt_url}
            target="_blank"
            rel="noopener noreferrer"
            className="inline-flex h-11 w-full items-center justify-center gap-2 rounded-cn-p-sm border border-cn-p-line-2 bg-cn-p-card px-4 text-sm font-semibold text-cn-p-ink no-underline transition-colors duration-150 hover:border-cn-p-accent hover:text-cn-p-accent"
          >
            <Receipt className="h-4 w-4" />
            View your receipt
            <ExternalLink className="h-3.5 w-3.5" />
          </a>
        )}
      </div>
    </Modal>
  );
}

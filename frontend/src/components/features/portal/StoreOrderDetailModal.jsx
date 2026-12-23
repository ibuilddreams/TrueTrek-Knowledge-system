"use client";

import { Package } from "lucide-react";
import Modal from "@/components/ui/Modal";
import { formatDateTime } from "@/lib/adminFormatters";
import { formatProductPrice, orderTrackingState } from "@/lib/products";
import OrderTrackingSteps from "./OrderTrackingSteps";
import PurchaseAmountBand from "./PurchaseAmountBand";
import PurchaseLineItems from "./PurchaseLineItems";
import PurchaseSection from "./PurchaseSection";

/**
 * One merch order: where it is, what is in it, and where it is going.
 *
 * Built from the same blocks as `PurchaseDetailModal` — the band, the
 * sections, the line items, the rail — because a student moving between the
 * two tabs of their Purchases screen should not feel they have changed
 * product. What differs is what each one is *about*: that one is a receipt
 * with a parcel attached, this one is a parcel with a receipt attached, which
 * is why the address is here and the payment method is there.
 *
 * The address is shown back rather than hidden behind an "edit" that does not
 * exist — somebody checking on a parcel is usually checking they typed the
 * right address, and the honest answer to a wrong one is to tell us. The
 * server refuses an address change on a placed order for the same reason: it
 * is what the customer agreed to, and a wrong one is a cancellation and a new
 * order.
 */

function addressLines(order) {
  return [
    order.full_name,
    order.address_line1,
    order.address_line2,
    [order.city, order.state].filter(Boolean).join(", "),
    order.postal_code,
    order.country,
  ].filter(Boolean);
}

export default function StoreOrderDetailModal({ isOpen, order, onClose }) {
  if (!order) return null;

  const tracking = orderTrackingState(order.status);
  const items = order.items || [];
  const hasPostage = Number(order.shipping_amount) > 0;

  const lines = items.map((item) => ({
    key: item.id,
    name: item.product_name,
    meta: item.variant_label || null,
    quantity: item.quantity,
    amount: formatProductPrice(item.line_total),
    // The order's own serializer spells the picture `image_url` too, so the
    // shared thumbnail reads both shapes without either side converting.
    item: { image_url: item.image_url, label: item.product_name },
    icon: Package,
  }));

  return (
    <Modal
      isOpen={isOpen}
      onClose={onClose}
      icon={Package}
      title="Store order"
      subtitle={`${order.reference} · ${formatDateTime(order.created_at)}`}
      maxWidth="max-w-lg"
    >
      <div className="grid gap-5">
        <PurchaseAmountBand
          label="Order total"
          amount={formatProductPrice(order.total)}
          status={order.status}
        />

        <PurchaseSection
          title="Where it is"
          aside={
            tracking.position ? `Step ${tracking.position} of ${tracking.total}` : null
          }
        >
          <OrderTrackingSteps status={order.status} />
        </PurchaseSection>

        <PurchaseSection
          title="What's inside"
          aside={items.length > 1 ? `${items.length} items` : null}
        >
          <PurchaseLineItems lines={lines} />

          <div className="mt-2.5 grid gap-1.5 border-t border-cn-p-line pt-2.5 text-sm">
            <div className="flex items-center justify-between gap-4">
              <span className="text-cn-p-ink-2">Items</span>
              <span className="tabular-nums text-cn-p-ink-2">
                {formatProductPrice(order.subtotal)}
              </span>
            </div>
            <div className="flex items-center justify-between gap-4">
              <span className="text-cn-p-ink-2">Postage</span>
              <span
                className={
                  hasPostage ? "tabular-nums text-cn-p-ink-2" : "text-[13px] text-cn-p-muted"
                }
              >
                {/* Zero means "not set yet", not "free": these are made to
                    order and the shop confirms postage by email before
                    anything is sent. "Free" would be a promise. */}
                {hasPostage
                  ? formatProductPrice(order.shipping_amount)
                  : "Confirmed by email"}
              </span>
            </div>
            <div className="flex items-center justify-between gap-4">
              <b className="text-cn-p-ink">Total</b>
              <b className="tabular-nums text-cn-p-ink">
                {formatProductPrice(order.total)}
              </b>
            </div>
          </div>
        </PurchaseSection>

        <PurchaseSection title="Going to">
          <address className="text-sm leading-relaxed text-cn-p-ink-2 not-italic">
            <span className="block font-semibold text-cn-p-ink">
              {order.full_name}
            </span>
            {addressLines(order)
              .slice(1)
              .map((line) => (
                <span key={line} className="block">
                  {line}
                </span>
              ))}
            {order.phone && <span className="mt-1 block">{order.phone}</span>}
          </address>
          <p className="mt-2.5 border-t border-cn-p-line pt-2.5 text-[13px] text-cn-p-muted">
            Need to change this? Message us before it ships — an address
            can&apos;t be edited once an order is placed.
          </p>
        </PurchaseSection>

        {order.notes && (
          <PurchaseSection title="Your note">
            <p className="text-sm leading-relaxed text-cn-p-ink-2">{order.notes}</p>
          </PurchaseSection>
        )}
      </div>
    </Modal>
  );
}

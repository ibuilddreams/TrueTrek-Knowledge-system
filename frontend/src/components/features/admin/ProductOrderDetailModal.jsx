"use client";

import { useEffect, useState } from "react";
import { useMutation } from "@tanstack/react-query";
import { Check, Receipt, X } from "lucide-react";
import Modal from "@/components/ui/Modal";
import StatusBadge from "@/components/ui/StatusBadge";
import { updateProductOrder } from "@/services/productsService";
import { getApiErrorMessage } from "@/lib/apiErrors";
import { formatDateTime } from "@/lib/adminFormatters";
import { formatProductPrice, ORDER_STATUS_OPTIONS } from "@/lib/products";
import { toastError, toastSuccess } from "@/lib/toast";

const FIELD =
  "w-full rounded-cn-p-sm border border-cn-p-line-2 bg-cn-p-card px-3 py-2.5 text-sm text-cn-p-ink transition placeholder:text-cn-p-muted focus:border-cn-p-accent focus:outline-none disabled:opacity-60";
const LABEL = "mb-1.5 block text-[13px] font-semibold text-cn-p-ink";

function sanitizeDecimalInput(rawValue) {
  const cleaned = rawValue.replace(/[^0-9.]/g, "");
  const [whole, ...rest] = cleaned.split(".");
  return rest.length ? `${whole}.${rest.join("").slice(0, 2)}` : whole;
}

/**
 * One order, and the three things an admin may change about it.
 *
 * The lines, the prices and the address are read-only: they are what the
 * customer agreed to. A wrong address is a cancellation and a new order, not
 * a quiet rewrite of the record — the server enforces the same rule.
 */
export default function ProductOrderDetailModal({ isOpen, order, onClose, onSaved }) {
  const [status, setStatus] = useState("PENDING");
  const [shipping, setShipping] = useState("");
  const [adminNotes, setAdminNotes] = useState("");

  useEffect(() => {
    if (!isOpen || !order) return;
    setStatus(order.status || "PENDING");
    setShipping(order.shipping_amount != null ? String(order.shipping_amount) : "");
    setAdminNotes(order.admin_notes || "");
  }, [isOpen, order]);

  const saveMutation = useMutation({
    mutationFn: (payload) => updateProductOrder(order.id, payload),
  });

  const handleSave = async () => {
    try {
      const response = await saveMutation.mutateAsync({
        status,
        shipping_amount: shipping === "" ? "0" : shipping,
        admin_notes: adminNotes,
      });
      toastSuccess(response?.message || "Order updated.");
      onSaved?.();
      onClose();
    } catch (error) {
      toastError(getApiErrorMessage(error, "Unable to update this order."));
    }
  };

  if (!order) return null;

  const subtotal = Number(order.subtotal || 0);
  const shippingPreview = Number(shipping || 0);

  return (
    <Modal
      isOpen={isOpen}
      onClose={saveMutation.isPending ? undefined : onClose}
      icon={Receipt}
      title={`Order ${order.reference}`}
      subtitle={`Placed ${formatDateTime(order.created_at)}`}
      maxWidth="max-w-2xl"
    >
      <div className="grid gap-5">
        <div className="flex flex-wrap items-center gap-3">
          <StatusBadge tone="cobalt" size="lg" status={order.status} />
          <span className="text-sm text-cn-p-ink-2">
            {order.item_count} item{order.item_count === 1 ? "" : "s"} ·{" "}
            {formatProductPrice(order.total)}
          </span>
        </div>

        <section className="grid gap-2">
          <h3 className="text-[13px] font-semibold text-cn-p-ink">Items</h3>
          <ul className="m-0 grid list-none gap-2 p-0">
            {(order.items || []).map((item) => (
              <li
                key={item.id}
                className="flex items-center justify-between gap-4 rounded-cn-p-sm border border-cn-p-line bg-cn-p-card p-3 text-sm"
              >
                <span className="min-w-0">
                  <b className="block text-cn-p-ink">{item.product_name}</b>
                  <span className="block text-[11px] font-light text-cn-p-ink-2">
                    {item.variant_label ? `${item.variant_label} · ` : ""}
                    {formatProductPrice(item.unit_price)} × {item.quantity}
                  </span>
                </span>
                <b className="flex-none tabular-nums text-cn-p-ink">
                  {formatProductPrice(item.line_total)}
                </b>
              </li>
            ))}
          </ul>
        </section>

        <section className="grid gap-2 rounded-cn-p-sm border border-cn-p-line bg-cn-p-page p-4 text-sm">
          <h3 className="text-[13px] font-semibold text-cn-p-ink">Ship to</h3>
          <p className="text-cn-p-ink">{order.full_name}</p>
          <p className="text-cn-p-ink-2">
            {order.email}
            {order.phone ? ` · ${order.phone}` : ""}
          </p>
          <p className="whitespace-pre-line text-cn-p-ink-2">
            {[
              order.address_line1,
              order.address_line2,
              [order.city, order.state].filter(Boolean).join(", "),
              order.postal_code,
              order.country,
            ]
              .filter(Boolean)
              .join("\n")}
          </p>
          {order.notes && (
            <p className="mt-1 border-t border-cn-p-line pt-2 text-cn-p-ink-2">
              <b className="text-cn-p-ink">Customer note:</b> {order.notes}
            </p>
          )}
        </section>

        <div className="grid grid-cols-1 gap-4 sm:grid-cols-2">
          <div>
            <label className={LABEL} htmlFor="order-status">
              Status
            </label>
            <select
              id="order-status"
              value={status}
              onChange={(event) => setStatus(event.target.value)}
              disabled={saveMutation.isPending}
              className={`${FIELD} cn-p-select`}
            >
              {ORDER_STATUS_OPTIONS.map((option) => (
                <option key={option.value} value={option.value}>
                  {option.label}
                </option>
              ))}
            </select>
          </div>

          <div>
            <label className={LABEL} htmlFor="order-shipping">
              Shipping (USD)
            </label>
            <input
              id="order-shipping"
              type="text"
              inputMode="decimal"
              value={shipping}
              onChange={(event) => setShipping(sanitizeDecimalInput(event.target.value))}
              disabled={saveMutation.isPending}
              placeholder="0.00"
              className={FIELD}
            />
            <p className="mt-1 text-[11px] font-light text-cn-p-ink-2">
              Total becomes {formatProductPrice(subtotal + shippingPreview)}.
            </p>
          </div>
        </div>

        <div>
          <label className={LABEL} htmlFor="order-admin-notes">
            Internal notes
          </label>
          <textarea
            id="order-admin-notes"
            value={adminNotes}
            onChange={(event) => setAdminNotes(event.target.value)}
            disabled={saveMutation.isPending}
            rows={3}
            placeholder="Courier reference, why it was cancelled…"
            className={`${FIELD} resize-none`}
          />
          <p className="mt-1 text-[11px] font-light text-cn-p-ink-2">
            Never shown to the customer.
          </p>
        </div>

        <div className="flex flex-col-reverse gap-3 border-t border-cn-p-line pt-5 sm:flex-row sm:justify-end">
          <button
            type="button"
            onClick={onClose}
            disabled={saveMutation.isPending}
            className="flex items-center justify-center gap-2 rounded-cn-p-sm border border-cn-p-line px-4 py-3 text-sm font-semibold text-cn-p-ink transition-colors hover:bg-cn-p-page disabled:cursor-not-allowed disabled:opacity-60"
          >
            <X className="h-3.5 w-3.5" />
            Close
          </button>
          <button
            type="button"
            onClick={handleSave}
            disabled={saveMutation.isPending}
            className="flex items-center justify-center gap-2 rounded-cn-p-sm bg-cn-p-accent px-6 py-3 text-sm font-semibold text-white transition-colors hover:bg-cn-p-accent-hover disabled:cursor-not-allowed disabled:opacity-60"
          >
            {saveMutation.isPending ? (
              <>
                <div className="h-3.5 w-3.5 animate-spin rounded-full border-2 border-white border-t-transparent" />
                Saving...
              </>
            ) : (
              <>
                <Check className="h-3.5 w-3.5" />
                Save changes
              </>
            )}
          </button>
        </div>
      </div>
    </Modal>
  );
}

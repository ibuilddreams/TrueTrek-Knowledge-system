"use client";

import { useState } from "react";
import { useQuery } from "@tanstack/react-query";
import { AlertCircle, Package, RefreshCw } from "lucide-react";
import { getMyProductOrders } from "@/services/productsService";
import { getApiErrorMessage } from "@/lib/apiErrors";
import { formatDateTime } from "@/lib/adminFormatters";
import { formatProductPrice } from "@/lib/products";
import Loader from "@/components/ui/Loader";
import Pagination from "@/components/ui/Pagination";
import {
  PortalButton,
  PortalEmpty,
  PortalPill,
  PortalTable,
  PortalTd,
  PortalTh,
  PortalTr,
} from "./shell/PortalUI";
import PurchaseThumbnail from "./PurchaseThumbnail";
import StoreOrderDetailModal from "./StoreOrderDetailModal";

const PAGE_SIZE = 10;

const STATUS_TONES = {
  PENDING: "warn",
  PAID: "blue",
  PROCESSING: "blue",
  SHIPPED: "blue",
  DELIVERED: "ok",
  CANCELLED: "neutral",
};

// What each status means to the person waiting for the parcel, rather than to
// the admin who set it. "Paid" is a fact about money; "Payment received" is
// the step on a road, which is what this list is about.
const STATUS_LABELS = {
  PENDING: "Awaiting payment",
  PAID: "Payment received",
  PROCESSING: "Being prepared",
  SHIPPED: "On its way",
  DELIVERED: "Delivered",
  CANCELLED: "Cancelled",
};

/**
 * The student's merch orders, as parcels rather than receipts.
 *
 * It overlaps the Purchases tab by design: a tee bought today is one payment
 * and one parcel, and the two answer different questions. This list exists
 * because it is also the only place an order placed *before* the checkout went
 * through Stripe can still be seen.
 */
export default function StoreOrdersTable() {
  const [page, setPage] = useState(1);
  const [selected, setSelected] = useState(null);

  const { data, isLoading, isError, error, refetch } = useQuery({
    queryKey: ["my-product-orders", page],
    queryFn: async () => {
      const response = await getMyProductOrders({ page, pageSize: PAGE_SIZE });
      return response?.data || { count: 0, results: [] };
    },
  });

  const orders = data?.results || [];
  const count = data?.count || 0;
  const totalPages = Math.max(1, Math.ceil(count / PAGE_SIZE));

  if (isLoading) {
    return (
      <div className="p-10">
        <Loader fullScreen={false} tone="cobalt" label="Loading your orders..." />
      </div>
    );
  }

  if (isError) {
    return (
      <div className="flex flex-col items-center gap-3 p-10 text-center">
        <span className="grid h-10 w-10 place-items-center rounded-cn-p-sm bg-cn-p-bad-bg text-cn-p-bad">
          <AlertCircle className="h-5 w-5" />
        </span>
        <p className="text-sm text-cn-p-ink-2">
          {getApiErrorMessage(error, "Unable to load your orders.")}
        </p>
        <PortalButton size="sm" onClick={() => refetch()}>
          <RefreshCw className="h-3.5 w-3.5" />
          Retry
        </PortalButton>
      </div>
    );
  }

  if (orders.length === 0) {
    return (
      <PortalEmpty
        icon={Package}
        title="No store orders yet"
        text="Anything you order from the store shows up here, with where it has got to."
      />
    );
  }

  return (
    <>
      <PortalTable>
        <thead>
          <tr>
            <PortalTh>Order</PortalTh>
            <PortalTh>Placed</PortalTh>
            <PortalTh align="right">Total</PortalTh>
            <PortalTh>Where it is</PortalTh>
          </tr>
        </thead>
        <tbody>
          {orders.map((order) => {
            const items = order.items || [];
            const lead = items[0];
            // The goods lead and the reference follows, which is the other way
            // round from how this started: a buyer scanning their orders is
            // looking for the hoodie, not for CN-QUR3E8L8.
            const contents = lead
              ? `${lead.product_name}${
                  items.length > 1 ? ` + ${items.length - 1} more` : ""
                }`
              : order.reference;
            return (
            <PortalTr key={order.id} onOpen={() => setSelected(order)}>
              <PortalTd>
                <span className="flex items-center gap-3">
                  <PurchaseThumbnail
                    item={lead ? { image_url: lead.image_url, label: lead.product_name } : null}
                    icon={Package}
                  />
                  <span className="min-w-0">
                    <b className="block truncate font-semibold text-cn-p-ink">
                      {contents}
                    </b>
                    <span className="block truncate text-[13px] text-cn-p-muted">
                      {order.reference}
                      {lead?.variant_label ? ` · ${lead.variant_label}` : ""}
                    </span>
                  </span>
                </span>
              </PortalTd>
              <PortalTd className="text-sm whitespace-nowrap text-cn-p-ink-2">
                {formatDateTime(order.created_at)}
              </PortalTd>
              <PortalTd align="right" numeric>
                <b className="font-bold text-cn-p-ink">
                  {formatProductPrice(order.total)}
                </b>
              </PortalTd>
              <PortalTd>
                <PortalPill tone={STATUS_TONES[order.status] || "neutral"}>
                  {STATUS_LABELS[order.status] || order.status}
                </PortalPill>
              </PortalTd>
            </PortalTr>
            );
          })}
        </tbody>
      </PortalTable>

      <div className="px-5 pb-4">
        <Pagination
          size="lg"
          tone="cobalt"
          page={page}
          totalPages={totalPages}
          onPageChange={setPage}
          totalLabel={`${count} order${count === 1 ? "" : "s"}`}
        />
      </div>

      <StoreOrderDetailModal
        isOpen={Boolean(selected)}
        order={selected}
        onClose={() => setSelected(null)}
      />
    </>
  );
}

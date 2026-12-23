"use client";

import { useState } from "react";
import { useQuery } from "@tanstack/react-query";
import { AlertCircle, RefreshCw, ShoppingBag } from "lucide-react";
import { getMyPayments } from "@/services/paymentsService";
import { getApiErrorMessage } from "@/lib/apiErrors";
import { formatDateTime } from "@/lib/adminFormatters";
import {
  formatPaymentAmount,
  paymentKindMeta,
  purchaseSubtitle,
  purchaseTitle,
} from "@/lib/payments";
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
import PurchaseDetailModal from "./PurchaseDetailModal";
import PurchaseThumbnail from "./PurchaseThumbnail";

const PAGE_SIZE = 10;

// Shaped like `RedemptionHistoryTable`, which is the portal's pattern for
// "a list of things you asked for and where each has got to". Rendered bare —
// `PurchasesTab` owns the card around it.

const PAYMENT_TONES = {
  PAID: "ok",
  PENDING: "warn",
  REFUNDED: "neutral",
};

// A merch purchase answers a different question from a course one: the money
// cleared days ago and what the student wants to know is where the parcel is.
// So the pill follows the order where there is one.
const ORDER_TONES = {
  PENDING: "warn",
  PAID: "blue",
  PROCESSING: "blue",
  SHIPPED: "blue",
  DELIVERED: "ok",
  CANCELLED: "neutral",
};

function sentenceCase(value) {
  if (!value) return "—";
  return value.charAt(0) + value.slice(1).toLowerCase().replace(/_/g, " ");
}

function statusFor(purchase) {
  const order = purchase.order;
  if (order) {
    return { tone: ORDER_TONES[order.status] || "neutral", label: sentenceCase(order.status) };
  }
  // "Paid" on its own would be a half-truth for the moment between the money
  // landing and the thing being handed over, which is the one state a student
  // might otherwise refresh at.
  if (purchase.status === "PAID" && !purchase.is_fulfilled) {
    return { tone: "warn", label: "Finishing up" };
  }
  return {
    tone: PAYMENT_TONES[purchase.status] || "neutral",
    label: sentenceCase(purchase.status),
  };
}

export default function PurchaseHistoryTable() {
  const [page, setPage] = useState(1);
  const [selected, setSelected] = useState(null);

  const { data, isLoading, isError, error, refetch } = useQuery({
    queryKey: ["my-payments", page],
    queryFn: async () => {
      const response = await getMyPayments({ page, pageSize: PAGE_SIZE });
      return response?.data || { count: 0, results: [] };
    },
  });

  const purchases = data?.results || [];
  const count = data?.count || 0;
  const totalPages = Math.max(1, Math.ceil(count / PAGE_SIZE));

  if (isLoading) {
    return (
      <div className="p-10">
        <Loader fullScreen={false} tone="cobalt" label="Loading your purchases..." />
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
          {getApiErrorMessage(error, "Unable to load your purchases.")}
        </p>
        <PortalButton size="sm" onClick={() => refetch()}>
          <RefreshCw className="h-3.5 w-3.5" />
          Retry
        </PortalButton>
      </div>
    );
  }

  if (purchases.length === 0) {
    return (
      <PortalEmpty
        icon={ShoppingBag}
        title="Nothing bought yet"
        text="Courses, pathways, memberships and anything from the store will appear here with its receipt."
      />
    );
  }

  return (
    <>
      <PortalTable>
        <thead>
          <tr>
            <PortalTh>What you bought</PortalTh>
            <PortalTh>Date</PortalTh>
            <PortalTh align="right">Amount</PortalTh>
            <PortalTh>Status</PortalTh>
          </tr>
        </thead>
        <tbody>
          {purchases.map((purchase) => {
            const kind = paymentKindMeta(purchase.kind);
            const status = statusFor(purchase);
            // The first line is what the row shows a picture of: for merch
            // that is the product, which is the thing a buyer recognises.
            const lead = (purchase.items || [])[0];
            return (
              <PortalTr key={purchase.reference} onOpen={() => setSelected(purchase)}>
                <PortalTd>
                  <span className="flex items-center gap-3">
                    <PurchaseThumbnail item={lead} icon={kind.icon} />
                    <span className="min-w-0">
                      <b className="block truncate font-semibold text-cn-p-ink">
                        {purchaseTitle(purchase)}
                      </b>
                      <span className="block truncate text-[13px] text-cn-p-muted">
                        {purchaseSubtitle(purchase)}
                      </span>
                    </span>
                  </span>
                </PortalTd>
                <PortalTd className="text-sm whitespace-nowrap text-cn-p-ink-2">
                  {formatDateTime(purchase.created_at)}
                </PortalTd>
                <PortalTd align="right" numeric>
                  <b className="font-bold text-cn-p-ink">
                    {formatPaymentAmount(purchase.amount, purchase.currency)}
                  </b>
                </PortalTd>
                <PortalTd>
                  <PortalPill tone={status.tone}>{status.label}</PortalPill>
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
          totalLabel={`${count} purchase${count === 1 ? "" : "s"}`}
        />
      </div>

      <PurchaseDetailModal
        isOpen={Boolean(selected)}
        purchase={selected}
        onClose={() => setSelected(null)}
      />
    </>
  );
}

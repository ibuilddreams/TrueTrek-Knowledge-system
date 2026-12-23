"use client";

import { useMutation } from "@tanstack/react-query";
import { AlertTriangle, ExternalLink, Receipt, RefreshCw } from "lucide-react";
import Modal from "@/components/ui/Modal";
import { retryPaymentFulfilment } from "@/services/paymentsService";
import { getApiErrorMessage } from "@/lib/apiErrors";
import { formatDateTime } from "@/lib/adminFormatters";
import {
  formatPaymentAmount,
  formatPaymentMethod,
  paymentKindMeta,
  purchaseTitle,
} from "@/lib/payments";
import { toastError, toastSuccess } from "@/lib/toast";
import { PortalPill } from "@/components/features/portal/shell/PortalUI";
import PurchaseAmountBand from "@/components/features/portal/PurchaseAmountBand";
import PurchaseDetailsList from "@/components/features/portal/PurchaseDetailsList";
import PurchaseLineItems from "@/components/features/portal/PurchaseLineItems";
import PurchaseSection from "@/components/features/portal/PurchaseSection";

/**
 * One payment, in full, for the person who has to answer for it.
 *
 * Built from the **same blocks as the student's own receipt**
 * (`portal/Purchase*`) — the admin portal already imports across that edge for
 * `PortalPageHead` and the rest, and a payment described two different ways on
 * two screens is how two screens come to disagree. What differs is what each
 * is *for*: a buyer gets a receipt, an admin gets the ledger entry, so this
 * one adds the Stripe handles, the fulfilment failure and the one action that
 * fixes it.
 *
 * Read-only apart from that retry. A payment is a record of money moving, and
 * an editable one would be a worse record; a refund is issued in Stripe (heard
 * here as `charge.refunded`), and revoking what a refunded purchase granted is
 * done in the screen that owns it — the rule `quests.AdminQuestSubmissionsView`
 * already keeps for a points payout.
 *
 * The heading is the **goods**, not the payment's description. For merch that
 * description is "Store order CN-QUR3E8L8", which breaks across two lines of
 * 28px type at the hyphen and tells a reader nothing the row below does not.
 */
export default function PaymentDetailModal({ isOpen, payment, onClose, onChanged }) {
  const retryMutation = useMutation({
    mutationFn: () => retryPaymentFulfilment(payment.id),
  });

  if (!payment) return null;

  const kind = paymentKindMeta(payment.kind);

  const handleRetry = async () => {
    try {
      const response = await retryMutation.mutateAsync();
      toastSuccess(response?.message || "Payment fulfilled.");
      onChanged?.();
      onClose();
    } catch (error) {
      toastError(getApiErrorMessage(error, "That could not be fulfilled."));
    }
  };

  const lines = (payment.items || []).map((item) => ({
    key: item.id,
    name: item.label,
    quantity: item.quantity,
    amount: formatPaymentAmount(item.line_total, payment.currency),
    item,
    icon: kind.icon,
  }));

  // Stripe reporting something other than what we asked for is the one
  // discrepancy this screen exists to surface, so it is reported as its own
  // row rather than quietly replacing the total.
  const receivedDiffers =
    payment.status === "PAID" &&
    Number(payment.amount_received) !== Number(payment.amount);

  const deliveryTone = payment.needs_attention
    ? "warn"
    : payment.is_fulfilled
      ? "ok"
      : "neutral";
  const deliveryLabel = payment.needs_attention
    ? "Not delivered"
    : payment.is_fulfilled
      ? "Delivered"
      : "Nothing to deliver yet";

  return (
    <Modal
      isOpen={isOpen}
      onClose={retryMutation.isPending ? undefined : onClose}
      icon={kind.icon}
      title={purchaseTitle(payment)}
      subtitle={`${kind.label} · ${payment.reference} · ${formatDateTime(payment.created_at)}`}
      maxWidth="max-w-2xl"
    >
      <div className="grid gap-5">
        <PurchaseAmountBand
          label="Charged"
          amount={formatPaymentAmount(payment.amount, payment.currency)}
          status={payment.status}
        />

        {payment.needs_attention && (
          <div className="flex items-start gap-3 rounded-cn-p-sm border border-cn-p-warn/30 bg-cn-p-warn-bg p-3.5">
            <AlertTriangle
              aria-hidden="true"
              className="mt-0.5 h-4 w-4 flex-none text-cn-p-warn"
            />
            <div className="grid gap-2">
              <p className="text-sm leading-relaxed text-cn-p-ink">
                <b>This was paid and not delivered.</b>{" "}
                {payment.fulfillment_error ||
                  "Nothing was recorded about why — try again and the reason will be."}
              </p>
              <p className="text-[13px] text-cn-p-ink-2">
                Fix the cause first (republish the course, re-add the pathway),
                then hand it over. The buyer is not charged again.
              </p>
              <button
                type="button"
                onClick={handleRetry}
                disabled={retryMutation.isPending}
                className="inline-flex h-10 w-fit items-center justify-center gap-2 rounded-cn-p-sm bg-cn-p-accent px-4 text-sm font-semibold text-white transition-colors duration-150 hover:bg-cn-p-accent-hover disabled:opacity-60"
              >
                <RefreshCw
                  className={`h-4 w-4 ${retryMutation.isPending ? "animate-spin" : ""}`}
                />
                {retryMutation.isPending ? "Delivering…" : "Deliver it now"}
              </button>
            </div>
          </div>
        )}

        {payment.failure_message && (
          <p className="rounded-cn-p-sm border border-cn-p-line bg-cn-p-page p-3.5 text-[13px] leading-relaxed text-cn-p-ink-2">
            <b className="font-semibold text-cn-p-ink">Stripe said:</b>{" "}
            {payment.failure_message}
          </p>
        )}

        <PurchaseSection
          title="What was bought"
          aside={lines.length > 1 ? `${lines.length} items` : null}
        >
          <PurchaseLineItems
            lines={lines}
            total={
              lines.length > 1
                ? formatPaymentAmount(payment.amount, payment.currency)
                : null
            }
          />
        </PurchaseSection>

        <PurchaseSection title="Who paid" bare>
          <PurchaseDetailsList
            items={[
              { label: "Name", value: payment.buyer_name || "—" },
              { label: "Email", value: payment.buyer_email || "—" },
              {
                label: "Account",
                value: payment.buyer_id
                  ? `#${payment.buyer_id} · ${payment.buyer_role}`
                  : "Guest — no account",
              },
              { label: "Paid with", value: formatPaymentMethod(payment) || "—" },
              receivedDiffers && {
                label: "Amount received",
                value: `${formatPaymentAmount(
                  payment.amount_received,
                  payment.currency,
                )} — differs from what was charged`,
              },
            ].filter(Boolean)}
          />
        </PurchaseSection>

        <PurchaseSection title="Timeline" bare>
          <PurchaseDetailsList
            items={[
              { label: "Started", value: formatDateTime(payment.created_at) },
              {
                label: "Paid",
                value: payment.paid_at ? formatDateTime(payment.paid_at) : "—",
              },
              {
                label: "Delivered",
                value: payment.fulfilled_at
                  ? formatDateTime(payment.fulfilled_at)
                  : "Not yet",
              },
              {
                label: "Delivery state",
                // A `PortalPill` with the tone named outright rather than
                // `StatusBadge`: "Not delivered" is not one of the statuses
                // that component knows, so it would paint the one row that
                // matters a quiet neutral grey.
                value: (
                  <PortalPill tone={deliveryTone}>{deliveryLabel}</PortalPill>
                ),
              },
            ]}
          />
        </PurchaseSection>

        {/* The Stripe handles live here and nowhere a buyer can see them —
            this is the one screen where somebody pastes one into the Stripe
            dashboard, which is why they are monospaced and selectable rather
            than tucked behind a link. */}
        <PurchaseSection title="In Stripe" bare>
          <PurchaseDetailsList
            items={[
              {
                label: "Payment intent",
                value: payment.stripe_payment_intent_id || "—",
                mono: true,
              },
              {
                label: "Checkout session",
                value: payment.stripe_session_id || "—",
                mono: true,
              },
            ]}
          />
        </PurchaseSection>

        {payment.receipt_url && (
          <a
            href={payment.receipt_url}
            target="_blank"
            rel="noopener noreferrer"
            className="inline-flex h-11 w-full items-center justify-center gap-2 rounded-cn-p-sm border border-cn-p-line-2 bg-cn-p-card px-4 text-sm font-semibold text-cn-p-ink no-underline transition-colors duration-150 hover:border-cn-p-accent hover:text-cn-p-accent"
          >
            <Receipt className="h-4 w-4" />
            Open the Stripe receipt
            <ExternalLink className="h-3.5 w-3.5" />
          </a>
        )}
      </div>
    </Modal>
  );
}

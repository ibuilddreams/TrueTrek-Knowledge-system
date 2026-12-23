"use client";

import { useEffect, useMemo, useState } from "react";
import { keepPreviousData, useQuery, useQueryClient } from "@tanstack/react-query";
import {
  AlertTriangle,
  BadgeDollarSign,
  Eye,
  Undo2,
  Wallet,
} from "lucide-react";
import { useDebouncedValue } from "@/hooks/useDebouncedValue";
import {
  getAdminPaymentStats,
  getAdminPayments,
} from "@/services/paymentsService";
import { getApiErrorMessage } from "@/lib/apiErrors";
import { formatDateTime } from "@/lib/adminFormatters";
import {
  PAYMENT_KIND_OPTIONS,
  PAYMENT_STATUS_OPTIONS,
  formatPaymentAmount,
  paymentKindMeta,
} from "@/lib/payments";
import SearchBar from "@/components/ui/SearchBar";
import SearchableSelect from "@/components/ui/SearchableSelect";
import DataTable from "@/components/ui/DataTable";
import Pagination from "@/components/ui/Pagination";
import StatusBadge from "@/components/ui/StatusBadge";
import ActionMenu from "@/components/ui/ActionMenu";
import StatCard from "@/components/ui/StatCard";
import { PortalPageHead } from "@/components/features/portal/shell/PortalUI";
import PaymentDetailModal from "@/components/features/admin/PaymentDetailModal";

/**
 * Admin → Payments: every payment the product has taken, in one table.
 *
 * It is one table rather than four because the question an admin arrives with
 * is "who paid us, for what, when, and how much" — and the four things this
 * product sells each keep their own record of what was *granted* and none of
 * what was *charged*. Store orders still have their own screen, which is
 * about postage and dispatch; this is about money.
 *
 * Read-only apart from one action, for the reason `PaymentDetailModal`
 * documents. The filter worth knowing about is **Needs attention**: a payment
 * that was taken and whose purchase then failed to be handed over. Those are
 * the only rows on this screen that are waiting on a person.
 */

const PAGE_SIZE = 10;

const STATUS_FILTER_OPTIONS = [
  { value: "", label: "All statuses" },
  ...PAYMENT_STATUS_OPTIONS,
];

const KIND_FILTER_OPTIONS = [
  { value: "", label: "All purchases" },
  ...PAYMENT_KIND_OPTIONS,
];

const DATE_FIELD =
  "h-10 w-full rounded-cn-p-sm border border-cn-p-line-2 bg-cn-p-card px-3 text-sm text-cn-p-ink transition focus:border-cn-p-accent focus:outline-none";

export default function PaymentsTab() {
  const queryClient = useQueryClient();

  const [searchInput, setSearchInput] = useState("");
  const debouncedSearch = useDebouncedValue(searchInput, 300);
  const [statusFilter, setStatusFilter] = useState("");
  const [kindFilter, setKindFilter] = useState("");
  const [needsAttention, setNeedsAttention] = useState(false);
  const [dateFrom, setDateFrom] = useState("");
  const [dateTo, setDateTo] = useState("");
  const [page, setPage] = useState(1);
  const [openPayment, setOpenPayment] = useState(null);

  useEffect(() => {
    setPage(1);
  }, [debouncedSearch, statusFilter, kindFilter, needsAttention, dateFrom, dateTo]);

  const { data, isLoading, isError, error, refetch } = useQuery({
    queryKey: [
      "admin-payments",
      page,
      debouncedSearch.trim(),
      statusFilter,
      kindFilter,
      needsAttention,
      dateFrom,
      dateTo,
    ],
    queryFn: async () => {
      const response = await getAdminPayments({
        page,
        pageSize: PAGE_SIZE,
        search: debouncedSearch.trim() || undefined,
        status: statusFilter || undefined,
        kind: kindFilter || undefined,
        needsAttention: needsAttention || undefined,
        dateFrom: dateFrom || undefined,
        dateTo: dateTo || undefined,
      });
      return response?.data || { results: [], count: 0 };
    },
    placeholderData: keepPreviousData,
  });

  const { data: stats } = useQuery({
    queryKey: ["admin-payment-stats"],
    queryFn: async () => (await getAdminPaymentStats())?.data || {},
    staleTime: 60 * 1000,
  });

  // Memoised so the sync effect below runs when the rows actually change
  // rather than on every render.
  const payments = useMemo(() => data?.results || [], [data]);
  const total = data?.count || 0;
  const totalPages = Math.max(1, Math.ceil(total / PAGE_SIZE));
  const currency = stats?.currency || "USD";

  const invalidate = () => {
    queryClient.invalidateQueries({ queryKey: ["admin-payments"] });
    queryClient.invalidateQueries({ queryKey: ["admin-payment-stats"] });
  };

  // The modal holds a row from the page it was opened on, so once the list has
  // been refreshed the open payment is re-read out of it rather than left
  // showing the state it had before a retry.
  useEffect(() => {
    if (!openPayment) return;
    const fresh = payments.find((row) => row.id === openPayment.id);
    if (fresh && fresh !== openPayment) setOpenPayment(fresh);
  }, [payments, openPayment]);

  const columns = [
    {
      key: "reference",
      header: "Payment",
      render: (payment) => {
        const kind = paymentKindMeta(payment.kind);
        const Icon = kind.icon;
        return (
          <div className="flex items-start gap-2.5">
            <span
              aria-hidden="true"
              className="mt-0.5 grid h-7 w-7 flex-none place-items-center rounded-cn-p-sm bg-cn-p-soft text-cn-p-soft-ink"
            >
              <Icon className="h-3.5 w-3.5" />
            </span>
            <div className="min-w-0">
              <span className="block font-semibold text-cn-p-ink">
                {payment.reference}
              </span>
              <span className="block text-[11px] font-light text-cn-p-ink-2">
                {kind.label}
              </span>
            </div>
          </div>
        );
      },
    },
    {
      key: "buyer",
      header: "Who",
      render: (payment) => (
        <div className="min-w-0">
          <span className="block truncate text-cn-p-ink">
            {payment.buyer_name || "—"}
          </span>
          <span className="block max-w-xs truncate text-[11px] font-light text-cn-p-ink-2">
            {payment.buyer_email || "—"}
            {payment.buyer_id ? "" : " · guest"}
          </span>
        </div>
      ),
    },
    {
      key: "description",
      header: "What",
      render: (payment) => (
        <span className="block max-w-xs truncate text-[11px] text-cn-p-ink-2">
          {payment.description || "—"}
        </span>
      ),
    },
    {
      key: "amount",
      header: "Amount",
      render: (payment) => (
        <span className="font-bold tabular-nums text-cn-p-ink">
          {formatPaymentAmount(payment.amount, payment.currency)}
        </span>
      ),
    },
    {
      key: "status",
      header: "Status",
      render: (payment) => (
        <div className="flex flex-wrap items-center gap-1.5">
          <StatusBadge tone="cobalt" size="lg" status={payment.status} />
          {payment.needs_attention && (
            <span className="inline-flex h-6 flex-none items-center gap-1 rounded-full bg-cn-p-warn-bg px-2.5 text-xs font-semibold whitespace-nowrap text-cn-p-warn">
              <AlertTriangle className="h-3 w-3" />
              Not delivered
            </span>
          )}
        </div>
      ),
    },
    {
      key: "created_at",
      header: "Date",
      render: (payment) => formatDateTime(payment.created_at),
    },
    {
      key: "actions",
      header: "Actions",
      render: (payment) => (
        <ActionMenu
          actions={[
            {
              key: "open",
              label: "View payment",
              icon: Eye,
              onSelect: () => setOpenPayment(payment),
            },
          ]}
        />
      ),
    },
  ];

  return (
    <div className="grid grid-cols-[minmax(0,1fr)] gap-6">
      <PortalPageHead
        title="Payments"
        subtitle="Every course, pathway, membership and store order anybody has paid for. Cards are taken by Stripe — nothing about a card is stored here."
      />

      {stats && stats.gateway_configured === false && (
        <div className="flex items-start gap-3 rounded-cn-p border border-cn-p-warn/30 bg-cn-p-warn-bg p-4">
          <AlertTriangle
            aria-hidden="true"
            className="mt-0.5 h-4 w-4 flex-none text-cn-p-warn"
          />
          <p className="text-sm leading-relaxed text-cn-p-ink">
            <b>Stripe isn&apos;t configured on this server.</b> Buy buttons will
            refuse until <code>STRIPE_SECRET_KEY</code> is set in the backend&apos;s
            environment. Payments already taken are still listed below.
          </p>
        </div>
      )}

      <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 xl:grid-cols-4">
        <StatCard
          tone="cobalt"
          size="lg"
          label="Revenue"
          value={formatPaymentAmount(stats?.revenue ?? 0, currency)}
          icon={Wallet}
          accent="emerald"
          hint="Paid, excluding refunds"
        />
        <StatCard
          tone="cobalt"
          size="lg"
          label="Payments taken"
          value={stats?.paid_payments ?? 0}
          icon={BadgeDollarSign}
          accent="stone"
          hint={`${stats?.total_payments ?? 0} attempted`}
        />
        <StatCard
          tone="cobalt"
          size="lg"
          label="Needs attention"
          value={stats?.needs_attention ?? 0}
          icon={AlertTriangle}
          accent="amber"
          hint="Paid, not yet delivered"
        />
        <StatCard
          tone="cobalt"
          size="lg"
          label="Refunded"
          value={formatPaymentAmount(stats?.refunded_value ?? 0, currency)}
          icon={Undo2}
          accent="stone"
          hint={`${stats?.refunded_payments ?? 0} payment${
            (stats?.refunded_payments ?? 0) === 1 ? "" : "s"
          }`}
        />
      </div>

      <div className="grid gap-3 rounded-cn-p border border-cn-p-line bg-cn-p-card p-4">
        <div className="flex flex-col gap-3 sm:flex-row sm:items-center">
          <SearchBar
            tone="cobalt"
            size="lg"
            value={searchInput}
            onChange={setSearchInput}
            placeholder="Search by reference, name, email or what was bought..."
          />
          <div className="w-full shrink-0 sm:w-48">
            <SearchableSelect
              tone="cobalt"
              size="lg"
              placeholder="All purchases"
              options={KIND_FILTER_OPTIONS}
              value={kindFilter}
              onChange={setKindFilter}
            />
          </div>
          <div className="w-full shrink-0 sm:w-44">
            <SearchableSelect
              tone="cobalt"
              size="lg"
              placeholder="All statuses"
              options={STATUS_FILTER_OPTIONS}
              value={statusFilter}
              onChange={setStatusFilter}
            />
          </div>
        </div>

        <div className="flex flex-col gap-3 sm:flex-row sm:items-center sm:justify-between">
          <div className="flex items-center gap-2">
            <label className="text-[13px] font-semibold text-cn-p-ink-2" htmlFor="payments-from">
              From
            </label>
            <input
              id="payments-from"
              type="date"
              value={dateFrom}
              onChange={(event) => setDateFrom(event.target.value)}
              className={`${DATE_FIELD} sm:w-40`}
            />
            <label className="text-[13px] font-semibold text-cn-p-ink-2" htmlFor="payments-to">
              to
            </label>
            <input
              id="payments-to"
              type="date"
              value={dateTo}
              onChange={(event) => setDateTo(event.target.value)}
              className={`${DATE_FIELD} sm:w-40`}
            />
          </div>

          {/* The only filter that answers a question somebody is waiting on. */}
          <label className="inline-flex cursor-pointer items-center gap-2 text-[13px] font-semibold text-cn-p-ink">
            <input
              type="checkbox"
              checked={needsAttention}
              onChange={(event) => setNeedsAttention(event.target.checked)}
              className="h-4 w-4 accent-cn-p-accent"
            />
            Paid but not delivered
          </label>
        </div>
      </div>

      <div className="overflow-hidden rounded-cn-p border border-cn-p-line bg-cn-p-card">
        <DataTable
          tone="cobalt"
          size="lg"
          columns={columns}
          rows={payments}
          isLoading={isLoading}
          error={isError ? getApiErrorMessage(error, "Unable to load payments.") : null}
          onRetry={refetch}
          emptyLabel="No payments yet."
          onRowClick={(payment) => setOpenPayment(payment)}
        />
        <div className="px-4 pb-4">
          <Pagination
            tone="cobalt"
            size="lg"
            page={page}
            totalPages={totalPages}
            onPageChange={setPage}
            totalLabel={`${total} payment${total === 1 ? "" : "s"}`}
          />
        </div>
      </div>

      <PaymentDetailModal
        isOpen={Boolean(openPayment)}
        payment={openPayment}
        onClose={() => setOpenPayment(null)}
        onChanged={invalidate}
      />
    </div>
  );
}

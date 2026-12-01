"use client";

import { useEffect, useMemo, useState } from "react";
import { keepPreviousData, useQuery, useQueryClient } from "@tanstack/react-query";
import { Eye, Package, Receipt, ShoppingCart, Wallet } from "lucide-react";
import { useDebouncedValue } from "@/hooks/useDebouncedValue";
import {
  getAdminProductOrders,
  getAdminProductStats,
} from "@/services/productsService";
import { getApiErrorMessage } from "@/lib/apiErrors";
import { formatDateTime } from "@/lib/adminFormatters";
import { formatProductPrice, ORDER_STATUS_OPTIONS } from "@/lib/products";
import SearchBar from "@/components/ui/SearchBar";
import SearchableSelect from "@/components/ui/SearchableSelect";
import DataTable from "@/components/ui/DataTable";
import Pagination from "@/components/ui/Pagination";
import StatusBadge from "@/components/ui/StatusBadge";
import ActionMenu from "@/components/ui/ActionMenu";
import StatCard from "@/components/ui/StatCard";
import { PortalPageHead } from "@/components/features/portal/shell/PortalUI";
import ProductOrderDetailModal from "@/components/features/admin/ProductOrderDetailModal";

const PAGE_SIZE = 10;

const STATUS_FILTER_OPTIONS = [
  { value: "", label: "All statuses" },
  ...ORDER_STATUS_OPTIONS,
];

export default function ProductOrdersTab() {
  const queryClient = useQueryClient();

  const [searchInput, setSearchInput] = useState("");
  const debouncedSearch = useDebouncedValue(searchInput, 300);
  const [statusFilter, setStatusFilter] = useState("");
  const [page, setPage] = useState(1);
  const [openOrder, setOpenOrder] = useState(null);

  useEffect(() => {
    setPage(1);
  }, [debouncedSearch, statusFilter]);

  const { data, isLoading, isError, error, refetch } = useQuery({
    queryKey: ["admin-product-orders", page, debouncedSearch.trim(), statusFilter],
    queryFn: async () => {
      const response = await getAdminProductOrders({
        page,
        pageSize: PAGE_SIZE,
        search: debouncedSearch.trim() || undefined,
        status: statusFilter || undefined,
      });
      return response?.data || { results: [], count: 0 };
    },
    placeholderData: keepPreviousData,
  });

  const { data: stats } = useQuery({
    queryKey: ["admin-product-stats"],
    queryFn: async () => (await getAdminProductStats())?.data || {},
    staleTime: 60 * 1000,
  });

  // Memoised so the sync effect below runs when the rows actually change
  // rather than on every render.
  const orders = useMemo(() => data?.results || [], [data]);
  const total = data?.count || 0;
  const totalPages = Math.max(1, Math.ceil(total / PAGE_SIZE));

  const invalidate = () => {
    queryClient.invalidateQueries({ queryKey: ["admin-product-orders"] });
    queryClient.invalidateQueries({ queryKey: ["admin-product-stats"] });
  };

  // The modal holds a row from the page it was opened on, so once the list
  // has been refreshed the open order is re-read out of it rather than left
  // showing the status it had before the save.
  useEffect(() => {
    if (!openOrder) return;
    const fresh = orders.find((row) => row.id === openOrder.id);
    if (fresh && fresh !== openOrder) setOpenOrder(fresh);
  }, [orders, openOrder]);

  const columns = [
    {
      key: "reference",
      header: "Order",
      render: (order) => (
        <div>
          <span className="font-semibold text-cn-p-ink">{order.reference}</span>
          <p className="text-[11px] font-light text-cn-p-ink-2">
            {order.item_count} item{order.item_count === 1 ? "" : "s"}
          </p>
        </div>
      ),
    },
    {
      key: "customer",
      header: "Customer",
      render: (order) => (
        <div className="min-w-0">
          <span className="block truncate text-cn-p-ink">{order.full_name}</span>
          <span className="block max-w-xs truncate text-[11px] font-light text-cn-p-ink-2">
            {order.email}
            {order.customer ? "" : " · guest"}
          </span>
        </div>
      ),
    },
    {
      key: "items",
      header: "Contents",
      render: (order) => (
        <span className="block max-w-xs truncate text-[11px] text-cn-p-ink-2">
          {(order.items || [])
            .map(
              (item) =>
                `${item.product_name}${item.variant_label ? ` (${item.variant_label})` : ""} ×${item.quantity}`,
            )
            .join(", ")}
        </span>
      ),
    },
    {
      key: "total",
      header: "Total",
      render: (order) => (
        <span className="font-bold tabular-nums text-cn-p-ink">
          {formatProductPrice(order.total)}
        </span>
      ),
    },
    {
      key: "status",
      header: "Status",
      render: (order) => <StatusBadge tone="cobalt" size="lg" status={order.status} />,
    },
    {
      key: "created_at",
      header: "Placed",
      render: (order) => formatDateTime(order.created_at),
    },
    {
      key: "actions",
      header: "Actions",
      render: (order) => (
        <ActionMenu
          actions={[
            {
              key: "open",
              label: "View order",
              icon: Eye,
              onSelect: () => setOpenOrder(order),
            },
          ]}
        />
      ),
    },
  ];

  return (
    <div className="grid grid-cols-[minmax(0,1fr)] gap-6">
      <PortalPageHead
        title="Store orders"
        subtitle="Everything bought from the public shop. No card is taken online — confirm postage and payment by email, then move the order on."
      />

      <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 xl:grid-cols-4">
        <StatCard
          tone="cobalt"
          size="lg"
          label="Orders"
          value={stats?.total_orders ?? 0}
          icon={ShoppingCart}
          accent="amber"
          hint="Excluding cancelled"
        />
        <StatCard
          tone="cobalt"
          size="lg"
          label="Awaiting action"
          value={stats?.pending_orders ?? 0}
          icon={Receipt}
          accent="stone"
          hint="Still pending"
        />
        <StatCard
          tone="cobalt"
          size="lg"
          label="Order value"
          value={formatProductPrice(stats?.revenue ?? 0)}
          icon={Wallet}
          accent="emerald"
          hint="Excluding cancelled"
        />
        <StatCard
          tone="cobalt"
          size="lg"
          label="Published products"
          value={stats?.published_products ?? 0}
          icon={Package}
          accent="stone"
          hint={`${stats?.draft_products ?? 0} still in draft`}
        />
      </div>

      <div className="flex flex-col gap-3 rounded-cn-p border border-cn-p-line bg-cn-p-card p-4 sm:flex-row sm:items-center sm:justify-between">
        <div className="flex min-w-0 flex-1 flex-col gap-3 sm:flex-row sm:items-center">
          <SearchBar
            tone="cobalt"
            size="lg"
            value={searchInput}
            onChange={setSearchInput}
            placeholder="Search by reference, name, email or product..."
          />
          <div className="w-full shrink-0 sm:w-56">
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
      </div>

      <div className="overflow-hidden rounded-cn-p border border-cn-p-line bg-cn-p-card">
        <DataTable
          tone="cobalt"
          size="lg"
          columns={columns}
          rows={orders}
          isLoading={isLoading}
          error={isError ? getApiErrorMessage(error, "Unable to load orders.") : null}
          onRetry={refetch}
          emptyLabel="No orders yet."
          onRowClick={(order) => setOpenOrder(order)}
        />
        <div className="px-4 pb-4">
          <Pagination
            tone="cobalt"
            size="lg"
            page={page}
            totalPages={totalPages}
            onPageChange={setPage}
            totalLabel={`${total} order${total === 1 ? "" : "s"}`}
          />
        </div>
      </div>

      <ProductOrderDetailModal
        isOpen={Boolean(openOrder)}
        order={openOrder}
        onClose={() => setOpenOrder(null)}
        onSaved={invalidate}
      />
    </div>
  );
}

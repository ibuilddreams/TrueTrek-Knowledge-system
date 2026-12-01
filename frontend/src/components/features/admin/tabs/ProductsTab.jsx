"use client";

import { useEffect, useMemo, useState } from "react";
import { keepPreviousData, useQuery, useQueryClient } from "@tanstack/react-query";
import { Edit3, Folder, Images, Layers, Package, Trash2 } from "lucide-react";
import { useDebouncedValue } from "@/hooks/useDebouncedValue";
import {
  deleteProduct,
  getAdminProducts,
  getProductCategories,
} from "@/services/productsService";
import { getApiErrorMessage } from "@/lib/apiErrors";
import { formatDate } from "@/lib/adminFormatters";
import { formatProductPrice, PRODUCT_STATUS_OPTIONS } from "@/lib/products";
import { toastError, toastSuccess } from "@/lib/toast";
import SearchBar from "@/components/ui/SearchBar";
import SearchableSelect from "@/components/ui/SearchableSelect";
import DataTable from "@/components/ui/DataTable";
import Pagination from "@/components/ui/Pagination";
import StatusBadge from "@/components/ui/StatusBadge";
import ActionMenu from "@/components/ui/ActionMenu";
import ConfirmDialog from "@/components/ui/ConfirmDialog";
import { PortalPageHead } from "@/components/features/portal/shell/PortalUI";
import ProductFormModal from "@/components/features/admin/ProductFormModal";
import ProductImagesModal from "@/components/features/admin/ProductImagesModal";
import ProductVariantsModal from "@/components/features/admin/ProductVariantsModal";
import ProductCategoriesModal from "@/components/features/admin/ProductCategoriesModal";

const PAGE_SIZE = 10;

// Paginated on the server rather than "fetch 100 and slice", which the older
// admin tabs do: a merch catalog grows, and every row carries its gallery and
// its variants, so a page is the right unit to ask for.
const STATUS_FILTER_OPTIONS = [
  { value: "", label: "All statuses" },
  ...PRODUCT_STATUS_OPTIONS,
];

export default function ProductsTab() {
  const queryClient = useQueryClient();

  const [searchInput, setSearchInput] = useState("");
  const debouncedSearch = useDebouncedValue(searchInput, 300);
  const [statusFilter, setStatusFilter] = useState("");
  const [categoryFilter, setCategoryFilter] = useState("");
  const [page, setPage] = useState(1);

  const [isFormOpen, setIsFormOpen] = useState(false);
  const [editingProduct, setEditingProduct] = useState(null);
  const [galleryProduct, setGalleryProduct] = useState(null);
  const [variantsProduct, setVariantsProduct] = useState(null);
  const [deletingProduct, setDeletingProduct] = useState(null);
  const [isDeleting, setIsDeleting] = useState(false);
  const [isCategoriesOpen, setIsCategoriesOpen] = useState(false);

  // The filter rail's options come from the table an admin maintains, so a
  // category added a minute ago is filterable without a deploy. Filtering is
  // by slug, the same value the public store uses.
  const { data: categories = [] } = useQuery({
    queryKey: ["product-categories"],
    queryFn: async () => (await getProductCategories())?.data || [],
    staleTime: 60 * 1000,
  });

  const categoryFilterOptions = useMemo(
    () => [
      { value: "", label: "All categories" },
      ...categories.map((category) => ({
        value: category.slug,
        label: category.name,
      })),
    ],
    [categories],
  );

  useEffect(() => {
    setPage(1);
  }, [debouncedSearch, statusFilter, categoryFilter]);

  const { data, isLoading, isError, error, refetch } = useQuery({
    queryKey: [
      "admin-products",
      page,
      debouncedSearch.trim(),
      statusFilter,
      categoryFilter,
    ],
    queryFn: async () => {
      const response = await getAdminProducts({
        page,
        pageSize: PAGE_SIZE,
        search: debouncedSearch.trim() || undefined,
        status: statusFilter || undefined,
        category: categoryFilter || undefined,
      });
      return response?.data || { results: [], count: 0 };
    },
    placeholderData: keepPreviousData,
  });

  // Memoised so the sync effect below runs when the rows actually change
  // rather than on every render.
  const products = useMemo(() => data?.results || [], [data]);
  const total = data?.count || 0;
  const totalPages = Math.max(1, Math.ceil(total / PAGE_SIZE));

  const invalidate = () => {
    queryClient.invalidateQueries({ queryKey: ["admin-products"] });
    // The store reads its own queries; a published change should show there
    // the moment an admin switches tabs rather than on the next hard reload.
    queryClient.invalidateQueries({ queryKey: ["store-products"] });
    queryClient.invalidateQueries({ queryKey: ["public-product-filters"] });
  };

  // The modals hold a row from this page, which goes stale the moment the
  // product is edited behind them — the variants panel reads
  // `track_inventory` off it to decide whether to ask for stock counts at
  // all. Re-reading the open product out of the refreshed list keeps what is
  // on screen matching what the server now holds.
  useEffect(() => {
    const sync = (setter) =>
      setter((current) => {
        if (!current) return current;
        const fresh = products.find((row) => row.id === current.id);
        return fresh && fresh !== current ? fresh : current;
      });
    sync(setGalleryProduct);
    sync(setVariantsProduct);
  }, [products]);

  const handleDeleteConfirm = async () => {
    if (!deletingProduct) return;
    setIsDeleting(true);
    try {
      const response = await deleteProduct(deletingProduct.id);
      // The server archives rather than deletes a product that has been
      // ordered, and says which it did — so the toast repeats its answer
      // instead of claiming a delete that may not have happened.
      toastSuccess(response?.message || "Product deleted.");
      setDeletingProduct(null);
      invalidate();
    } catch (deleteError) {
      toastError(getApiErrorMessage(deleteError, "Unable to delete this product."));
    } finally {
      setIsDeleting(false);
    }
  };

  const columns = [
    {
      key: "name",
      header: "Product",
      render: (product) => (
        <div className="flex items-center gap-3">
          <span className="grid h-11 w-11 flex-none place-items-center overflow-hidden rounded-cn-p-sm border border-cn-p-line bg-cn-p-page">
            {product.image ? (
              <img
                src={product.image}
                alt=""
                className="h-full w-full object-contain"
                referrerPolicy="no-referrer"
              />
            ) : (
              <Package className="h-4 w-4 text-cn-p-muted" />
            )}
          </span>
          <span className="min-w-0">
            <span className="block font-semibold text-cn-p-ink">{product.name}</span>
            <span className="block max-w-xs truncate text-[11px] font-light text-cn-p-ink-2">
              {product.slug}
            </span>
          </span>
        </div>
      ),
    },
    {
      key: "category",
      header: "Category",
      render: (product) => (
        <span className="text-[11px] text-cn-p-ink-2">{product.category_name}</span>
      ),
    },
    {
      key: "price",
      header: "Price",
      render: (product) => (
        <span className="font-bold text-cn-p-ink">
          {product.has_price_range
            ? `${formatProductPrice(product.price_from)} – ${formatProductPrice(product.price_to)}`
            : formatProductPrice(product.price_from)}
        </span>
      ),
    },
    {
      key: "options",
      header: "Options",
      render: (product) => (
        <span className="text-[11px] text-cn-p-ink-2">
          {product.variant_count === 0
            ? "No options"
            : `${product.variant_count} variant${product.variant_count === 1 ? "" : "s"}`}
          {" · "}
          {product.image_count} photo{product.image_count === 1 ? "" : "s"}
        </span>
      ),
    },
    {
      key: "units_sold",
      header: "Sold",
      render: (product) => (
        <span className="tabular-nums text-cn-p-ink">{product.units_sold ?? 0}</span>
      ),
    },
    {
      key: "status",
      header: "Status",
      render: (product) => (
        <StatusBadge tone="cobalt" size="lg" status={product.status} />
      ),
    },
    {
      key: "created_at",
      header: "Added",
      render: (product) => formatDate(product.created_at),
    },
    {
      key: "actions",
      header: "Actions",
      render: (product) => (
        <ActionMenu
          actions={[
            {
              key: "edit",
              label: "Edit product",
              icon: Edit3,
              onSelect: () => setEditingProduct(product),
            },
            {
              key: "images",
              label: "Photographs",
              icon: Images,
              onSelect: () => setGalleryProduct(product),
            },
            {
              key: "variants",
              label: "Options & stock",
              icon: Layers,
              onSelect: () => setVariantsProduct(product),
            },
            {
              key: "delete",
              label: "Delete product",
              icon: Trash2,
              tone: "danger",
              onSelect: () => setDeletingProduct(product),
            },
          ]}
        />
      ),
    },
  ];

  return (
    <div className="grid grid-cols-[minmax(0,1fr)] gap-6">
      <PortalPageHead
        title="Products"
        subtitle="The merchandise the public Store sells. Published products appear in the shop straight away."
      />

      <div className="flex flex-col gap-3 rounded-cn-p border border-cn-p-line bg-cn-p-card p-4 sm:flex-row sm:items-center sm:justify-between">
        <div className="flex min-w-0 flex-1 flex-col gap-3 sm:flex-row sm:items-center">
          <SearchBar
            tone="cobalt"
            size="lg"
            value={searchInput}
            onChange={setSearchInput}
            placeholder="Search products by name..."
          />
          <div className="w-full shrink-0 sm:w-48">
            <SearchableSelect
              tone="cobalt"
              size="lg"
              placeholder="All statuses"
              options={STATUS_FILTER_OPTIONS}
              value={statusFilter}
              onChange={setStatusFilter}
            />
          </div>
          <div className="w-full shrink-0 sm:w-52">
            <SearchableSelect
              tone="cobalt"
              size="lg"
              placeholder="All categories"
              options={categoryFilterOptions}
              value={categoryFilter}
              onChange={setCategoryFilter}
            />
          </div>
        </div>

        <div className="flex shrink-0 items-center gap-2">
          {/* Opens from here rather than from its own sidebar entry: the
              admin rail already has a Categories tab, and that one is the
              course catalog's. */}
          <button
            type="button"
            onClick={() => setIsCategoriesOpen(true)}
            className="flex items-center gap-2 rounded-cn-p-sm border border-cn-p-line bg-cn-p-card px-4 py-2.5 text-sm font-semibold text-cn-p-ink transition-colors hover:border-cn-p-ink"
            title="Add, rename and reorder the shop's categories"
            aria-label="Manage product categories"
          >
            <Folder className="h-4 w-4" />
            Categories
          </button>

          <button
            type="button"
            onClick={() => setIsFormOpen(true)}
            className="flex items-center gap-2 rounded-cn-p-sm bg-cn-p-accent px-4 py-2.5 text-sm font-semibold text-white transition-all hover:bg-cn-p-accent-hover"
            title="Add a new product"
            aria-label="Add a new product"
          >
            <Package className="h-4 w-4" />
            Add product
          </button>
        </div>
      </div>

      <div className="overflow-hidden rounded-cn-p border border-cn-p-line bg-cn-p-card">
        <DataTable
          tone="cobalt"
          size="lg"
          columns={columns}
          rows={products}
          isLoading={isLoading}
          error={isError ? getApiErrorMessage(error, "Unable to load products.") : null}
          onRetry={refetch}
          emptyLabel="No products found."
        />
        <div className="px-4 pb-4">
          <Pagination
            tone="cobalt"
            size="lg"
            page={page}
            totalPages={totalPages}
            onPageChange={setPage}
            totalLabel={`${total} product${total === 1 ? "" : "s"}`}
          />
        </div>
      </div>

      <ProductFormModal
        isOpen={isFormOpen || Boolean(editingProduct)}
        product={editingProduct}
        onClose={() => {
          setIsFormOpen(false);
          setEditingProduct(null);
        }}
        onSaved={invalidate}
      />

      <ProductImagesModal
        isOpen={Boolean(galleryProduct)}
        product={galleryProduct}
        onClose={() => setGalleryProduct(null)}
        onChanged={invalidate}
      />

      <ProductVariantsModal
        isOpen={Boolean(variantsProduct)}
        product={variantsProduct}
        onClose={() => setVariantsProduct(null)}
        onChanged={invalidate}
      />

      <ProductCategoriesModal
        isOpen={isCategoriesOpen}
        onClose={() => setIsCategoriesOpen(false)}
        onChanged={invalidate}
      />

      <ConfirmDialog
        isOpen={Boolean(deletingProduct)}
        onClose={() => setDeletingProduct(null)}
        onConfirm={handleDeleteConfirm}
        isConfirming={isDeleting}
        title="Delete product"
        message={`Delete "${deletingProduct?.name}"? A product that has already been ordered is archived instead, so its order history stays readable.`}
        confirmLabel="Delete"
      />
    </div>
  );
}

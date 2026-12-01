"use client";

import { useEffect, useRef, useState } from "react";
import { useMutation, useQuery } from "@tanstack/react-query";
import { Check, Edit3, Package, X } from "lucide-react";
import Modal from "@/components/ui/Modal";
import {
  createProduct,
  getProductCategories,
  updateProduct,
} from "@/services/productsService";
import { getApiErrorMessage } from "@/lib/apiErrors";
import { PRODUCT_STATUS_OPTIONS } from "@/lib/products";
import { toastError, toastSuccess } from "@/lib/toast";

const INITIAL_FORM = {
  name: "",
  description: "",
  // Filled from the first category the server returns once they load — there
  // is no list in the bundle to default to any more.
  category: "",
  status: "DRAFT",
  base_price: "",
  compare_at_price: "",
  track_inventory: false,
  stock_quantity: "",
  is_featured: false,
};

const FIELD_CLASS =
  "w-full px-3 py-3 bg-cn-p-card border border-cn-p-line-2 focus:border-cn-p-accent focus:outline-none rounded-cn-p-sm text-sm text-cn-p-ink placeholder:text-cn-p-muted transition disabled:opacity-60";
const LABEL_CLASS = "block mb-1.5 text-[13px] font-semibold text-cn-p-ink";
const ERROR_CLASS = "text-[11px] text-cn-p-bad mt-1";
const HINT_CLASS = "text-[11px] text-cn-p-ink-2 mt-1";

/** Keeps a price field to digits and a single decimal point. */
function sanitizeDecimalInput(rawValue) {
  const cleaned = rawValue.replace(/[^0-9.]/g, "");
  const [whole, ...rest] = cleaned.split(".");
  return rest.length ? `${whole}.${rest.join("").slice(0, 2)}` : whole;
}

export default function ProductFormModal({ isOpen, onClose, onSaved, product }) {
  const isEditMode = Boolean(product);

  const [form, setForm] = useState(INITIAL_FORM);
  const [imageFiles, setImageFiles] = useState([]);
  const [fieldErrors, setFieldErrors] = useState({});
  // Clearing the file input needs the element — setting its value in React
  // state is not enough, a file input is uncontrolled.
  const fileInputRef = useRef(null);

  // Fetched rather than hardcoded: categories are a table an admin maintains,
  // so a list baked into the bundle would go stale the moment they added one.
  const { data: categories = [], isLoading: isLoadingCategories } = useQuery({
    queryKey: ["product-categories"],
    queryFn: async () => (await getProductCategories())?.data || [],
    enabled: isOpen,
  });

  const createMutation = useMutation({ mutationFn: (payload) => createProduct(payload) });
  const updateMutation = useMutation({
    mutationFn: ({ id, payload }) => updateProduct(id, payload),
  });
  const isSubmitting = createMutation.isPending || updateMutation.isPending;

  useEffect(() => {
    if (!isOpen) return;
    setFieldErrors({});
    setImageFiles([]);
    if (fileInputRef.current) fileInputRef.current.value = "";
    setForm(
      product
        ? {
            name: product.name || "",
            description: product.description || "",
            category: product.category != null ? String(product.category) : "",
            status: product.status || "DRAFT",
            base_price: product.base_price != null ? String(product.base_price) : "",
            compare_at_price:
              product.compare_at_price != null ? String(product.compare_at_price) : "",
            track_inventory: Boolean(product.track_inventory),
            stock_quantity:
              product.stock_quantity != null ? String(product.stock_quantity) : "",
            is_featured: Boolean(product.is_featured),
          }
        : INITIAL_FORM,
    );
  }, [isOpen, product]);

  // A new product starts in the first category, which is the top of the
  // store's rail. Only when nothing has been picked yet, so this can never
  // overwrite an edit's own category or a choice already made.
  useEffect(() => {
    if (!isOpen || form.category || categories.length === 0) return;
    setForm((previous) =>
      previous.category ? previous : { ...previous, category: String(categories[0].id) },
    );
  }, [isOpen, form.category, categories]);

  const handleClose = () => {
    if (isSubmitting) return;
    onClose();
  };

  const updateField = (field) => (event) => {
    const value =
      event.target.type === "checkbox" ? event.target.checked : event.target.value;
    setForm((previous) => ({ ...previous, [field]: value }));
    setFieldErrors((previous) => ({ ...previous, [field]: null }));
  };

  const updatePriceField = (field) => (event) => {
    setForm((previous) => ({
      ...previous,
      [field]: sanitizeDecimalInput(event.target.value),
    }));
    setFieldErrors((previous) => ({ ...previous, [field]: null }));
  };

  const existingImageCount = product?.image_count ?? 0;

  const handleSubmit = async (event) => {
    event.preventDefault();

    const name = form.name.trim();
    const basePrice = Number(form.base_price);
    const compareAt = form.compare_at_price ? Number(form.compare_at_price) : null;

    const errors = {};
    if (!name) errors.name = "Give the product a name.";
    if (!form.category) {
      errors.category = categories.length
        ? "Choose a category."
        : "Add a category first — every product belongs to one.";
    }
    if (!form.base_price || !Number.isFinite(basePrice) || basePrice < 0) {
      errors.base_price = "Enter a price of zero or more.";
    }
    if (compareAt !== null && (!Number.isFinite(compareAt) || compareAt <= basePrice)) {
      errors.compare_at_price = "The compare-at price must be higher than the price.";
    }
    // Mirrors the write serializer, so the form never offers a save the
    // server will refuse: a published listing is never a blank card.
    if (
      form.status === "PUBLISHED" &&
      imageFiles.length === 0 &&
      existingImageCount === 0
    ) {
      errors.images =
        "Add at least one photograph before publishing, or save the product as a draft.";
    }

    if (Object.keys(errors).length > 0) {
      setFieldErrors(errors);
      return;
    }

    const formData = new FormData();
    formData.append("name", name);
    formData.append("description", form.description.trim());
    formData.append("category", form.category);
    formData.append("status", form.status);
    formData.append("base_price", String(basePrice));
    // Always sent, even empty, so an edit can clear a "was" price.
    formData.append("compare_at_price", compareAt === null ? "" : String(compareAt));
    formData.append("track_inventory", form.track_inventory ? "true" : "false");
    formData.append(
      "stock_quantity",
      String(Math.max(0, Math.round(Number(form.stock_quantity) || 0))),
    );
    formData.append("is_featured", form.is_featured ? "true" : "false");
    imageFiles.forEach((file) => formData.append("images", file));

    try {
      const response = isEditMode
        ? await updateMutation.mutateAsync({ id: product.id, payload: formData })
        : await createMutation.mutateAsync(formData);
      toastSuccess(
        response?.message || `Product ${isEditMode ? "updated" : "created"} successfully.`,
      );
      onSaved?.();
      handleClose();
    } catch (error) {
      const apiFieldErrors = error?.data?.data;
      if (apiFieldErrors && typeof apiFieldErrors === "object") {
        const mapped = {};
        Object.entries(apiFieldErrors).forEach(([key, value]) => {
          mapped[key] = Array.isArray(value) ? value[0] : String(value);
        });
        setFieldErrors(mapped);
      }
      toastError(
        getApiErrorMessage(error, `Unable to ${isEditMode ? "update" : "create"} product.`),
      );
    }
  };

  return (
    <Modal
      isOpen={isOpen}
      onClose={handleClose}
      icon={isEditMode ? Edit3 : Package}
      title={isEditMode ? "Edit product" : "Add product"}
      subtitle={
        isEditMode
          ? "Update how this product appears in the shop."
          : "Add a new item to the Cool Nerdz shop."
      }
      maxWidth="max-w-2xl"
    >
      <form onSubmit={handleSubmit} className="space-y-4">
        <div>
          <label className={LABEL_CLASS} htmlFor="product-name">
            Name
          </label>
          <input
            id="product-name"
            type="text"
            value={form.name}
            onChange={updateField("name")}
            disabled={isSubmitting}
            placeholder="e.g. Build Your Legacy Backpack"
            className={FIELD_CLASS}
            autoComplete="off"
          />
          {fieldErrors.name && <p className={ERROR_CLASS}>{fieldErrors.name}</p>}
        </div>

        <div>
          <label className={LABEL_CLASS} htmlFor="product-description">
            Description
          </label>
          <textarea
            id="product-description"
            value={form.description}
            onChange={updateField("description")}
            disabled={isSubmitting}
            placeholder="Fabric, fit, what makes it worth buying…"
            rows={4}
            className={`${FIELD_CLASS} resize-none`}
          />
          {fieldErrors.description && (
            <p className={ERROR_CLASS}>{fieldErrors.description}</p>
          )}
        </div>

        <div className="grid grid-cols-1 gap-4 sm:grid-cols-2">
          <div>
            <label className={LABEL_CLASS} htmlFor="product-category">
              Category
            </label>
            <select
              id="product-category"
              value={form.category}
              onChange={updateField("category")}
              disabled={isSubmitting || isLoadingCategories}
              className={`${FIELD_CLASS} cn-p-select`}
            >
              <option value="" disabled>
                {isLoadingCategories
                  ? "Loading categories…"
                  : categories.length
                    ? "Choose a category"
                    : "No categories yet"}
              </option>
              {categories.map((category) => (
                <option key={category.id} value={String(category.id)}>
                  {category.name}
                </option>
              ))}
            </select>
            {!isLoadingCategories && categories.length === 0 && (
              <p className={HINT_CLASS}>
                Add one from &ldquo;Categories&rdquo; on the Products screen first.
              </p>
            )}
            {fieldErrors.category && <p className={ERROR_CLASS}>{fieldErrors.category}</p>}
          </div>

          <div>
            <label className={LABEL_CLASS} htmlFor="product-status">
              Status
            </label>
            <select
              id="product-status"
              value={form.status}
              onChange={updateField("status")}
              disabled={isSubmitting}
              className={`${FIELD_CLASS} cn-p-select`}
            >
              {PRODUCT_STATUS_OPTIONS.map((option) => (
                <option key={option.value} value={option.value}>
                  {option.label}
                </option>
              ))}
            </select>
            <p className={HINT_CLASS}>
              Only published products appear in the public shop.
            </p>
            {fieldErrors.status && <p className={ERROR_CLASS}>{fieldErrors.status}</p>}
          </div>
        </div>

        <div className="grid grid-cols-1 gap-4 sm:grid-cols-2">
          <div>
            <label className={LABEL_CLASS} htmlFor="product-price">
              Price (USD)
            </label>
            <input
              id="product-price"
              type="text"
              inputMode="decimal"
              value={form.base_price}
              onChange={updatePriceField("base_price")}
              disabled={isSubmitting}
              placeholder="20.49"
              className={FIELD_CLASS}
            />
            <p className={HINT_CLASS}>
              What it costs when no option changes the price.
            </p>
            {fieldErrors.base_price && (
              <p className={ERROR_CLASS}>{fieldErrors.base_price}</p>
            )}
          </div>

          <div>
            <label className={LABEL_CLASS} htmlFor="product-compare-price">
              Compare at (optional)
            </label>
            <input
              id="product-compare-price"
              type="text"
              inputMode="decimal"
              value={form.compare_at_price}
              onChange={updatePriceField("compare_at_price")}
              disabled={isSubmitting}
              placeholder="29.99"
              className={FIELD_CLASS}
            />
            <p className={HINT_CLASS}>
              Shown struck through. Must be higher than the price.
            </p>
            {fieldErrors.compare_at_price && (
              <p className={ERROR_CLASS}>{fieldErrors.compare_at_price}</p>
            )}
          </div>
        </div>

        <div className="grid gap-3 rounded-cn-p-sm border border-cn-p-line bg-cn-p-page p-4">
          <label className="flex cursor-pointer items-start gap-3 text-sm text-cn-p-ink">
            <input
              type="checkbox"
              checked={form.track_inventory}
              onChange={updateField("track_inventory")}
              disabled={isSubmitting}
              className="mt-0.5 h-4 w-4 accent-cn-p-accent"
            />
            <span>
              Track stock for this product
              <span className="mt-0.5 block text-[11px] font-light text-cn-p-ink-2">
                Leave off for made-to-order merch — it never sells out. Turn it
                on and checkout refuses more than you hold.
              </span>
            </span>
          </label>

          {form.track_inventory && (
            <div>
              <label className={LABEL_CLASS} htmlFor="product-stock">
                Units in stock
              </label>
              <input
                id="product-stock"
                type="text"
                inputMode="numeric"
                value={form.stock_quantity}
                onChange={(event) => {
                  setForm((previous) => ({
                    ...previous,
                    stock_quantity: event.target.value.replace(/[^0-9]/g, ""),
                  }));
                  setFieldErrors((previous) => ({ ...previous, stock_quantity: null }));
                }}
                disabled={isSubmitting}
                placeholder="25"
                className={FIELD_CLASS}
              />
              <p className={HINT_CLASS}>
                Used only when the product has no options — otherwise each
                option carries its own count, under &ldquo;Options &amp; stock&rdquo;.
              </p>
              {fieldErrors.stock_quantity && (
                <p className={ERROR_CLASS}>{fieldErrors.stock_quantity}</p>
              )}
            </div>
          )}

          <label className="flex cursor-pointer items-start gap-3 text-sm text-cn-p-ink">
            <input
              type="checkbox"
              checked={form.is_featured}
              onChange={updateField("is_featured")}
              disabled={isSubmitting}
              className="mt-0.5 h-4 w-4 accent-cn-p-accent"
            />
            <span>
              Feature this product
              <span className="mt-0.5 block text-[11px] font-light text-cn-p-ink-2">
                Featured products sort to the top of the shop, whichever sort a
                visitor has chosen.
              </span>
            </span>
          </label>
        </div>

        <div>
          <label className={LABEL_CLASS} htmlFor="product-images">
            {isEditMode ? "Add photographs" : "Photographs"}
          </label>
          {isEditMode && existingImageCount > 0 && (
            <p className="mb-2 text-[11px] text-cn-p-ink-2">
              {existingImageCount} photograph{existingImageCount === 1 ? "" : "s"} already
              on this product. Anything chosen here is added to them — use
              &ldquo;Photographs&rdquo; to remove or reorder.
            </p>
          )}
          <input
            id="product-images"
            ref={fileInputRef}
            type="file"
            accept="image/*"
            multiple
            onChange={(event) => {
              setImageFiles(Array.from(event.target.files || []));
              setFieldErrors((previous) => ({ ...previous, images: null }));
            }}
            disabled={isSubmitting}
            className={`${FIELD_CLASS} file:mr-3 file:rounded-lg file:border-0 file:bg-cn-p-soft file:px-3 file:py-1.5 file:text-xs file:font-semibold file:text-cn-p-soft-ink`}
          />
          {imageFiles.length > 0 && (
            <p className={HINT_CLASS}>
              {imageFiles.length} file{imageFiles.length === 1 ? "" : "s"} ready to upload.
              The first one is the card&apos;s photograph.
            </p>
          )}
          {fieldErrors.images && <p className={ERROR_CLASS}>{fieldErrors.images}</p>}
        </div>

        <div className="mt-6 flex flex-col-reverse gap-3 border-t border-cn-p-line pt-5 sm:flex-row sm:justify-end">
          <button
            type="button"
            onClick={handleClose}
            disabled={isSubmitting}
            className="flex cursor-pointer items-center justify-center gap-2 rounded-cn-p-sm border border-cn-p-line bg-transparent px-4 py-3 text-sm font-semibold text-cn-p-ink transition-colors duration-150 hover:bg-cn-p-page disabled:cursor-not-allowed disabled:opacity-60"
          >
            <X className="h-3.5 w-3.5" />
            Cancel
          </button>

          <button
            type="submit"
            disabled={isSubmitting}
            className="flex cursor-pointer items-center justify-center gap-2 rounded-cn-p-sm bg-cn-p-accent px-6 py-3 text-sm font-semibold text-white transition-colors duration-150 hover:bg-cn-p-accent-hover disabled:cursor-not-allowed disabled:opacity-60"
          >
            {isSubmitting ? (
              <>
                <div className="h-3.5 w-3.5 animate-spin rounded-full border-2 border-white border-t-transparent" />
                {isEditMode ? "Updating..." : "Creating..."}
              </>
            ) : (
              <>
                <Check className="h-3.5 w-3.5" />
                {isEditMode ? "Update product" : "Create product"}
              </>
            )}
          </button>
        </div>
      </form>
    </Modal>
  );
}

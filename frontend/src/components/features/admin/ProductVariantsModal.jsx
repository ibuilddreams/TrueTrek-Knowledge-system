"use client";

import { useEffect, useState } from "react";
import { useQuery, useQueryClient } from "@tanstack/react-query";
import { Layers, Plus, Power, Trash2 } from "lucide-react";
import Modal from "@/components/ui/Modal";
import EmptyState from "@/components/ui/EmptyState";
import {
  createProductVariant,
  deleteProductVariant,
  getProductVariants,
  updateProductVariant,
} from "@/services/productsService";
import { getApiErrorMessage } from "@/lib/apiErrors";
import { formatProductPrice } from "@/lib/products";
import { toastError, toastSuccess } from "@/lib/toast";

const FIELD =
  "w-full rounded-cn-p-sm border border-cn-p-line-2 bg-cn-p-card px-3 py-2.5 text-sm text-cn-p-ink transition placeholder:text-cn-p-muted focus:border-cn-p-accent focus:outline-none disabled:opacity-60";
const LABEL = "mb-1.5 block text-[13px] font-semibold text-cn-p-ink";
const ERROR = "mt-1 text-[11px] text-cn-p-bad";

const INITIAL_DRAFT = { color: "", size: "", sku: "", price: "", stock_quantity: "" };

function sanitizeDecimalInput(rawValue) {
  const cleaned = rawValue.replace(/[^0-9.]/g, "");
  const [whole, ...rest] = cleaned.split(".");
  return rest.length ? `${whole}.${rest.join("").slice(0, 2)}` : whole;
}

/**
 * A product's buyable options.
 *
 * Price is left blank unless the option costs something different — a blank
 * price means "whatever the product costs", which is what keeps a five-size
 * tee from carrying the same number five times, and keeps a price change to
 * one field rather than five.
 */
export default function ProductVariantsModal({ isOpen, product, onClose, onChanged }) {
  const queryClient = useQueryClient();
  const [draft, setDraft] = useState(INITIAL_DRAFT);
  const [draftErrors, setDraftErrors] = useState({});
  const [isBusy, setIsBusy] = useState(false);

  const queryKey = ["admin-product-variants", product?.id];

  const { data, isLoading, isError, error, refetch } = useQuery({
    queryKey,
    queryFn: async () => (await getProductVariants(product.id))?.data || [],
    enabled: isOpen && Boolean(product?.id),
  });

  const variants = data || [];

  useEffect(() => {
    if (!isOpen) return;
    setDraft(INITIAL_DRAFT);
    setDraftErrors({});
  }, [isOpen, product?.id]);

  const refresh = async () => {
    await queryClient.invalidateQueries({ queryKey });
    onChanged?.();
  };

  const tracksInventory = Boolean(product?.track_inventory);

  const handleAdd = async (event) => {
    event.preventDefault();
    const color = draft.color.trim();
    const size = draft.size.trim();

    if (!color && !size) {
      setDraftErrors({ color: "Give the option a colour, a size, or both." });
      return;
    }

    setIsBusy(true);
    try {
      await createProductVariant(product.id, {
        color,
        size,
        sku: draft.sku.trim(),
        // Blank means "use the product's price" — null, not zero.
        price: draft.price ? draft.price : null,
        stock_quantity: Math.max(0, Math.round(Number(draft.stock_quantity) || 0)),
      });
      toastSuccess("Option added.");
      setDraft(INITIAL_DRAFT);
      setDraftErrors({});
      await refresh();
    } catch (addError) {
      const fieldErrors = addError?.data?.data;
      if (fieldErrors && typeof fieldErrors === "object") {
        const mapped = {};
        Object.entries(fieldErrors).forEach(([key, value]) => {
          mapped[key] = Array.isArray(value) ? value[0] : String(value);
        });
        setDraftErrors(mapped);
      }
      toastError(getApiErrorMessage(addError, "Unable to add that option."));
    } finally {
      setIsBusy(false);
    }
  };

  const handleToggleActive = async (variant) => {
    setIsBusy(true);
    try {
      await updateProductVariant(variant.id, { is_active: !variant.is_active });
      toastSuccess(variant.is_active ? "Option hidden from the shop." : "Option is live.");
      await refresh();
    } catch (toggleError) {
      toastError(getApiErrorMessage(toggleError, "Unable to update that option."));
    } finally {
      setIsBusy(false);
    }
  };

  const handleStockChange = async (variant, value) => {
    const stock = Math.max(0, Math.round(Number(value) || 0));
    setIsBusy(true);
    try {
      await updateProductVariant(variant.id, { stock_quantity: stock });
      await refresh();
    } catch (stockError) {
      toastError(getApiErrorMessage(stockError, "Unable to update that stock count."));
    } finally {
      setIsBusy(false);
    }
  };

  const handleDelete = async (variant) => {
    setIsBusy(true);
    try {
      const response = await deleteProductVariant(variant.id);
      // An option somebody has already ordered is deactivated rather than
      // deleted, and the server says which it did.
      toastSuccess(response?.message || "Option removed.");
      await refresh();
    } catch (deleteError) {
      toastError(getApiErrorMessage(deleteError, "Unable to remove that option."));
    } finally {
      setIsBusy(false);
    }
  };

  return (
    <Modal
      isOpen={isOpen}
      onClose={isBusy ? undefined : onClose}
      icon={Layers}
      title="Options & stock"
      subtitle={
        product
          ? `Colours and sizes buyers can choose for ${product.name}.`
          : undefined
      }
      maxWidth="max-w-3xl"
    >
      <div className="grid gap-4">
        <form
          onSubmit={handleAdd}
          className="grid gap-3 rounded-cn-p-sm border border-cn-p-line bg-cn-p-page p-4"
        >
          <div className="grid grid-cols-1 gap-3 sm:grid-cols-4">
            <div>
              <label className={LABEL} htmlFor="variant-color">
                Colour
              </label>
              <input
                id="variant-color"
                type="text"
                value={draft.color}
                onChange={(event) => {
                  setDraft((prev) => ({ ...prev, color: event.target.value }));
                  setDraftErrors({});
                }}
                disabled={isBusy}
                placeholder="Black"
                className={FIELD}
                autoComplete="off"
              />
            </div>
            <div>
              <label className={LABEL} htmlFor="variant-size">
                Size
              </label>
              <input
                id="variant-size"
                type="text"
                value={draft.size}
                onChange={(event) => {
                  setDraft((prev) => ({ ...prev, size: event.target.value }));
                  setDraftErrors({});
                }}
                disabled={isBusy}
                placeholder="M"
                className={FIELD}
                autoComplete="off"
              />
            </div>
            <div>
              <label className={LABEL} htmlFor="variant-price">
                Price override
              </label>
              <input
                id="variant-price"
                type="text"
                inputMode="decimal"
                value={draft.price}
                onChange={(event) =>
                  setDraft((prev) => ({
                    ...prev,
                    price: sanitizeDecimalInput(event.target.value),
                  }))
                }
                disabled={isBusy}
                placeholder="Leave blank"
                className={FIELD}
              />
            </div>
            <div>
              <label className={LABEL} htmlFor="variant-sku">
                SKU (optional)
              </label>
              <input
                id="variant-sku"
                type="text"
                value={draft.sku}
                onChange={(event) =>
                  setDraft((prev) => ({ ...prev, sku: event.target.value }))
                }
                disabled={isBusy}
                placeholder="CN-TEE-BLK-M"
                className={FIELD}
                autoComplete="off"
              />
            </div>
          </div>

          {tracksInventory && (
            <div className="sm:max-w-[200px]">
              <label className={LABEL} htmlFor="variant-stock">
                Units in stock
              </label>
              <input
                id="variant-stock"
                type="text"
                inputMode="numeric"
                value={draft.stock_quantity}
                onChange={(event) =>
                  setDraft((prev) => ({
                    ...prev,
                    stock_quantity: event.target.value.replace(/[^0-9]/g, ""),
                  }))
                }
                disabled={isBusy}
                placeholder="25"
                className={FIELD}
              />
            </div>
          )}

          {draftErrors.color && <p className={ERROR}>{draftErrors.color}</p>}
          {draftErrors.price && <p className={ERROR}>{draftErrors.price}</p>}

          <div className="flex justify-end">
            <button
              type="submit"
              disabled={isBusy || !product}
              className="inline-flex items-center gap-2 rounded-cn-p-sm bg-cn-p-accent px-4 py-2.5 text-sm font-semibold text-white transition-colors hover:bg-cn-p-accent-hover disabled:cursor-not-allowed disabled:opacity-60"
            >
              <Plus className="h-4 w-4" />
              Add option
            </button>
          </div>

          <p className="text-[11px] font-light text-cn-p-ink-2">
            Leave the price blank unless this option costs something different
            from the product&apos;s own price.
            {!tracksInventory &&
              " Stock is not tracked for this product, so every option is always available."}
          </p>
        </form>

        {isError && (
          <div className="rounded-cn-p-sm border border-cn-p-line bg-cn-p-page p-4 text-sm text-cn-p-ink-2">
            {getApiErrorMessage(error, "Unable to load these options.")}{" "}
            <button
              type="button"
              onClick={() => refetch()}
              className="font-semibold text-cn-p-accent underline"
            >
              Retry
            </button>
          </div>
        )}

        {!isLoading && !isError && variants.length === 0 && (
          <EmptyState
            tone="portal"
            icon={Layers}
            label="No options yet"
            description="Without options the product is bought at its own price, straight from the card."
            size="lg"
          />
        )}

        {variants.length > 0 && (
          <ul className="m-0 grid list-none gap-2 p-0">
            {variants.map((variant) => (
              <li
                key={variant.id}
                className={`flex flex-wrap items-center gap-3 rounded-cn-p-sm border p-3 ${
                  variant.is_active
                    ? "border-cn-p-line bg-cn-p-card"
                    : "border-dashed border-cn-p-line-2 bg-cn-p-page"
                }`}
              >
                <span className="min-w-0 flex-1">
                  <b className="block text-sm text-cn-p-ink">{variant.label}</b>
                  <span className="block text-[11px] font-light text-cn-p-ink-2">
                    {formatProductPrice(variant.unit_price)}
                    {variant.price == null && " (product price)"}
                    {variant.sku ? ` · ${variant.sku}` : ""}
                    {variant.is_active ? "" : " · hidden from the shop"}
                  </span>
                </span>

                {tracksInventory && (
                  <label className="flex items-center gap-2 text-[11px] text-cn-p-ink-2">
                    Stock
                    <input
                      type="text"
                      inputMode="numeric"
                      defaultValue={variant.stock_quantity}
                      onBlur={(event) =>
                        handleStockChange(variant, event.target.value)
                      }
                      disabled={isBusy}
                      aria-label={`Units in stock for ${variant.label}`}
                      className="w-20 rounded-cn-p-sm border border-cn-p-line-2 bg-cn-p-card px-2 py-1.5 text-sm text-cn-p-ink focus:border-cn-p-accent focus:outline-none disabled:opacity-60"
                    />
                  </label>
                )}

                <button
                  type="button"
                  onClick={() => handleToggleActive(variant)}
                  disabled={isBusy}
                  title={variant.is_active ? "Hide from the shop" : "Show in the shop"}
                  aria-label={
                    variant.is_active ? "Hide from the shop" : "Show in the shop"
                  }
                  className="inline-flex h-9 w-9 items-center justify-center rounded-cn-p-sm border border-cn-p-line text-cn-p-ink-2 transition-colors hover:border-cn-p-ink hover:text-cn-p-ink disabled:cursor-not-allowed disabled:opacity-40"
                >
                  <Power className="h-4 w-4" />
                </button>

                <button
                  type="button"
                  onClick={() => handleDelete(variant)}
                  disabled={isBusy}
                  title="Remove option"
                  aria-label="Remove option"
                  className="inline-flex h-9 w-9 items-center justify-center rounded-cn-p-sm border border-cn-p-line text-cn-p-ink-2 transition-colors hover:border-cn-p-bad hover:text-cn-p-bad disabled:cursor-not-allowed disabled:opacity-40"
                >
                  <Trash2 className="h-4 w-4" />
                </button>
              </li>
            ))}
          </ul>
        )}

        <div className="flex justify-end border-t border-cn-p-line pt-5">
          <button
            type="button"
            onClick={onClose}
            disabled={isBusy}
            className="rounded-cn-p-sm border border-cn-p-line px-4 py-3 text-sm font-semibold text-cn-p-ink transition-colors hover:bg-cn-p-page disabled:cursor-not-allowed disabled:opacity-60"
          >
            Done
          </button>
        </div>
      </div>
    </Modal>
  );
}

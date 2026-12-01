"use client";

import { useRef, useState } from "react";
import { useQuery, useQueryClient } from "@tanstack/react-query";
import { ArrowDown, ArrowUp, Images, Trash2, Upload } from "lucide-react";
import Modal from "@/components/ui/Modal";
import EmptyState from "@/components/ui/EmptyState";
import {
  deleteProductImage,
  getAdminProduct,
  reorderProductImages,
  uploadProductImages,
} from "@/services/productsService";
import { getApiErrorMessage } from "@/lib/apiErrors";
import { toastError, toastSuccess } from "@/lib/toast";

const BUTTON =
  "inline-flex h-9 w-9 items-center justify-center rounded-cn-p-sm border border-cn-p-line text-cn-p-ink-2 transition-colors hover:border-cn-p-ink hover:text-cn-p-ink disabled:cursor-not-allowed disabled:opacity-40";

/**
 * A product's gallery: upload, reorder, remove.
 *
 * Reordering is a pair of arrows rather than drag-and-drop — a gallery is a
 * handful of photographs, the whole list is visible at once, and the arrows
 * work with a keyboard without a second implementation. The order matters for
 * one reason the panel says out loud: the first photograph is the one the
 * store card shows.
 */
export default function ProductImagesModal({ isOpen, product, onClose, onChanged }) {
  const queryClient = useQueryClient();
  const fileInputRef = useRef(null);
  const [isBusy, setIsBusy] = useState(false);

  // Read fresh rather than trusting the row the table handed over: the modal
  // stays open across uploads and removals, and the table's copy is a page
  // that was fetched before any of them.
  const { data, isLoading, isError, error, refetch } = useQuery({
    queryKey: ["admin-product", product?.id],
    queryFn: async () => (await getAdminProduct(product.id))?.data,
    enabled: isOpen && Boolean(product?.id),
  });

  const images = data?.images || product?.images || [];

  const refresh = async () => {
    const fresh = await queryClient.fetchQuery({
      queryKey: ["admin-product", product.id],
      queryFn: async () => (await getAdminProduct(product.id))?.data,
    });
    onChanged?.(fresh);
    return fresh;
  };

  const handleUpload = async (event) => {
    const files = Array.from(event.target.files || []);
    if (files.length === 0) return;
    setIsBusy(true);
    try {
      await uploadProductImages(product.id, files);
      toastSuccess(
        `${files.length} photograph${files.length === 1 ? "" : "s"} uploaded.`,
      );
      await refresh();
    } catch (uploadError) {
      toastError(getApiErrorMessage(uploadError, "Unable to upload those photographs."));
    } finally {
      setIsBusy(false);
      if (fileInputRef.current) fileInputRef.current.value = "";
    }
  };

  const handleMove = async (index, direction) => {
    const target = index + direction;
    if (target < 0 || target >= images.length) return;

    const reordered = [...images];
    [reordered[index], reordered[target]] = [reordered[target], reordered[index]];

    setIsBusy(true);
    try {
      await reorderProductImages(
        product.id,
        reordered.map((image, position) => ({
          image_id: image.id,
          order: position + 1,
        })),
      );
      await refresh();
    } catch (moveError) {
      toastError(getApiErrorMessage(moveError, "Unable to reorder the gallery."));
    } finally {
      setIsBusy(false);
    }
  };

  const handleDelete = async (image) => {
    setIsBusy(true);
    try {
      await deleteProductImage(image.id);
      toastSuccess("Photograph removed.");
      await refresh();
    } catch (deleteError) {
      // The server refuses to leave a published product with no photograph,
      // and says so — its sentence is more useful than a generic one.
      toastError(getApiErrorMessage(deleteError, "Unable to remove that photograph."));
    } finally {
      setIsBusy(false);
    }
  };

  return (
    <Modal
      isOpen={isOpen}
      onClose={isBusy ? undefined : onClose}
      icon={Images}
      title="Photographs"
      subtitle={product ? `The gallery for ${product.name}.` : undefined}
      maxWidth="max-w-2xl"
    >
      <div className="grid gap-4">
        <div className="rounded-cn-p-sm border border-dashed border-cn-p-line-2 bg-cn-p-page p-4">
          <label
            className="flex cursor-pointer items-center gap-3 text-sm font-semibold text-cn-p-ink"
            htmlFor="product-gallery-upload"
          >
            <span className="grid h-10 w-10 place-items-center rounded-cn-p-sm bg-cn-p-soft text-cn-p-soft-ink">
              <Upload className="h-4 w-4" />
            </span>
            <span>
              Upload photographs
              <span className="mt-0.5 block text-[11px] font-light text-cn-p-ink-2">
                The first photograph in this list is the one the store card shows.
              </span>
            </span>
          </label>
          <input
            id="product-gallery-upload"
            ref={fileInputRef}
            type="file"
            accept="image/*"
            multiple
            onChange={handleUpload}
            disabled={isBusy || !product}
            className="mt-3 w-full rounded-cn-p-sm border border-cn-p-line-2 bg-cn-p-card px-3 py-2.5 text-sm text-cn-p-ink file:mr-3 file:rounded-lg file:border-0 file:bg-cn-p-soft file:px-3 file:py-1.5 file:text-xs file:font-semibold file:text-cn-p-soft-ink disabled:opacity-60"
          />
        </div>

        {isError && (
          <div className="rounded-cn-p-sm border border-cn-p-line bg-cn-p-page p-4 text-sm text-cn-p-ink-2">
            {getApiErrorMessage(error, "Unable to load this gallery.")}{" "}
            <button
              type="button"
              onClick={() => refetch()}
              className="font-semibold text-cn-p-accent underline"
            >
              Retry
            </button>
          </div>
        )}

        {!isLoading && !isError && images.length === 0 && (
          <EmptyState
            tone="portal"
            icon={Images}
            label="No photographs yet"
            description="A published product needs at least one."
            size="lg"
          />
        )}

        {images.length > 0 && (
          <ul className="m-0 grid list-none gap-2 p-0">
            {images.map((image, index) => (
              <li
                key={image.id}
                className="flex items-center gap-3 rounded-cn-p-sm border border-cn-p-line bg-cn-p-card p-2"
              >
                <span className="grid h-14 w-14 flex-none place-items-center overflow-hidden rounded-cn-p-sm bg-cn-p-page">
                  <img
                    src={image.image}
                    alt={image.alt_text || ""}
                    className="h-full w-full object-contain"
                    referrerPolicy="no-referrer"
                  />
                </span>

                <span className="min-w-0 flex-1 text-sm text-cn-p-ink">
                  {index === 0 ? (
                    <b className="text-cn-p-accent">Card photograph</b>
                  ) : (
                    <span className="text-cn-p-ink-2">Photograph {index + 1}</span>
                  )}
                </span>

                <button
                  type="button"
                  onClick={() => handleMove(index, -1)}
                  disabled={isBusy || index === 0}
                  aria-label="Move earlier"
                  title="Move earlier"
                  className={BUTTON}
                >
                  <ArrowUp className="h-4 w-4" />
                </button>
                <button
                  type="button"
                  onClick={() => handleMove(index, 1)}
                  disabled={isBusy || index === images.length - 1}
                  aria-label="Move later"
                  title="Move later"
                  className={BUTTON}
                >
                  <ArrowDown className="h-4 w-4" />
                </button>
                <button
                  type="button"
                  onClick={() => handleDelete(image)}
                  disabled={isBusy}
                  aria-label="Remove photograph"
                  title="Remove photograph"
                  className={`${BUTTON} hover:border-cn-p-bad hover:text-cn-p-bad`}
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

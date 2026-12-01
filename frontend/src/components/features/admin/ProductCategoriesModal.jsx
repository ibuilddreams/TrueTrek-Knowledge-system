"use client";

import { useEffect, useState } from "react";
import { useQuery, useQueryClient } from "@tanstack/react-query";
import { ArrowDown, ArrowUp, Check, Folder, Pencil, Plus, Trash2, X } from "lucide-react";
import Modal from "@/components/ui/Modal";
import EmptyState from "@/components/ui/EmptyState";
import {
  createProductCategory,
  deleteProductCategory,
  getProductCategories,
  reorderProductCategories,
  updateProductCategory,
} from "@/services/productsService";
import { getApiErrorMessage } from "@/lib/apiErrors";
import { toastError, toastSuccess } from "@/lib/toast";

const FIELD =
  "w-full rounded-cn-p-sm border border-cn-p-line-2 bg-cn-p-card px-3 py-2.5 text-sm text-cn-p-ink transition placeholder:text-cn-p-muted focus:border-cn-p-accent focus:outline-none disabled:opacity-60";
const ICON_BUTTON =
  "inline-flex h-9 w-9 items-center justify-center rounded-cn-p-sm border border-cn-p-line text-cn-p-ink-2 transition-colors hover:border-cn-p-ink hover:text-cn-p-ink disabled:cursor-not-allowed disabled:opacity-40";

/**
 * The shop's own categories — add, rename, reorder, delete.
 *
 * A modal off the Products screen rather than its own sidebar entry, for one
 * reason: the admin rail already has a **Categories** tab, and that one is the
 * course catalog's. Two entries of the same name a few rows apart is how
 * somebody files a tee under "Athletic" and never finds it again. It opens
 * from the screen whose dropdown it fills, which is also where an admin is
 * standing when they discover the category they want does not exist.
 *
 * Order matters and is editable, because this list *is* the order of the
 * store's left-hand rail.
 */
export default function ProductCategoriesModal({ isOpen, onClose, onChanged }) {
  const queryClient = useQueryClient();
  const [draftName, setDraftName] = useState("");
  const [editingId, setEditingId] = useState(null);
  const [editingName, setEditingName] = useState("");
  const [isBusy, setIsBusy] = useState(false);

  const { data, isLoading, isError, error, refetch } = useQuery({
    queryKey: ["product-categories"],
    queryFn: async () => (await getProductCategories())?.data || [],
    enabled: isOpen,
  });

  const categories = data || [];

  useEffect(() => {
    if (!isOpen) return;
    setDraftName("");
    setEditingId(null);
    setEditingName("");
  }, [isOpen]);

  const refresh = async () => {
    await queryClient.invalidateQueries({ queryKey: ["product-categories"] });
    // The store's rail and the admin table both show category names, so a
    // rename has to reach them too.
    queryClient.invalidateQueries({ queryKey: ["public-product-filters"] });
    queryClient.invalidateQueries({ queryKey: ["store-products"] });
    onChanged?.();
  };

  const handleAdd = async (event) => {
    event.preventDefault();
    const name = draftName.trim();
    if (!name) return;
    setIsBusy(true);
    try {
      await createProductCategory({ name });
      toastSuccess(`“${name}” added.`);
      setDraftName("");
      await refresh();
    } catch (addError) {
      toastError(getApiErrorMessage(addError, "Unable to add that category."));
    } finally {
      setIsBusy(false);
    }
  };

  const handleRename = async (category) => {
    const name = editingName.trim();
    if (!name || name === category.name) {
      setEditingId(null);
      return;
    }
    setIsBusy(true);
    try {
      await updateProductCategory(category.id, { name });
      toastSuccess("Category renamed.");
      setEditingId(null);
      await refresh();
    } catch (renameError) {
      toastError(getApiErrorMessage(renameError, "Unable to rename that category."));
    } finally {
      setIsBusy(false);
    }
  };

  const handleMove = async (index, direction) => {
    const target = index + direction;
    if (target < 0 || target >= categories.length) return;

    const reordered = [...categories];
    [reordered[index], reordered[target]] = [reordered[target], reordered[index]];

    setIsBusy(true);
    try {
      await reorderProductCategories(
        reordered.map((category, position) => ({
          category_id: category.id,
          order: position + 1,
        })),
      );
      await refresh();
    } catch (moveError) {
      toastError(getApiErrorMessage(moveError, "Unable to reorder the categories."));
    } finally {
      setIsBusy(false);
    }
  };

  const handleDelete = async (category) => {
    setIsBusy(true);
    try {
      await deleteProductCategory(category.id);
      toastSuccess(`“${category.name}” deleted.`);
      await refresh();
    } catch (deleteError) {
      // The server refuses while products are still in it and names the
      // count — its sentence is more useful than a generic one.
      toastError(getApiErrorMessage(deleteError, "Unable to delete that category."));
    } finally {
      setIsBusy(false);
    }
  };

  return (
    <Modal
      isOpen={isOpen}
      onClose={isBusy ? undefined : onClose}
      icon={Folder}
      title="Product categories"
      subtitle="The sections of the shop. Their order here is the order of the store's left-hand rail."
      maxWidth="max-w-2xl"
    >
      <div className="grid gap-4">
        <form
          onSubmit={handleAdd}
          className="flex flex-col gap-3 rounded-cn-p-sm border border-cn-p-line bg-cn-p-page p-4 sm:flex-row sm:items-end"
        >
          <div className="min-w-0 flex-1">
            <label
              className="mb-1.5 block text-[13px] font-semibold text-cn-p-ink"
              htmlFor="new-product-category"
            >
              New category
            </label>
            <input
              id="new-product-category"
              type="text"
              value={draftName}
              onChange={(event) => setDraftName(event.target.value)}
              disabled={isBusy}
              placeholder="e.g. Headwear"
              className={FIELD}
              autoComplete="off"
            />
          </div>
          <button
            type="submit"
            disabled={isBusy || !draftName.trim()}
            className="inline-flex shrink-0 items-center justify-center gap-2 rounded-cn-p-sm bg-cn-p-accent px-4 py-2.5 text-sm font-semibold text-white transition-colors hover:bg-cn-p-accent-hover disabled:cursor-not-allowed disabled:opacity-60"
          >
            <Plus className="h-4 w-4" />
            Add
          </button>
        </form>

        {isError && (
          <div className="rounded-cn-p-sm border border-cn-p-line bg-cn-p-page p-4 text-sm text-cn-p-ink-2">
            {getApiErrorMessage(error, "Unable to load the categories.")}{" "}
            <button
              type="button"
              onClick={() => refetch()}
              className="font-semibold text-cn-p-accent underline"
            >
              Retry
            </button>
          </div>
        )}

        {!isLoading && !isError && categories.length === 0 && (
          <EmptyState
            tone="portal"
            icon={Folder}
            label="No categories yet"
            description="Add one before creating a product — every product belongs to a category."
            size="lg"
          />
        )}

        {categories.length > 0 && (
          <ul className="m-0 grid list-none gap-2 p-0">
            {categories.map((category, index) => (
              <li
                key={category.id}
                className="flex flex-wrap items-center gap-3 rounded-cn-p-sm border border-cn-p-line bg-cn-p-card p-3"
              >
                {editingId === category.id ? (
                  <input
                    type="text"
                    value={editingName}
                    onChange={(event) => setEditingName(event.target.value)}
                    onKeyDown={(event) => {
                      if (event.key === "Enter") {
                        event.preventDefault();
                        handleRename(category);
                      }
                      if (event.key === "Escape") setEditingId(null);
                    }}
                    disabled={isBusy}
                    aria-label={`Rename ${category.name}`}
                    className={`${FIELD} min-w-0 flex-1`}
                    autoFocus
                  />
                ) : (
                  <span className="min-w-0 flex-1">
                    <b className="block text-sm text-cn-p-ink">{category.name}</b>
                    <span className="block text-[11px] font-light text-cn-p-ink-2">
                      {category.slug} ·{" "}
                      {category.product_count === 0
                        ? "no products"
                        : `${category.product_count} product${category.product_count === 1 ? "" : "s"}`}
                      {category.product_count > 0 &&
                        ` (${category.published_product_count} published)`}
                    </span>
                  </span>
                )}

                {editingId === category.id ? (
                  <>
                    <button
                      type="button"
                      onClick={() => handleRename(category)}
                      disabled={isBusy}
                      title="Save name"
                      aria-label="Save name"
                      className={ICON_BUTTON}
                    >
                      <Check className="h-4 w-4" />
                    </button>
                    <button
                      type="button"
                      onClick={() => setEditingId(null)}
                      disabled={isBusy}
                      title="Cancel"
                      aria-label="Cancel rename"
                      className={ICON_BUTTON}
                    >
                      <X className="h-4 w-4" />
                    </button>
                  </>
                ) : (
                  <>
                    <button
                      type="button"
                      onClick={() => handleMove(index, -1)}
                      disabled={isBusy || index === 0}
                      title="Move up"
                      aria-label={`Move ${category.name} up`}
                      className={ICON_BUTTON}
                    >
                      <ArrowUp className="h-4 w-4" />
                    </button>
                    <button
                      type="button"
                      onClick={() => handleMove(index, 1)}
                      disabled={isBusy || index === categories.length - 1}
                      title="Move down"
                      aria-label={`Move ${category.name} down`}
                      className={ICON_BUTTON}
                    >
                      <ArrowDown className="h-4 w-4" />
                    </button>
                    <button
                      type="button"
                      onClick={() => {
                        setEditingId(category.id);
                        setEditingName(category.name);
                      }}
                      disabled={isBusy}
                      title="Rename"
                      aria-label={`Rename ${category.name}`}
                      className={ICON_BUTTON}
                    >
                      <Pencil className="h-4 w-4" />
                    </button>
                    <button
                      type="button"
                      onClick={() => handleDelete(category)}
                      disabled={isBusy}
                      title={
                        category.product_count > 0
                          ? "Move its products elsewhere before deleting"
                          : "Delete category"
                      }
                      aria-label={`Delete ${category.name}`}
                      className={`${ICON_BUTTON} hover:border-cn-p-bad hover:text-cn-p-bad`}
                    >
                      <Trash2 className="h-4 w-4" />
                    </button>
                  </>
                )}
              </li>
            ))}
          </ul>
        )}

        <p className="text-[11px] font-light text-cn-p-ink-2">
          Renaming a category keeps its web address, so links people have
          already shared still work. A category holding products cannot be
          deleted — move them somewhere else first.
        </p>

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

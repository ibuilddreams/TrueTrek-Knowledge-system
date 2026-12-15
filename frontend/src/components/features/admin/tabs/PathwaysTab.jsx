"use client";

import { useEffect, useMemo, useState } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { Edit3, Layers, Percent, Plus, Route, Trash2 } from "lucide-react";
import { useDebouncedValue } from "@/hooks/useDebouncedValue";
import { deleteBundleRule, deletePathway, getAdminPathways, getBundleRules } from "@/services/pathwaysService";
import { getApiErrorMessage } from "@/lib/apiErrors";
import { formatAmount, formatDate } from "@/lib/adminFormatters";
import { toastError, toastSuccess } from "@/lib/toast";
import { getAudienceLabel } from "@/data/audiences";
import SearchBar from "@/components/ui/SearchBar";
import DataTable from "@/components/ui/DataTable";
import Pagination from "@/components/ui/Pagination";
import ActionMenu from "@/components/ui/ActionMenu";
import ConfirmDialog from "@/components/ui/ConfirmDialog";
import StatusBadge from "@/components/ui/StatusBadge";
import Tooltip from "@/components/ui/Tooltip";
import PathwayFormModal from "@/components/features/admin/PathwayFormModal";
import ManagePathwayCoursesModal from "@/components/features/admin/ManagePathwayCoursesModal";
import BundleRuleFormModal from "@/components/features/admin/BundleRuleFormModal";
import { PortalPageHead } from "@/components/features/portal/shell/PortalUI";

const PAGE_SIZE = 10;

export default function PathwaysTab() {
  const queryClient = useQueryClient();

  const {
    data: pathways = [],
    isLoading,
    isError,
    error,
    refetch,
  } = useQuery({
    queryKey: ["pathways"],
    queryFn: async () => {
      const response = await getAdminPathways({ pageSize: 100 });
      return response?.data?.results || [];
    },
  });

  const bundleRulesQuery = useQuery({
    queryKey: ["bundleRules"],
    queryFn: async () => {
      const response = await getBundleRules();
      return response?.data || [];
    },
  });
  const bundleRules = bundleRulesQuery.data || [];

  const deletePathwayMutation = useMutation({
    mutationFn: (id) => deletePathway(id),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["pathways"] });
    },
  });

  const deleteBundleRuleMutation = useMutation({
    mutationFn: (id) => deleteBundleRule(id),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["bundleRules"] });
    },
  });

  const [searchInput, setSearchInput] = useState("");
  const debouncedSearch = useDebouncedValue(searchInput, 300);
  const [page, setPage] = useState(1);

  const [isFormOpen, setIsFormOpen] = useState(false);
  const [editingPathway, setEditingPathway] = useState(null);
  const [deletingPathway, setDeletingPathway] = useState(null);
  const [managingCoursesPathway, setManagingCoursesPathway] = useState(null);

  const [isRuleFormOpen, setIsRuleFormOpen] = useState(false);
  const [editingRule, setEditingRule] = useState(null);
  const [deletingRule, setDeletingRule] = useState(null);

  useEffect(() => {
    setPage(1);
  }, [debouncedSearch]);

  const filteredPathways = useMemo(() => {
    const query = debouncedSearch.trim().toLowerCase();
    if (!query) return pathways;
    return pathways.filter((pathway) => (pathway.name || "").toLowerCase().includes(query));
  }, [pathways, debouncedSearch]);

  const totalPages = Math.max(1, Math.ceil(filteredPathways.length / PAGE_SIZE));
  const paginatedPathways = filteredPathways.slice((page - 1) * PAGE_SIZE, page * PAGE_SIZE);

  const handleDeleteConfirm = async () => {
    if (!deletingPathway) return;
    try {
      await deletePathwayMutation.mutateAsync(deletingPathway.id);
      toastSuccess("Pathway deleted successfully.");
      setDeletingPathway(null);
    } catch (error) {
      toastError(getApiErrorMessage(error, "Unable to delete pathway."));
    }
  };

  const handleDeleteRuleConfirm = async () => {
    if (!deletingRule) return;
    try {
      await deleteBundleRuleMutation.mutateAsync(deletingRule.id);
      toastSuccess("Bundle rule deleted successfully.");
      setDeletingRule(null);
    } catch (error) {
      toastError(getApiErrorMessage(error, "Unable to delete bundle rule."));
    }
  };

  const columns = [
    {
      key: "name",
      header: "Pathway name",
      render: (pathway) => <span className="font-semibold text-cn-p-ink">{pathway.name}</span>,
    },
    {
      key: "audiences",
      header: "Audience cards",
      render: (pathway) =>
        pathway.audiences?.length ? (
          <div className="flex flex-wrap gap-1.5">
            {pathway.audiences.map((audience) => {
              const { code, name } = getAudienceLabel(audience);
              // The card this pathway was written for is the one that leads
              // with it, so it is filled in rather than outlined — the order
              // of the chips is the API's and means nothing.
              const isLead = audience.slug === pathway.primary_audience?.slug;
              return (
                // The three-letter code is all that fits in the cell, and on
                // its own it says nothing — so the card's real name is one
                // hover or one tab stop away. `title` did this before and was
                // slower, unstyled and unreachable on a touch screen; see
                // `ui/Tooltip`.
                <Tooltip
                  key={audience.slug}
                  label={
                    isLead
                      ? `${name} — the card this pathway was written for, so it is listed first there`
                      : `${name} — this pathway is listed on that audience page`
                  }
                >
                  {/* Still an <abbr>: it is an abbreviation whether or not
                      a `title` is what explains it. */}
                  <abbr
                    className={`rounded-full px-2.5 py-1 font-sans text-[10px] font-semibold no-underline ${
                      isLead
                        ? "bg-cn-p-accent text-white"
                        : "bg-cn-p-ok-bg text-cn-p-accent"
                    }`}
                  >
                    {code}
                  </abbr>
                </Tooltip>
              );
            })}
          </div>
        ) : (
          <span className="text-xs text-cn-p-ink-2">Unassigned</span>
        ),
    },
    {
      key: "status",
      header: "Status",
      render: (pathway) => <StatusBadge tone="cobalt" size="lg" status={pathway.status} />,
    },
    {
      key: "base_price",
      header: "Base price",
      render: (pathway) => (
        <span className="text-cn-p-ink-2">{formatAmount(pathway.base_price)}</span>
      ),
    },
    {
      key: "tiers",
      header: "Tiers",
      render: (pathway) =>
        pathway.tiers?.length ? (
          <div className="flex flex-wrap gap-1">
            {pathway.tiers.map((tier) => (
              // Not the pathway's own bands (`PathwayTier`): these are the
              // rungs of the unlock ladder it hangs from, and the number in
              // front of the name is the rung. Two different things are
              // called a tier in this product, so the chip says which.
              <Tooltip
                key={tier.id}
                label={`Unlock ladder rung ${tier.level}: ${tier.name}. Students reach this pathway once they have cleared the rung below.`}
              >
                <span className="text-[11px] text-cn-p-ink-2 bg-cn-p-page border border-cn-p-line rounded-md px-2 py-1">
                  #{tier.level} {tier.name}
                </span>
              </Tooltip>
            ))}
          </div>
        ) : (
          <span className="text-[11px] text-cn-p-ink-2">Unassigned</span>
        ),
    },
    {
      key: "course_count",
      header: "Courses",
      render: (pathway) => pathway.course_count ?? 0,
    },
    {
      key: "created_at",
      header: "Created",
      render: (pathway) => formatDate(pathway.created_at),
    },
    {
      key: "actions",
      header: "Actions",
      render: (pathway) => (
        <ActionMenu
          actions={[
            {
              key: "edit",
              label: "Edit pathway",
              icon: Edit3,
              onSelect: () => setEditingPathway(pathway),
            },
            {
              key: "manage-courses",
              label: "Manage courses",
              icon: Layers,
              onSelect: () => setManagingCoursesPathway(pathway),
            },
            {
              key: "delete",
              label: "Delete",
              icon: Trash2,
              tone: "danger",
              onSelect: () => setDeletingPathway(pathway),
            },
          ]}
        />
      ),
    },
  ];

  const ruleColumns = [
    {
      key: "pathway_count",
      header: "Pathway count",
      render: (rule) => <span className="text-cn-p-ink-2">{rule.pathway_count}</span>,
    },
    {
      key: "discount_percent",
      header: "Discount",
      render: (rule) => <span className="text-cn-p-ink-2">{rule.discount_percent}%</span>,
    },
    {
      key: "actions",
      header: "Actions",
      render: (rule) => (
        <ActionMenu
          actions={[
            {
              key: "edit",
              label: "Edit rule",
              icon: Edit3,
              onSelect: () => setEditingRule(rule),
            },
            {
              key: "delete",
              label: "Delete",
              icon: Trash2,
              tone: "danger",
              onSelect: () => setDeletingRule(rule),
            },
          ]}
        />
      ),
    },
  ];

  return (
    <div className="grid grid-cols-[minmax(0,1fr)] gap-6">
      <PortalPageHead
        title="Pathways"
        subtitle="Bundles of courses students buy or are enrolled into together."
      />

      <div className="space-y-5">
        <p className="text-xs font-light leading-relaxed text-cn-p-ink-2">
          Audience codes show which audience pages list a pathway — hover one for
          its full name. Change them under{" "}
          <strong className="font-medium text-cn-p-ink">Edit Pathway → Audience cards</strong>;
          a pathway can belong to more than one audience. The filled code is the
          one it was written for, and that page lists it first.
        </p>
        <div className="flex flex-col gap-3 rounded-cn-p border border-cn-p-line bg-cn-p-card p-4 sm:flex-row sm:items-center sm:justify-between">
          <SearchBar tone="cobalt" size="lg" value={searchInput} onChange={setSearchInput} placeholder="Search pathways by name..." />

          <button
            type="button"
            onClick={() => setIsFormOpen(true)}
            className="px-4 py-2.5 bg-cn-p-accent hover:bg-cn-p-accent-hover text-white text-sm font-semibold rounded-cn-p-sm transition-all flex items-center gap-2 shrink-0"
            title="Create a new pathway"
            aria-label="Create a new pathway"
          >
            <Route className="w-4 h-4" />
            Add pathway
          </button>
        </div>

        <div className="bg-cn-p-card border border-cn-p-line rounded-cn-p overflow-hidden">
          <DataTable tone="cobalt" size="lg"
            columns={columns}
            rows={paginatedPathways}
            isLoading={isLoading}
            error={isError ? getApiErrorMessage(error, "Unable to load pathways.") : null}
            onRetry={refetch}
            emptyLabel="No pathways found."
          />
          <div className="px-4 pb-4">

            <Pagination tone="cobalt" size="lg"
              page={page}
              totalPages={totalPages}
              onPageChange={setPage}
              totalLabel={`${filteredPathways.length} pathway${filteredPathways.length === 1 ? "" : "s"}`}
            />

          </div>
        </div>
      </div>

      <div className="bg-cn-p-card border border-cn-p-line rounded-cn-p overflow-hidden">
        <div className="flex items-center justify-between gap-3 mb-4">
          <div className="flex items-center gap-2.5">
            <div className="w-8 h-8 rounded-lg bg-cn-p-soft border border-cn-p-soft text-cn-p-soft-ink flex items-center justify-center shrink-0">
              <Percent className="w-4 h-4" />
            </div>
            <div>
              <h3 className="text-sm font-bold text-cn-p-ink leading-tight">Bundle Pricing</h3>
              <p className="text-xs text-cn-p-ink-2 font-light">
                Discount rules applied when students bundle multiple pathways.
              </p>
            </div>
          </div>
          <button
            type="button"
            onClick={() => setIsRuleFormOpen(true)}
            className="px-3.5 py-2 bg-cn-p-card hover:bg-cn-p-page text-cn-p-ink text-xs font-semibold rounded-xl border border-cn-p-line transition-all flex items-center gap-1.5 shrink-0"
            title="Add a bundle pricing rule"
            aria-label="Add a bundle pricing rule"
          >
            <Plus className="w-3.5 h-3.5" />
            Add rule
          </button>
        </div>

        <DataTable tone="cobalt" size="lg"
          columns={ruleColumns}
          rows={bundleRules}
          isLoading={bundleRulesQuery.isLoading}
          error={
            bundleRulesQuery.isError
              ? getApiErrorMessage(bundleRulesQuery.error, "Unable to load bundle rules.")
              : null
          }
          onRetry={bundleRulesQuery.refetch}
          emptyLabel="No bundle pricing rules yet."
        />
      </div>

      <PathwayFormModal
        isOpen={isFormOpen || Boolean(editingPathway)}
        pathway={editingPathway}
        onClose={() => {
          setIsFormOpen(false);
          setEditingPathway(null);
        }}
      />

      <ManagePathwayCoursesModal
        isOpen={Boolean(managingCoursesPathway)}
        pathway={managingCoursesPathway}
        onClose={() => setManagingCoursesPathway(null)}
      />

      <BundleRuleFormModal
        isOpen={isRuleFormOpen || Boolean(editingRule)}
        rule={editingRule}
        onClose={() => {
          setIsRuleFormOpen(false);
          setEditingRule(null);
        }}
      />

      <ConfirmDialog
        isOpen={Boolean(deletingPathway)}
        onClose={() => setDeletingPathway(null)}
        onConfirm={handleDeleteConfirm}
        isConfirming={deletePathwayMutation.isPending}
        title="Delete pathway"
        message={`Are you sure you want to delete "${deletingPathway?.name}"? This cannot be undone.`}
        confirmLabel="Delete"
      />

      <ConfirmDialog
        isOpen={Boolean(deletingRule)}
        onClose={() => setDeletingRule(null)}
        onConfirm={handleDeleteRuleConfirm}
        isConfirming={deleteBundleRuleMutation.isPending}
        title="Delete bundle rule"
        message={`Are you sure you want to delete the ${deletingRule?.pathway_count}-pathway bundle rule? This cannot be undone.`}
        confirmLabel="Delete"
      />
    </div>
  );
}

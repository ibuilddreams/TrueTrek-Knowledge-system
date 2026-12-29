"use client";

import { useEffect, useMemo, useState } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { Edit3, Layers, Percent, Plus, Route, Trash2 } from "lucide-react";
import { useDebouncedValue } from "@/hooks/useDebouncedValue";
import { deleteBundleRule, deletePathway, getAdminPathways, getBundleRules } from "@/services/pathwaysService";
import {
  createSeasonalSprint,
  createSponsorCode,
  getImpactSnapshot,
  getReferrerCredit,
  getSeasonalSprints,
  getSponsorCodes,
  saveReferrerCredit,
  sendAllAccessInvites,
} from "@/services/marketingService";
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

  const [sponsorForm, setSponsorForm] = useState({
    code: "",
    seat: "",
    plan: "ALL_ACCESS",
    interval: "MONTHLY",
    discount_percent: "",
    max_redemptions: "1",
  });
  const [referrerCredit, setReferrerCredit] = useState("");
  const [sprintForm, setSprintForm] = useState({
    name: "",
    season: "SIGNING",
    bundle: "ACCOUNTABILITY",
    starts_at: "",
  });
  const sponsorCodesQuery = useQuery({
    queryKey: ["sponsor-codes"],
    queryFn: async () => (await getSponsorCodes())?.data || [],
  });
  const sprintsQuery = useQuery({
    queryKey: ["seasonal-sprints"],
    queryFn: async () => (await getSeasonalSprints())?.data || [],
  });
  const referrerQuery = useQuery({
    queryKey: ["referrer-credit"],
    queryFn: async () => (await getReferrerCredit())?.data || null,
  });
  const referrerMutation = useMutation({
    mutationFn: () => saveReferrerCredit(referrerCredit),
    onSuccess: () => {
      toastSuccess("Referrer credit saved.");
      queryClient.invalidateQueries({ queryKey: ["referrer-credit"] });
    },
    onError: (mutationError) =>
      toastError(getApiErrorMessage(mutationError, "Could not save the referrer credit.")),
  });
  const impactQuery = useQuery({
    queryKey: ["marketing-impact"],
    queryFn: async () => (await getImpactSnapshot())?.data || null,
  });
  const createSprintMutation = useMutation({
    mutationFn: () =>
      createSeasonalSprint({
        ...sprintForm,
        starts_at: new Date(sprintForm.starts_at).toISOString(),
      }),
    onSuccess: () => {
      toastSuccess("Seasonal sprint opened at the same sticker price.");
      setSprintForm((prev) => ({ ...prev, name: "", starts_at: "" }));
      queryClient.invalidateQueries({ queryKey: ["seasonal-sprints"] });
    },
    onError: (mutationError) =>
      toastError(getApiErrorMessage(mutationError, "Could not open the sprint.")),
  });
  const inviteMutation = useMutation({
    mutationFn: sendAllAccessInvites,
    onSuccess: (response) =>
      toastSuccess(`Team Access invites sent: ${response?.data?.sent ?? 0}`),
    onError: (mutationError) =>
      toastError(getApiErrorMessage(mutationError, "Could not send Team Access invites.")),
  });
  const createSponsorMutation = useMutation({
    mutationFn: () =>
      createSponsorCode({
        ...sponsorForm,
        code: sponsorForm.code.trim().toUpperCase(),
        discount_percent: sponsorForm.discount_percent,
        max_redemptions: Number(sponsorForm.max_redemptions) || 1,
      }),
    onSuccess: () => {
      toastSuccess("Sponsor code created.");
      setSponsorForm((prev) => ({ ...prev, code: "", discount_percent: "" }));
      queryClient.invalidateQueries({ queryKey: ["sponsor-codes"] });
    },
    onError: (mutationError) =>
      toastError(getApiErrorMessage(mutationError, "Could not create sponsor code.")),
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

      <div className="bg-cn-p-card border border-cn-p-line rounded-cn-p overflow-hidden p-4">
        <h3 className="text-sm font-bold text-cn-p-ink">Sponsor and co-pay codes</h3>
        <p className="mt-1 text-xs text-cn-p-ink-2">
          Gold opens Personal (Tiers 1–4). Legacy opens Team Access. Parents and athletes can still upgrade to Team Access. The issuer sets the subsidy. Pathway prices stay unchanged.
        </p>
        <form
          className="mt-3 grid gap-2 sm:grid-cols-5"
          onSubmit={(event) => {
            event.preventDefault();
            createSponsorMutation.mutate();
          }}
        >
          <input
            value={sponsorForm.code}
            onChange={(event) => setSponsorForm((prev) => ({ ...prev, code: event.target.value }))}
            placeholder="Code"
            className="rounded-lg border border-cn-p-line px-3 py-2 text-xs"
          />
          <select
            value={sponsorForm.seat}
            onChange={(event) => {
              const seat = event.target.value;
              setSponsorForm((prev) => ({
                ...prev,
                seat,
                plan: seat === "GOLD" ? "PERSONAL" : seat === "LEGACY" ? "ALL_ACCESS" : prev.plan,
              }));
            }}
            className="rounded-lg border border-cn-p-line px-3 py-2 text-xs"
          >
            <option value="">Seat</option>
            <option value="GOLD">Gold</option>
            <option value="LEGACY">Legacy</option>
          </select>
          <select
            value={sponsorForm.plan}
            onChange={(event) => setSponsorForm((prev) => ({ ...prev, plan: event.target.value }))}
            className="rounded-lg border border-cn-p-line px-3 py-2 text-xs"
          >
            <option value="PERSONAL">Personal</option>
            <option value="ALL_ACCESS">Team Access</option>
          </select>
          <select
            value={sponsorForm.interval}
            onChange={(event) => setSponsorForm((prev) => ({ ...prev, interval: event.target.value }))}
            className="rounded-lg border border-cn-p-line px-3 py-2 text-xs"
          >
            <option value="MONTHLY">Monthly</option>
            <option value="YEARLY">Yearly</option>
          </select>
          <input
            value={sponsorForm.discount_percent}
            onChange={(event) =>
              setSponsorForm((prev) => ({ ...prev, discount_percent: event.target.value }))
            }
            placeholder="Discount %"
            className="rounded-lg border border-cn-p-line px-3 py-2 text-xs"
          />
          <button
            type="submit"
            disabled={createSponsorMutation.isPending}
            className="rounded-lg border border-cn-p-line px-3 py-2 text-xs font-semibold"
          >
            Add code
          </button>
        </form>
        <ul className="mt-3 space-y-1 text-xs text-cn-p-ink-2">
          {(sponsorCodesQuery.data || []).map((row) => (
            <li key={row.id}>
              {row.code} · {row.seat || row.plan} · {row.discount_percent}% · {row.redemption_count}/{row.max_redemptions}
            </li>
          ))}
        </ul>
      </div>

      <div className="bg-cn-p-card border border-cn-p-line rounded-cn-p overflow-hidden p-4">
        <h3 className="text-sm font-bold text-cn-p-ink">Seasonal cohort sprint</h3>
        <p className="mt-1 text-xs text-cn-p-ink-2">
          Same sticker price. A 30-day window bundles live accountability, office hours, or a resume and portfolio audit.
        </p>
        <form
          className="mt-3 grid gap-2 sm:grid-cols-4"
          onSubmit={(event) => {
            event.preventDefault();
            createSprintMutation.mutate();
          }}
        >
          <input
            value={sprintForm.name}
            onChange={(event) => setSprintForm((prev) => ({ ...prev, name: event.target.value }))}
            placeholder="Sprint name"
            className="rounded-lg border border-cn-p-line px-3 py-2 text-xs"
          />
          <select
            value={sprintForm.season}
            onChange={(event) => setSprintForm((prev) => ({ ...prev, season: event.target.value }))}
            className="rounded-lg border border-cn-p-line px-3 py-2 text-xs"
          >
            <option value="SIGNING">Signing period</option>
            <option value="OFFSEASON">Offseason</option>
            <option value="Q1">Q1 reset</option>
          </select>
          <select
            value={sprintForm.bundle}
            onChange={(event) => setSprintForm((prev) => ({ ...prev, bundle: event.target.value }))}
            className="rounded-lg border border-cn-p-line px-3 py-2 text-xs"
          >
            <option value="ACCOUNTABILITY">Live accountability</option>
            <option value="OFFICE_HOURS">Office hours</option>
            <option value="PORTFOLIO">Resume or portfolio audit</option>
          </select>
          <input
            type="datetime-local"
            value={sprintForm.starts_at}
            onChange={(event) => setSprintForm((prev) => ({ ...prev, starts_at: event.target.value }))}
            className="rounded-lg border border-cn-p-line px-3 py-2 text-xs"
          />
          <button type="submit" className="rounded-lg border border-cn-p-line px-3 py-2 text-xs font-semibold">
            Open 30-day sprint
          </button>
        </form>
        <ul className="mt-3 space-y-1 text-xs text-cn-p-ink-2">
          {(sprintsQuery.data || []).map((row) => (
            <li key={row.id}>
              {row.name} · {row.season} · {row.bundle}
              {row.live_session_id ? " · live session scheduled" : ""}
            </li>
          ))}
        </ul>
      </div>

      <div className="bg-cn-p-card border border-cn-p-line rounded-cn-p overflow-hidden p-4">
        <h3 className="text-sm font-bold text-cn-p-ink">Referrer account credit</h3>
        <p className="mt-1 text-xs text-cn-p-ink-2">
          The friend still gets $20 off one course. Set the referrer credit here. Checkout leaves credit unposted while this is empty.
        </p>
        <form
          className="mt-3 flex flex-wrap gap-2"
          onSubmit={(event) => {
            event.preventDefault();
            referrerMutation.mutate();
          }}
        >
          <input
            value={referrerCredit || referrerQuery.data?.referrer_credit_amount || ""}
            onChange={(event) => setReferrerCredit(event.target.value)}
            placeholder="Credit amount"
            className="rounded-lg border border-cn-p-line px-3 py-2 text-xs"
          />
          <button type="submit" className="rounded-lg border border-cn-p-line px-3 py-2 text-xs font-semibold">
            Save referrer credit
          </button>
        </form>
      </div>

      <div className="bg-cn-p-card border border-cn-p-line rounded-cn-p overflow-hidden p-4">
        <h3 className="text-sm font-bold text-cn-p-ink">School and academy impact</h3>
        {impactQuery.data && (
          <p className="mt-2 text-xs text-cn-p-ink-2">
            Average completion {impactQuery.data.average_completion}%. Readiness badges{" "}
            {impactQuery.data.course_readiness_badges}. Pathway credentials {impactQuery.data.pathway_credentials}.
            Graduating seniors {impactQuery.data.graduating_seniors}.
          </p>
        )}
        <button
          type="button"
          onClick={() => inviteMutation.mutate()}
          className="mt-3 rounded-lg border border-cn-p-line px-3 py-2 text-xs font-semibold"
        >
          Invite graduating seniors and families to Team Access
        </button>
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

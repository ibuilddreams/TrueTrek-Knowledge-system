"use client";

import { useEffect, useState } from "react";
import { useQuery } from "@tanstack/react-query";
import { usePathname, useRouter, useSearchParams } from "next/navigation";
import { useDebouncedValue } from "@/hooks/useDebouncedValue";
import { getSharedBrandKits } from "@/services/brandValidatorService";
import { INTRO_STATUS_LABELS, INTRO_STATUS_TONES, ADMIN_INTRO_STATUSES } from "@/lib/brandKit";
import { getApiErrorMessage } from "@/lib/apiErrors";
import { formatDateTime } from "@/lib/adminFormatters";
import SearchBar from "@/components/ui/SearchBar";
import SearchableSelect from "@/components/ui/SearchableSelect";
import DataTable from "@/components/ui/DataTable";
import Pagination from "@/components/ui/Pagination";
import BrandKitIntroModal from "@/components/features/admin/BrandKitIntroModal";
import {
  PortalPageHead,
  PortalPill,
} from "@/components/features/portal/shell/PortalUI";

const PAGE_SIZE = 10;

const STATUS_FILTER_OPTIONS = [
  { value: "", label: "All statuses" },
  ...ADMIN_INTRO_STATUSES.map((value) => ({ value, label: INTRO_STATUS_LABELS[value] })),
];

/**
 * Students who have asked to be introduced to businesses.
 *
 * Only kits a student actually shared appear here — the server scopes the
 * queryset, because a kit nobody asked us to act on is their own work and not
 * an admin's to read.
 */
export default function BrandKitsTab() {
  const router = useRouter();
  const pathname = usePathname();
  const searchParams = useSearchParams();
  const [searchInput, setSearchInput] = useState("");
  const debouncedSearch = useDebouncedValue(searchInput, 300);
  const [statusFilter, setStatusFilter] = useState("");
  const [page, setPage] = useState(1);
  const [selectedKitId, setSelectedKitId] = useState(null);

  // Deep-linked from the notification bell (`?kit=<id>`) — open that request
  // whatever page or filter it would otherwise be behind, then drop the
  // parameter so closing the modal doesn't reopen it, exactly as Student
  // Concerns does.
  useEffect(() => {
    const kitParam = searchParams.get("kit");
    if (!kitParam) return;

    setSelectedKitId(Number(kitParam));

    const params = new URLSearchParams(searchParams.toString());
    params.delete("kit");
    const query = params.toString();
    router.replace(query ? `${pathname}?${query}` : pathname, { scroll: false });
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [searchParams]);

  const { data, isLoading, isError, error, refetch } = useQuery({
    queryKey: ["admin-brand-kits", page, statusFilter, debouncedSearch],
    queryFn: async () => {
      const response = await getSharedBrandKits({
        page,
        pageSize: PAGE_SIZE,
        introStatus: statusFilter || undefined,
        search: debouncedSearch || undefined,
      });
      return response?.data || { count: 0, results: [] };
    },
  });

  const rows = data?.results || [];
  const count = data?.count || 0;
  const totalPages = Math.max(1, Math.ceil(count / PAGE_SIZE));

  const columns = [
    {
      key: "student",
      header: "Student",
      render: (kit) => (
        <div>
          <span className="font-semibold text-cn-p-ink">{kit.student_name || "—"}</span>
          <p className="text-[11px] font-light text-cn-p-ink-2">{kit.student_email}</p>
        </div>
      ),
    },
    {
      key: "kit",
      header: "Kit",
      render: (kit) => (
        <div>
          <span className="text-cn-p-ink">{kit.athlete_name || "—"}</span>
          {kit.sport_line && (
            <p className="text-[11px] font-light text-cn-p-ink-2">{kit.sport_line}</p>
          )}
        </div>
      ),
    },
    {
      key: "score",
      header: "Score",
      render: (kit) => (
        <span className="font-semibold tabular-nums text-cn-p-ink">
          {typeof kit.score === "number" ? `${kit.score}/100` : "—"}
        </span>
      ),
    },
    {
      key: "intro_status",
      header: "Status",
      render: (kit) => (
        <PortalPill tone={INTRO_STATUS_TONES[kit.intro_status] || "neutral"}>
          {INTRO_STATUS_LABELS[kit.intro_status] || kit.intro_status}
        </PortalPill>
      ),
    },
    {
      key: "shared_at",
      header: "Asked",
      render: (kit) => (
        <span className="whitespace-nowrap text-cn-p-ink-2">
          {kit.shared_at ? formatDateTime(kit.shared_at) : "—"}
        </span>
      ),
    },
  ];

  return (
    <div className="grid grid-cols-[minmax(0,1fr)] gap-6">
      <PortalPageHead
        title="Sponsor introductions"
        subtitle="Students whose media kit passed review and who asked us to put them in front of businesses."
      />

      <div className="flex flex-col gap-3 rounded-cn-p border border-cn-p-line bg-cn-p-card p-4 sm:flex-row sm:items-center">
        <SearchBar
          tone="cobalt"
          size="lg"
          value={searchInput}
          onChange={(value) => {
            setSearchInput(value);
            setPage(1);
          }}
          placeholder="Search by student or athlete name..."
        />
        <div className="w-full shrink-0 sm:w-56">
          <SearchableSelect
            tone="cobalt"
            size="lg"
            placeholder="All statuses"
            options={STATUS_FILTER_OPTIONS}
            value={statusFilter}
            onChange={(value) => {
              setStatusFilter(value);
              setPage(1);
            }}
          />
        </div>
      </div>

      <div className="overflow-hidden rounded-cn-p border border-cn-p-line bg-cn-p-card">
        <DataTable
          tone="cobalt"
          size="lg"
          columns={columns}
          rows={rows}
          isLoading={isLoading}
          error={isError ? getApiErrorMessage(error, "Unable to load shared kits.") : null}
          onRetry={refetch}
          onRowClick={(kit) => setSelectedKitId(kit.id)}
          emptyLabel="No students have asked for an introduction yet."
        />
        <div className="px-4 pb-4">
          <Pagination
            tone="cobalt"
            size="lg"
            page={page}
            totalPages={totalPages}
            onPageChange={setPage}
            totalLabel={`${count} request${count === 1 ? "" : "s"}`}
          />
        </div>
      </div>

      <BrandKitIntroModal
        kitId={selectedKitId}
        isOpen={Boolean(selectedKitId)}
        onClose={() => setSelectedKitId(null)}
      />
    </div>
  );
}

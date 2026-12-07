"use client";

import { useEffect, useMemo, useState } from "react";
import { usePathname, useRouter, useSearchParams } from "next/navigation";
import { useQuery } from "@tanstack/react-query";
import { CalendarClock, MessageCircleQuestion, UserRoundCheck } from "lucide-react";
import { getAdminAdvisors } from "@/services/advisorService";
import { useDebouncedValue } from "@/hooks/useDebouncedValue";
import { useSortConfig } from "@/hooks/useSortConfig";
import { sortRows } from "@/lib/sorting";
import { getApiErrorMessage } from "@/lib/apiErrors";
import { AUTH_ROLES } from "@/constants/auth";
import { formatDate } from "@/lib/adminFormatters";
import SearchBar from "@/components/ui/SearchBar";
import SearchableSelect from "@/components/ui/SearchableSelect";
import StatCard from "@/components/ui/StatCard";
import DataTable from "@/components/ui/DataTable";
import Pagination from "@/components/ui/Pagination";
import StatusBadge from "@/components/ui/StatusBadge";
import AdminAdvisorDetailScreen from "@/components/features/admin/AdminAdvisorDetailScreen";
import AdvisorIdentityCell from "@/components/features/admin/AdvisorIdentityCell";
import { portalHref } from "@/components/features/portal/shell/portalNav";
import {
  PortalButton,
  PortalPageHead,
  PortalPill,
} from "@/components/features/portal/shell/PortalUI";

const PAGE_SIZE = 10;

const STATUS_FILTER_OPTIONS = [
  { value: "", label: "All statuses" },
  { value: "ACTIVE", label: "Active" },
  { value: "SUSPENDED", label: "Suspended" },
  { value: "DEACTIVATED", label: "Deactivated" },
];

/**
 * Admin → Advisors: the advisory council, and what is waiting on each of them.
 *
 * The list is **not** the student's advisor picker. That one drops anybody
 * suspended or deactivated so a student can never book them; this one is the
 * roster as the person who maintains it sees it, so the flag is what puts
 * somebody on the list and the account's status is a column rather than a
 * filter (`advisor/meetings.py::admin_advisor_queryset`).
 *
 * Read-only, like Daily Quests' submissions feed and the wargamer's runs: the
 * questions and meetings here are already being acted on by the advisor, and
 * the one thing an admin changes about one of them — the `is_advisor` flag
 * itself — is edited where every other account field is, in Admin → Teachers.
 *
 * The detail screen is a query param rather than a path segment, the same
 * shape `TeachersTab` uses (`?teacherId=`): the portal route forwards only its
 * first slug, and a param keeps the screen linkable with the back button
 * leaving it.
 */
export default function AdvisorsTab() {
  const router = useRouter();
  const pathname = usePathname();
  const searchParams = useSearchParams();

  const [searchInput, setSearchInput] = useState("");
  const debouncedSearch = useDebouncedValue(searchInput, 300);
  const [statusFilter, setStatusFilter] = useState("");
  const [page, setPage] = useState(1);
  const [sortConfig, toggleSort] = useSortConfig();

  const advisorsQuery = useQuery({
    queryKey: ["admin-advisors"],
    queryFn: async () => (await getAdminAdvisors())?.data || [],
  });

  const advisors = useMemo(() => advisorsQuery.data || [], [advisorsQuery.data]);

  const detailId = searchParams.get("advisorId");
  const openDetail = (id) => {
    const params = new URLSearchParams(searchParams.toString());
    params.set("advisorId", String(id));
    router.push(`${pathname}?${params.toString()}`, { scroll: false });
  };
  const closeDetail = () => {
    const params = new URLSearchParams(searchParams.toString());
    params.delete("advisorId");
    const query = params.toString();
    router.push(query ? `${pathname}?${query}` : pathname, { scroll: false });
  };

  useEffect(() => {
    setPage(1);
  }, [debouncedSearch, statusFilter, sortConfig]);

  const totals = useMemo(
    () =>
      advisors.reduce(
        (sums, advisor) => ({
          active: sums.active + (advisor.account_status === "ACTIVE" ? 1 : 0),
          newInquiries: sums.newInquiries + (advisor.new_inquiry_count || 0),
          pendingMeetings: sums.pendingMeetings + (advisor.pending_meeting_count || 0),
        }),
        { active: 0, newInquiries: 0, pendingMeetings: 0 },
      ),
    [advisors],
  );

  const filteredAdvisors = useMemo(() => {
    const query = debouncedSearch.trim().toLowerCase();
    return advisors.filter((advisor) => {
      const haystack =
        `${advisor.name || ""} ${advisor.email || ""} ${advisor.headline || ""}`.toLowerCase();
      const matchesSearch = !query || haystack.includes(query);
      const matchesStatus = !statusFilter || advisor.account_status === statusFilter;
      return matchesSearch && matchesStatus;
    });
  }, [advisors, debouncedSearch, statusFilter]);

  const sortAccessors = {
    name: (advisor) => advisor.name || "",
    status: (advisor) => advisor.account_status || "",
    application: (advisor) => advisor.application_status || "",
    questions: (advisor) => advisor.inquiry_count || 0,
    meetings: (advisor) => advisor.meeting_count || 0,
    availability: (advisor) => advisor.availability_window_count || 0,
    joined: (advisor) => (advisor.date_joined ? new Date(advisor.date_joined) : null),
  };
  const sortedAdvisors = sortRows(filteredAdvisors, sortConfig, sortAccessors);

  const totalPages = Math.max(1, Math.ceil(sortedAdvisors.length / PAGE_SIZE));
  const paginatedAdvisors = sortedAdvisors.slice((page - 1) * PAGE_SIZE, page * PAGE_SIZE);

  const columns = [
    {
      key: "name",
      header: "Advisor",
      sortable: true,
      render: (advisor) => <AdvisorIdentityCell advisor={advisor} />,
    },
    {
      key: "status",
      header: "Status",
      sortable: true,
      render: (advisor) => (
        <StatusBadge tone="cobalt" size="lg" status={advisor.account_status} />
      ),
    },
    {
      // How this advisor reached the roster, which is a different question
      // from whether their account works. The flag is what puts somebody
      // here and only an approval ever sets it, so a rejected applicant is
      // not on this list at all — they are a teacher row in Admin → Teachers,
      // where both applications are shown. What this column separates is the
      // advisors who came through the queue from the ones an admin appointed,
      // invited or seeded, who hold no application at all.
      key: "application",
      header: "Application",
      sortable: true,
      render: (advisor) =>
        advisor.application_status ? (
          <StatusBadge tone="cobalt" size="lg" status={advisor.application_status} />
        ) : (
          <span
            className="text-xs font-semibold text-cn-p-ink-2"
            title="No application — this advisor was added by an admin."
          >
            Appointed
          </span>
        ),
    },
    {
      key: "questions",
      header: "From the website",
      sortable: true,
      render: (advisor) => (
        <span className="inline-flex items-center gap-2">
          <span className="tabular-nums text-cn-p-ink">{advisor.inquiry_count || 0}</span>
          {advisor.new_inquiry_count > 0 && (
            <PortalPill tone="blue">{advisor.new_inquiry_count} new</PortalPill>
          )}
        </span>
      ),
    },
    {
      key: "meetings",
      header: "Meetings",
      sortable: true,
      render: (advisor) => (
        <span className="inline-flex items-center gap-2">
          <span className="tabular-nums text-cn-p-ink">{advisor.meeting_count || 0}</span>
          {advisor.pending_meeting_count > 0 && (
            <PortalPill tone="warn">{advisor.pending_meeting_count} to answer</PortalPill>
          )}
        </span>
      ),
    },
    {
      key: "availability",
      header: "Weekly windows",
      sortable: true,
      // An advisor with no window has set no calendar, so nobody can book
      // them however active the account is. Said in words rather than as a
      // bare 0, because that is the usual reason a council member is quiet.
      render: (advisor) =>
        advisor.availability_window_count > 0 ? (
          <span className="tabular-nums text-cn-p-ink">
            {advisor.availability_window_count}
          </span>
        ) : (
          <span className="text-cn-p-muted">Not set</span>
        ),
    },
    {
      key: "joined",
      header: "Joined",
      sortable: true,
      render: (advisor) => formatDate(advisor.date_joined),
    },
  ];

  if (detailId) {
    return <AdminAdvisorDetailScreen advisorId={detailId} onBack={closeDetail} />;
  }

  return (
    <div className="grid grid-cols-[minmax(0,1fr)] gap-6">
      <PortalPageHead
        title="Advisors"
        subtitle="The advisory council, the questions people send them from the website, and the meetings they have been asked for."
      >
        {/* Where advisors come from: an advisor *is* a teacher an admin
            flagged, so the roster is maintained on the teacher's own record
            rather than by a second form here. */}
        <PortalButton
          as="link"
          variant="sec"
          href={portalHref(AUTH_ROLES.ADMIN, "teachers")}
        >
          Manage teachers
        </PortalButton>
      </PortalPageHead>

      <div className="grid grid-cols-1 gap-4 sm:grid-cols-3">
        <StatCard
          tone="cobalt"
          size="lg"
          label="Active advisors"
          value={totals.active}
          hint="Flagged and able to take questions"
          icon={UserRoundCheck}
          accent="emerald"
        />
        <StatCard
          tone="cobalt"
          size="lg"
          label="Unread website questions"
          value={totals.newInquiries}
          hint="Across the whole council"
          icon={MessageCircleQuestion}
        />
        <StatCard
          tone="cobalt"
          size="lg"
          label="Meeting requests waiting"
          value={totals.pendingMeetings}
          hint="Students waiting on an answer"
          icon={CalendarClock}
          accent="rose"
        />
      </div>

      <div className="flex flex-col gap-3 rounded-cn-p border border-cn-p-line bg-cn-p-card p-4 sm:flex-row sm:items-center">
        <div className="flex min-w-0 flex-1 flex-col gap-3 sm:flex-row sm:items-center">
          <SearchBar
            tone="cobalt"
            size="lg"
            value={searchInput}
            onChange={setSearchInput}
            placeholder="Search advisors by name, email or speciality..."
          />
          <div className="w-full shrink-0 sm:w-56">
            <SearchableSelect
              tone="cobalt"
              size="lg"
              placeholder="All Statuses"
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
          rows={paginatedAdvisors}
          isLoading={advisorsQuery.isLoading}
          error={
            advisorsQuery.isError
              ? getApiErrorMessage(advisorsQuery.error, "Unable to load advisors.")
              : null
          }
          onRetry={() => advisorsQuery.refetch()}
          onRowClick={(advisor) => openDetail(advisor.id)}
          emptyLabel="No advisors yet. Flag a teacher as an advisor from Admin → Teachers."
          sortConfig={sortConfig}
          onSortChange={toggleSort}
        />
        <div className="px-4 pb-4">
          <Pagination
            tone="cobalt"
            size="lg"
            page={page}
            totalPages={totalPages}
            onPageChange={setPage}
            totalLabel={`${filteredAdvisors.length} advisor${
              filteredAdvisors.length === 1 ? "" : "s"
            }`}
          />
        </div>
      </div>
    </div>
  );
}

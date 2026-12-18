"use client";

import { useEffect, useMemo, useState } from "react";
import { usePathname, useRouter, useSearchParams } from "next/navigation";
import { useMutation, useQuery } from "@tanstack/react-query";
import {
  CalendarClock,
  Edit3,
  Eye,
  MessageCircleQuestion,
  Trash2,
  UserCheck,
  UserRoundCheck,
  UserX,
} from "lucide-react";
import { getAdminAdvisors } from "@/services/advisorService";
import {
  deleteTeacher,
  permanentlyDeleteTeacher,
  updateTeacher,
} from "@/services/teachersService";
import { useDebouncedValue } from "@/hooks/useDebouncedValue";
import { useSortConfig } from "@/hooks/useSortConfig";
import { sortRows } from "@/lib/sorting";
import { getApiErrorMessage } from "@/lib/apiErrors";
import { toastError, toastSuccess } from "@/lib/toast";
import { formatDate } from "@/lib/adminFormatters";
import SearchBar from "@/components/ui/SearchBar";
import SearchableSelect from "@/components/ui/SearchableSelect";
import StatCard from "@/components/ui/StatCard";
import DataTable from "@/components/ui/DataTable";
import Pagination from "@/components/ui/Pagination";
import StatusBadge from "@/components/ui/StatusBadge";
import ActionMenu from "@/components/ui/ActionMenu";
import ConfirmDialog from "@/components/ui/ConfirmDialog";
import AdminAdvisorDetailScreen from "@/components/features/admin/AdminAdvisorDetailScreen";
import AdvisorIdentityCell from "@/components/features/admin/AdvisorIdentityCell";
import EditTeacherModal from "@/components/features/admin/EditTeacherModal";
import {
  PortalPageHead,
  PortalPill,
} from "@/components/features/portal/shell/PortalUI";

/** Shape `EditTeacherModal` expects — advisors are teacher accounts. */
function advisorAsTeacher(advisor) {
  if (!advisor) return null;
  return {
    id: advisor.id,
    email: advisor.email,
    first_name: advisor.first_name || "",
    last_name: advisor.last_name || "",
    full_name: advisor.name || "",
    account_status: advisor.account_status || "ACTIVE",
    is_advisor: true,
  };
}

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
 * Account edits still go through the teacher APIs — an advisor *is* a
 * teacher carrying `is_advisor` — but the Actions menu lives here too so an
 * admin does not have to bounce to Teachers for view / edit / deactivate.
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
  const [editingAdvisor, setEditingAdvisor] = useState(null);
  const [deactivatingAdvisor, setDeactivatingAdvisor] = useState(null);
  const [activatingAdvisor, setActivatingAdvisor] = useState(null);
  const [deletingAdvisor, setDeletingAdvisor] = useState(null);
  const [isDeactivating, setIsDeactivating] = useState(false);
  const [isActivating, setIsActivating] = useState(false);

  const advisorsQuery = useQuery({
    queryKey: ["admin-advisors"],
    queryFn: async () => (await getAdminAdvisors())?.data || [],
  });

  const advisors = useMemo(() => advisorsQuery.data || [], [advisorsQuery.data]);
  const refreshAdvisors = () => advisorsQuery.refetch();

  const deleteAdvisorMutation = useMutation({
    mutationFn: (id) => permanentlyDeleteTeacher(id),
  });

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

  const handleDeactivateConfirm = async () => {
    if (!deactivatingAdvisor) return;
    setIsDeactivating(true);
    try {
      await deleteTeacher(deactivatingAdvisor.id);
      toastSuccess("Advisor deactivated successfully.");
      setDeactivatingAdvisor(null);
      refreshAdvisors();
    } catch (error) {
      toastError(getApiErrorMessage(error, "Unable to deactivate advisor."));
    } finally {
      setIsDeactivating(false);
    }
  };

  const handleActivateConfirm = async () => {
    if (!activatingAdvisor) return;
    setIsActivating(true);
    try {
      await updateTeacher(activatingAdvisor.id, { account_status: "ACTIVE" });
      toastSuccess("Advisor activated successfully.");
      setActivatingAdvisor(null);
      refreshAdvisors();
    } catch (error) {
      toastError(getApiErrorMessage(error, "Unable to activate advisor."));
    } finally {
      setIsActivating(false);
    }
  };

  const handleDeleteConfirm = async () => {
    if (!deletingAdvisor) return;
    try {
      await deleteAdvisorMutation.mutateAsync(deletingAdvisor.id);
      toastSuccess("Advisor permanently deleted.");
      setDeletingAdvisor(null);
      refreshAdvisors();
    } catch (error) {
      toastError(getApiErrorMessage(error, "Unable to delete advisor."));
    }
  };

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
    {
      key: "actions",
      header: "Actions",
      render: (advisor) => (
        <ActionMenu
          actions={[
            {
              key: "view",
              label: "View profile",
              icon: Eye,
              onSelect: () => openDetail(advisor.id),
            },
            {
              key: "edit",
              label: "Edit advisor",
              icon: Edit3,
              onSelect: () => setEditingAdvisor(advisor),
            },
            advisor.account_status !== "DEACTIVATED" && {
              key: "deactivate",
              label: "Deactivate",
              icon: UserX,
              tone: "danger",
              onSelect: () => setDeactivatingAdvisor(advisor),
            },
            advisor.account_status !== "ACTIVE" && {
              key: "activate",
              label: "Activate",
              icon: UserCheck,
              onSelect: () => setActivatingAdvisor(advisor),
            },
            {
              key: "delete",
              label: "Delete permanently",
              icon: Trash2,
              tone: "danger",
              onSelect: () => setDeletingAdvisor(advisor),
            },
          ]}
        />
      ),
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
      />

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

      <ConfirmDialog
        isOpen={Boolean(deactivatingAdvisor)}
        onClose={() => setDeactivatingAdvisor(null)}
        onConfirm={handleDeactivateConfirm}
        isConfirming={isDeactivating}
        title="Deactivate advisor"
        message={`Are you sure you want to deactivate "${deactivatingAdvisor?.name}"?`}
        confirmLabel="Deactivate"
      />

      <ConfirmDialog
        isOpen={Boolean(activatingAdvisor)}
        onClose={() => setActivatingAdvisor(null)}
        onConfirm={handleActivateConfirm}
        isConfirming={isActivating}
        title="Activate advisor"
        message={`Are you sure you want to activate "${activatingAdvisor?.name}"?`}
        confirmLabel="Activate"
      />

      <ConfirmDialog
        isOpen={Boolean(deletingAdvisor)}
        onClose={() => setDeletingAdvisor(null)}
        onConfirm={handleDeleteConfirm}
        isConfirming={deleteAdvisorMutation.isPending}
        title="Permanently delete advisor"
        message={`Are you sure you want to permanently delete "${deletingAdvisor?.name}"? This action cannot be undone and will remove their teacher account and course assignments.`}
        confirmLabel="Delete permanently"
      />

      <EditTeacherModal
        isOpen={Boolean(editingAdvisor)}
        onClose={() => setEditingAdvisor(null)}
        teacher={advisorAsTeacher(editingAdvisor)}
        title="Edit advisor"
        onUpdated={refreshAdvisors}
      />
    </div>
  );
}

"use client";

import { useEffect, useState } from "react";
import { usePathname, useRouter, useSearchParams } from "next/navigation";
import {
  BookPlus,
  Edit3,
  Eye,
  Layers,
  RefreshCw,
  Sparkles,
  Trash2,
  UserPlus,
} from "lucide-react";
import { useAdminCourses } from "@/hooks/admin/useAdminCourses";
import { useAdminEnrollments } from "@/hooks/admin/useAdminEnrollments";
import {
  isGenerationRunning,
  useAiCourseGenerationWatcher,
} from "@/hooks/admin/useAiCourseGeneration";
import { useDebouncedValue } from "@/hooks/useDebouncedValue";
import { usePaginationAnchor } from "@/hooks/usePaginationAnchor";
import { useSortConfig } from "@/hooks/useSortConfig";
import { sortRows } from "@/lib/sorting";
import { deleteCourse } from "@/services/coursesService";
import { getCategories } from "@/services/categoriesService";
import { getTags } from "@/services/tagsService";
import { getApiErrorMessage } from "@/lib/apiErrors";
import { toastError, toastSuccess } from "@/lib/toast";
import { formatAmount, formatDate } from "@/lib/adminFormatters";
import {
  DELIVERY_MODE_OPTIONS,
  deliveryModeDescription,
  deliveryModeLabel,
} from "@/lib/courseDeliveryMode";
import SearchBar from "@/components/ui/SearchBar";
import SearchableSelect from "@/components/ui/SearchableSelect";
import DataTable from "@/components/ui/DataTable";
import Pagination from "@/components/ui/Pagination";
import StatusBadge from "@/components/ui/StatusBadge";
import DeliveryModeBadge from "@/components/ui/DeliveryModeBadge";
import Tooltip from "@/components/ui/Tooltip";
import ActionMenu from "@/components/ui/ActionMenu";
import ConfirmDialog from "@/components/ui/ConfirmDialog";
import CourseDetailModal from "@/components/features/admin/CourseDetailModal";
import EnrollStudentModal from "@/components/features/admin/EnrollStudentModal";
import CreateCourseModal from "@/components/features/admin/CreateCourseModal";
import AiCourseModal from "@/components/features/admin/AiCourseModal";
import AiGenerationBanner from "@/components/features/admin/AiGenerationBanner";
import UpdateCourseStatusModal from "@/components/features/admin/UpdateCourseStatusModal";
import ManageModulesModal from "@/components/features/admin/ManageModulesModal";
import { PortalPageHead } from "@/components/features/portal/shell/PortalUI";

const PAGE_SIZE = 10;

const DELIVERY_MODE_FILTER_OPTIONS = [
  { value: "", label: "All course types" },
  ...DELIVERY_MODE_OPTIONS.map(({ value, label }) => ({ value, label })),
];

const STATUS_FILTER_OPTIONS = [
  { value: "", label: "All statuses" },
  { value: "DRAFT", label: "Draft" },
  { value: "PUBLISHED", label: "Published" },
  { value: "ARCHIVED", label: "Archived" },
  { value: "ACTIVE", label: "Active" },
  { value: "COMPLETED", label: "Completed" },
];

export default function CoursesTab() {
  const router = useRouter();
  const pathname = usePathname();
  const searchParams = useSearchParams();
  const { items, status, error, loadCourses } = useAdminCourses();
  const { loadEnrollments } = useAdminEnrollments();

  const [searchInput, setSearchInput] = useState("");
  const debouncedSearch = useDebouncedValue(searchInput, 300);
  const [statusFilter, setStatusFilter] = useState("");
  const [categoryFilter, setCategoryFilter] = useState("");
  const [tagFilter, setTagFilter] = useState("");
  const [deliveryModeFilter, setDeliveryModeFilter] = useState("");
  const [categories, setCategories] = useState([]);
  const [tags, setTags] = useState([]);
  const [page, setPage] = useState(1);
  const [tableRef, changePage] = usePaginationAnchor(setPage);
  const [sortConfig, toggleSort] = useSortConfig();

  const [viewCourseId, setViewCourseId] = useState(null);

  // Topbar search deep-links here with `?courseId=` — same param the teacher
  // courses screen already uses — so picking a course opens its detail modal.
  useEffect(() => {
    const linkedId = searchParams.get("courseId");
    if (linkedId) setViewCourseId(linkedId);
  }, [searchParams]);
  const [enrollCourseId, setEnrollCourseId] = useState(null);
  const [editingCourse, setEditingCourse] = useState(null);
  const [statusUpdatingCourse, setStatusUpdatingCourse] = useState(null);
  const [deletingCourse, setDeletingCourse] = useState(null);
  const [isDeleting, setIsDeleting] = useState(false);
  const [isCreateModalOpen, setIsCreateModalOpen] = useState(false);
  const [isAiModalOpen, setIsAiModalOpen] = useState(false);
  const [aiResumeJobId, setAiResumeJobId] = useState(null);
  const [managingModulesCourse, setManagingModulesCourse] = useState(null);

  useEffect(() => {
    let isMounted = true;

    (async () => {
      try {
        const [categoriesResponse, tagsResponse] = await Promise.all([
          getCategories(),
          getTags(),
        ]);
        if (!isMounted) return;
        setCategories(categoriesResponse?.data?.results || []);
        setTags(tagsResponse?.data || []);
      } catch (error) {
        if (isMounted)
          toastError(
            getApiErrorMessage(error, "Unable to load filter options."),
          );
      }
    })();

    return () => {
      isMounted = false;
    };
  }, []);

  const refreshCourses = () =>
    loadCourses({
      force: true,
      search: debouncedSearch || undefined,
      status: statusFilter || undefined,
      category: categoryFilter || undefined,
      tags: tagFilter || undefined,
      deliveryMode: deliveryModeFilter || undefined,
    });

  useEffect(() => {
    refreshCourses();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [debouncedSearch, statusFilter, categoryFilter, tagFilter, deliveryModeFilter]);

  useEffect(() => {
    setPage(1);
  }, [
    debouncedSearch,
    statusFilter,
    categoryFilter,
    tagFilter,
    deliveryModeFilter,
    sortConfig,
  ]);

  // AI generation outlives the wizard that started it (the backend thread has no
  // deadline and keeps running after the modal closes), so this asks the server
  // what this admin has in flight rather than relying on state that a tab switch
  // would throw away. onSucceeded is what puts a course generated while the
  // wizard was closed into the table without a manual refresh.
  const {
    job: aiJob,
    visibleJob: aiBannerJob,
    dismiss: dismissAiGeneration,
    refetch: refetchAiGeneration,
  } = useAiCourseGenerationWatcher({ onSucceeded: () => refreshCourses() });

  // A generation already in flight opens the wizard onto *that* job rather than
  // a blank form: only one generation per admin is allowed at a time, so a
  // second form could end only in a 409.
  const openAiWizard = () => {
    setAiResumeJobId(isGenerationRunning(aiJob) ? aiJob.id : null);
    setIsAiModalOpen(true);
  };

  const openAiGeneration = () => {
    if (!aiBannerJob) return;
    setAiResumeJobId(aiBannerJob.id);
    setIsAiModalOpen(true);
  };

  const closeAiModal = () => {
    setIsAiModalOpen(false);
    setAiResumeJobId(null);
  };

  const categoryFilterOptions = [
    { value: "", label: "All categories" },
    ...categories.map((category) => ({
      value: String(category.id),
      label: category.name,
    })),
  ];

  const tagFilterOptions = [
    { value: "", label: "All tags" },
    ...tags.map((tag) => ({ value: String(tag.id), label: tag.name })),
  ];

  const courseSortAccessors = {
    code: (course) => course.code || "",
    title: (course) => course.title || "",
    category: (course) => course.category?.name || "",
    status: (course) => course.status || "",
    delivery_mode: (course) => deliveryModeLabel(course.delivery_mode) || "",
    amount: (course) => Number(course.amount) || 0,
    instructors: (course) =>
      course.instructors?.length ? course.instructors.map((i) => i.name).join(", ") : "",
    created_at: (course) => (course.created_at ? new Date(course.created_at) : null),
  };
  const sortedCourses = sortRows(items, sortConfig, courseSortAccessors);

  const totalPages = Math.max(1, Math.ceil(sortedCourses.length / PAGE_SIZE));
  const paginatedCourses = sortedCourses.slice(
    (page - 1) * PAGE_SIZE,
    page * PAGE_SIZE,
  );

  const handleDeleteConfirm = async () => {
    if (!deletingCourse) return;
    setIsDeleting(true);
    try {
      await deleteCourse(deletingCourse.id);
      toastSuccess("Course deleted successfully.");
      setDeletingCourse(null);
      refreshCourses();
    } catch (error) {
      toastError(getApiErrorMessage(error, "Unable to delete course."));
    } finally {
      setIsDeleting(false);
    }
  };

  const columns = [
    {
      key: "code",
      header: "Code",
      sortable: true,
      render: (course) => (
        <span className="text-cn-p-ink-2">{course.code || "—"}</span>
      ),
    },
    {
      key: "title",
      header: "Title",
      sortable: true,
      render: (course) => (
        <span className="font-semibold text-cn-p-ink">{course.title}</span>
      ),
    },
    {
      key: "category",
      header: "Category",
      sortable: true,
      render: (course) => course.category?.name || "—",
    },
    {
      key: "status",
      header: "Status",
      sortable: true,
      render: (course) => <StatusBadge tone="cobalt" size="lg" status={course.status} />,
    },
    {
      key: "delivery_mode",
      header: "Type",
      sortable: true,
      // "Read & watch" and "Teacher-led" do not say what they mean on their
      // own, and the sentence that does already exists in one place — the
      // same copy the course form shows under its type picker.
      render: (course) => {
        const badge = <DeliveryModeBadge tone="cobalt" mode={course.delivery_mode} />;
        const description = deliveryModeDescription(course.delivery_mode);
        // A mode saved before the field existed, or one from a newer server,
        // has no copy to explain it — the badge renders alone rather than
        // under an empty tooltip.
        return description ? <Tooltip label={description}>{badge}</Tooltip> : badge;
      },
    },
    {
      key: "amount",
      header: "Amount",
      sortable: true,
      render: (course) => (
        <span className="text-cn-p-ink-2">
          {formatAmount(course.amount)}
        </span>
      ),
    },
    {
      key: "instructors",
      header: "Instructors",
      sortable: true,
      render: (course) =>
        course.instructors?.length
          ? course.instructors.map((i) => i.name).join(", ")
          : "—",
    },
    {
      key: "created_at",
      header: "Created",
      sortable: true,
      render: (course) => formatDate(course.created_at),
    },
    {
      key: "actions",
      header: "Actions",
      render: (course) => (
        <ActionMenu
          actions={[
            {
              key: "view",
              label: "View details",
              icon: Eye,
              onSelect: () => setViewCourseId(course.id),
            },
            {
              key: "edit",
              label: "Edit",
              icon: Edit3,
              onSelect: () => setEditingCourse(course),
            },
            {
              key: "update-status",
              label: "Update status",
              icon: RefreshCw,
              onSelect: () => setStatusUpdatingCourse(course),
            },
            {
              key: "enroll",
              label: "Enroll student",
              icon: UserPlus,
              onSelect: () => setEnrollCourseId(course.id),
            },
            {
              key: "modules",
              label: "Manage modules",
              icon: Layers,
              onSelect: () => setManagingModulesCourse(course),
            },
            {
              key: "delete",
              label: "Delete",
              icon: Trash2,
              tone: "danger",
              onSelect: () => setDeletingCourse(course),
            },
          ]}
        />
      ),
    },
  ];

  return (
    <div className="grid grid-cols-[minmax(0,1fr)] gap-6">
      <PortalPageHead
        title="Courses"
        subtitle="The full catalog. Teachers build content; you control publishing and ownership."
      />

      <div className="flex flex-col gap-3 rounded-cn-p border border-cn-p-line bg-cn-p-card p-4 lg:flex-row lg:items-center lg:justify-between">
        <div className="flex flex-col sm:flex-row sm:flex-wrap sm:items-center gap-3 flex-1 min-w-0">
          <SearchBar tone="cobalt" size="lg"
            value={searchInput}
            onChange={setSearchInput}
            placeholder="Search courses by title..."
          />
          <div className="w-full sm:w-48 shrink-0">
            <SearchableSelect tone="cobalt" size="lg"
              placeholder="All Statuses"
              options={STATUS_FILTER_OPTIONS}
              value={statusFilter}
              onChange={setStatusFilter}
            />
          </div>
          <div className="w-full sm:w-48 shrink-0">
            <SearchableSelect tone="cobalt" size="lg"
              placeholder="All Categories"
              options={categoryFilterOptions}
              value={categoryFilter}
              onChange={setCategoryFilter}
            />
          </div>
          <div className="w-full sm:w-48 shrink-0">
            <SearchableSelect tone="cobalt" size="lg"
              placeholder="All Tags"
              options={tagFilterOptions}
              value={tagFilter}
              onChange={setTagFilter}
            />
          </div>
          <div className="w-full sm:w-48 shrink-0">
            <SearchableSelect tone="cobalt" size="lg"
              placeholder="All course types"
              options={DELIVERY_MODE_FILTER_OPTIONS}
              value={deliveryModeFilter}
              onChange={setDeliveryModeFilter}
            />
          </div>
        </div>

        <div className="flex flex-col sm:flex-row gap-2 shrink-0">
          <button
            type="button"
            onClick={openAiWizard}
            className="px-4 py-2.5 bg-cn-p-card hover:bg-cn-p-page text-cn-p-ink text-sm font-semibold rounded-xl border border-cn-p-line transition-all flex items-center gap-2"
            title="Generate a complete draft course with AI"
            aria-label="Generate a complete draft course with AI"
          >
            <Sparkles className="w-4 h-4" />
            Create with AI
          </button>
          <button
            type="button"
            onClick={() => setIsCreateModalOpen(true)}
            className="px-4 py-2.5 bg-cn-p-accent hover:bg-cn-p-accent-hover text-white text-sm font-semibold rounded-cn-p-sm transition-all flex items-center gap-2"
            title="Create a new course"
            aria-label="Create a new course"
          >
            <BookPlus className="w-4 h-4" />
            Add course
          </button>
        </div>
      </div>

      {aiBannerJob && (
        <AiGenerationBanner
          job={aiBannerJob}
          onOpen={openAiGeneration}
          onDismiss={() => dismissAiGeneration(aiBannerJob.id)}
        />
      )}

      <div ref={tableRef} className="bg-cn-p-card border border-cn-p-line rounded-cn-p overflow-hidden scroll-mt-28">
        <DataTable tone="cobalt" size="lg"
          columns={columns}
          rows={paginatedCourses}
          isLoading={status === "loading" || status === "idle"}
          error={status === "failed" ? error : null}
          onRetry={refreshCourses}
          emptyLabel="No courses found."
          onRowClick={(course) => setManagingModulesCourse(course)}
          sortConfig={sortConfig}
          onSortChange={toggleSort}
        />
        <div className="px-4 pb-4">

          <Pagination tone="cobalt" size="lg"
            page={page}
            totalPages={totalPages}
            onPageChange={changePage}
            totalLabel={`${items.length} course${items.length === 1 ? "" : "s"}`}
          />

        </div>
      </div>

      <CourseDetailModal
        isOpen={Boolean(viewCourseId)}
        onClose={() => {
          setViewCourseId(null);
          if (!searchParams.get("courseId")) return;
          const params = new URLSearchParams(searchParams.toString());
          params.delete("courseId");
          const query = params.toString();
          router.replace(query ? `${pathname}?${query}` : pathname, {
            scroll: false,
          });
        }}
        courseId={viewCourseId}
      />

      <EnrollStudentModal
        isOpen={Boolean(enrollCourseId)}
        onClose={() => setEnrollCourseId(null)}
        defaultCourseId={enrollCourseId}
        onEnrolled={() => loadEnrollments({ force: true })}
      />

      <ConfirmDialog
        isOpen={Boolean(deletingCourse)}
        onClose={() => setDeletingCourse(null)}
        onConfirm={handleDeleteConfirm}
        isConfirming={isDeleting}
        title="Delete course"
        message={`Are you sure you want to delete "${deletingCourse?.title}"? This cannot be undone.`}
        confirmLabel="Delete"
      />

      <CreateCourseModal
        isOpen={isCreateModalOpen || Boolean(editingCourse)}
        course={editingCourse}
        onClose={() => {
          setIsCreateModalOpen(false);
          setEditingCourse(null);
        }}
        onSaved={refreshCourses}
      />

      <AiCourseModal
        isOpen={isAiModalOpen}
        resumeJobId={aiResumeJobId}
        onClose={closeAiModal}
        onSaved={refreshCourses}
        onReviewCourse={(course) => setManagingModulesCourse(course)}
        onJobChanged={refetchAiGeneration}
        onResultSeen={dismissAiGeneration}
      />

      <UpdateCourseStatusModal
        isOpen={Boolean(statusUpdatingCourse)}
        course={statusUpdatingCourse}
        onClose={() => setStatusUpdatingCourse(null)}
        onUpdated={refreshCourses}
      />

      <ManageModulesModal
        isOpen={Boolean(managingModulesCourse)}
        onClose={() => setManagingModulesCourse(null)}
        course={managingModulesCourse}
      />
    </div>
  );
}

"use client";

import { useEffect, useState } from "react";
import { useQuery } from "@tanstack/react-query";
import { useSearchParams } from "next/navigation";
import { Check, GraduationCap, X } from "lucide-react";
import { useDebouncedValue } from "@/hooks/useDebouncedValue";
import {
  getAdminStudentApplicationSummary,
  getAdminStudentApplications,
} from "@/services/studentOnboardingService";
import { getApiErrorMessage } from "@/lib/apiErrors";
import { formatDate } from "@/lib/adminFormatters";
import { AGE_OF_MAJORITY, APPLICATION_STATUS } from "@/constants/studentOnboarding";
import Loader from "@/components/ui/Loader";
import Tooltip from "@/components/ui/Tooltip";
import SearchBar from "@/components/ui/SearchBar";
import Pagination from "@/components/ui/Pagination";
import StudentOnboardingDetailModal from "@/components/features/admin/StudentOnboardingDetailModal";
import PortalCard from "@/components/features/portal/shell/PortalCard";
import {
  PortalButton,
  PortalEmpty,
  PortalPageHead,
  PortalTabs,
  PortalToolbar,
  PortalToolbarCount,
} from "@/components/features/portal/shell/PortalUI";

const PAGE_SIZE = 10;

/**
 * The four tabs, and the statuses each one covers.
 *
 * Two of them span more than one status — an application waiting on an admin
 * is SUBMITTED or UNDER_REVIEW, and one waiting on the applicant is DRAFT or
 * CHANGES_REQUESTED — which is why the list endpoint takes a comma-separated
 * `status`. Doing it client-side would mean merging two paginated responses.
 */
const QUEUE_TABS = [
  {
    value: "awaiting",
    label: "Awaiting review",
    statuses: [APPLICATION_STATUS.SUBMITTED, APPLICATION_STATUS.UNDER_REVIEW],
    countKeys: ["AWAITING_REVIEW"],
  },
  {
    value: "approved",
    label: "Enrolled",
    statuses: [APPLICATION_STATUS.APPROVED],
    countKeys: [APPLICATION_STATUS.APPROVED],
  },
  {
    value: "drafting",
    label: "Still drafting",
    statuses: [APPLICATION_STATUS.DRAFT, APPLICATION_STATUS.CHANGES_REQUESTED],
    countKeys: [APPLICATION_STATUS.DRAFT, APPLICATION_STATUS.CHANGES_REQUESTED],
  },
  {
    value: "rejected",
    label: "Rejected",
    statuses: [APPLICATION_STATUS.REJECTED],
    countKeys: [APPLICATION_STATUS.REJECTED],
  },
];

function initialsOf(name) {
  const initials = (name || "")
    .trim()
    .split(/\s+/)
    .map((part) => part[0])
    .join("")
    .slice(0, 2)
    .toUpperCase();
  return initials || "?";
}

/**
 * The applicant's one-line summary: their level, their school, what they want
 * to work on, and when they applied.
 *
 * Every part is omitted when the application does not carry it rather than
 * printed as a dash, because this line is prose — "Grade 9 · Westview High ·
 * applied Nov 10" reads correctly, "— · — · applied Nov 10" does not.
 */
function summaryLine(row) {
  const parts = [];
  if (row.grade_level_display) parts.push(row.grade_level_display);
  if (row.school_name) parts.push(row.school_name);
  if (row.interest_pathway) parts.push(row.interest_pathway);
  const applied = row.submitted_at || row.created_at;
  if (applied) parts.push(`applied ${formatDate(applied)}`);
  return parts.join(" · ");
}

/**
 * The evidence an application carries, as chips on its row.
 *
 * The queue is triaged on these: an application with no video, or nothing
 * uploaded, is one a reviewer can set aside without opening it.
 *
 * **The age chip leads and the guardian chip reads from it**, which is what
 * this queue has that neither sibling does. A guardian is required of an
 * applicant under eighteen and merely welcome from one over it, so an empty
 * guardian column is a gap on one row and simply does not apply on the next —
 * a reviewer who could not tell the two apart would be chasing applications
 * that are already complete.
 */
function EvidenceChips({ row }) {
  const guardianCount = row.guardians_count ?? 0;
  const verifiedGuardians = row.verified_guardians_count ?? 0;
  const documents = row.documents_count ?? 0;
  // Every chip carries the sentence behind it (`hint`) — see `ui/Tooltip`.
  // Two of them are the ones a reviewer most needs explained, because what
  // they mean swaps with the applicant's age: "Guardian n/a" and "ID sent"
  // are both *complete*, and both read as gaps without the sentence.
  const chips = [
    {
      label: row.age === null || row.age === undefined ? "No age" : `Age ${row.age}`,
      ok: row.age !== null && row.age !== undefined,
      hint:
        row.age === null || row.age === undefined
          ? "No date of birth on this application yet, so it is treated as a minor's until there is one — that is the safe way round when we do not know."
          : row.is_minor
            ? `${row.age} years old, so an adult has to stand behind this application: a guardian, their confirmation and a photo of their own ID.`
            : `${row.age} years old, so this applicant carries their own government ID and a guardian is welcome rather than required.`,
    },
    {
      label: guardianCount
        ? `${guardianCount} guardian${guardianCount === 1 ? "" : "s"}`
        : row.is_minor
          ? "No guardian"
          : "Guardian n/a",
      // An adult applicant with nobody listed is complete, so the chip is not
      // flagged against them.
      ok: row.is_minor
        ? guardianCount > 0 && Boolean(row.guardian_consent_accepted)
        : true,
      hint: guardianCount
        ? row.guardian_consent_accepted
          ? `${guardianCount} parent or guardian listed, and the permission box is ticked.`
          : `${guardianCount} parent or guardian listed, but the permission box has not been ticked.`
        : row.is_minor
          ? `Nobody listed, and this applicant is under ${AGE_OF_MAJORITY} — the application is not complete without an adult.`
          : `Nobody listed, which is fine: this applicant is ${AGE_OF_MAJORITY} or over, and a guardian is optional for them.`,
    },
    // What counts as identity evidence swaps with the age, so the chip does
    // too: a minor's is the adult's confirmed ID, an adult's is their own
    // government ID. One chip rather than two, for the reason the guardian
    // chip above reads from `is_minor` — a reviewer must not be chasing the
    // half that does not apply.
    row.is_minor
      ? {
          label: verifiedGuardians > 0 ? "Adult's ID" : "No adult ID",
          ok: verifiedGuardians > 0,
          hint:
            verifiedGuardians > 0
              ? "An adult on this application both ticked their own confirmation and attached a photo of their ID. That is a minor's identity evidence — the applicant sends none of their own."
              : "No adult here has both ticked their confirmation and attached their ID. Either half on its own proves nothing, so this counts as missing.",
        }
      : {
          label: documents > 0 ? "ID sent" : "No ID",
          ok: documents > 0,
          hint:
            documents > 0
              ? `${documents} document${documents === 1 ? "" : "s"} attached. Whether one is the required government ID or driver's license is shown inside the application, not here.`
              : `No government ID or driver's license attached. This applicant is ${AGE_OF_MAJORITY} or over, so their own ID is what the application needs.`,
        },
    {
      label: "Video",
      ok: Boolean(row.has_verification_video),
      hint: row.has_verification_video
        ? "A video was uploaded. Watch it inside the application: it is the only thing that says whether this is a young person rather than an adult asking to join a cohort of minors."
        : "No verification video. Nothing confirms who is behind this application.",
    },
    {
      label: "Commitment",
      ok: Boolean(row.conduct_declaration_accepted),
      hint: row.conduct_declaration_accepted
        ? "This applicant agreed to how people treat each other here — tell an adult rather than cover for somebody, keep it on the platform, and bullying is never handled as a disagreement. The full wording is in the application."
        : "The conduct commitments have not been agreed to.",
    },
  ];

  return (
    <span className="flex flex-wrap items-center gap-1.5 pt-1">
      {chips.map((chip) => (
        <Tooltip key={chip.label} label={chip.hint}>
          <span
            className={`inline-flex items-center gap-1 rounded-full border px-2 py-0.5 text-[10px] ${
              chip.ok
                ? "border-cn-p-accent-soft bg-cn-p-ok-bg text-cn-p-accent"
                : "border-cn-p-line bg-cn-p-page text-cn-p-muted"
            }`}
          >
            {chip.ok ? <Check className="h-2.5 w-2.5" /> : <X className="h-2.5 w-2.5" />}
            {chip.label}
          </span>
        </Tooltip>
      ))}
    </span>
  );
}

/**
 * Admin → Student applications: the review queue for people who applied to
 * join Cool Nerdz.
 *
 * Shaped exactly like `TeacherOnboardingTab` and `AdvisorOnboardingTab` —
 * four tabs carrying their own counts, then one row per applicant with a
 * Review button — because the three queues are triaged the same way and an
 * admin moving between them should not have to learn a third screen. What
 * differs is what the rows say: the level and school lead the summary line,
 * and the age and guardian chips are what tell a reviewer at a glance whether
 * an empty guardian column is a gap.
 */
export default function StudentOnboardingTab() {
  const searchParams = useSearchParams();
  const [activeTab, setActiveTab] = useState(QUEUE_TABS[0].value);
  const [searchInput, setSearchInput] = useState("");
  const debouncedSearch = useDebouncedValue(searchInput, 300);
  const [page, setPage] = useState(1);
  const [selectedId, setSelectedId] = useState(null);

  // A notification about a submitted application deep-links straight to it.
  const requestedId = searchParams.get("application");
  useEffect(() => {
    if (requestedId) setSelectedId(Number(requestedId));
  }, [requestedId]);

  const tab = QUEUE_TABS.find((entry) => entry.value === activeTab) ?? QUEUE_TABS[0];

  const { data, isLoading, isError, error, refetch } = useQuery({
    queryKey: ["student-onboarding", "admin", activeTab, page, debouncedSearch],
    queryFn: async () => {
      const response = await getAdminStudentApplications({
        page,
        pageSize: PAGE_SIZE,
        status: tab.statuses.join(","),
        search: debouncedSearch || undefined,
      });
      return response?.data || { count: 0, results: [] };
    },
  });

  const summaryQuery = useQuery({
    queryKey: ["student-onboarding", "admin", "summary"],
    queryFn: async () => (await getAdminStudentApplicationSummary())?.data || {},
  });

  const countFor = (entry) =>
    entry.countKeys.reduce((total, key) => total + (summaryQuery.data?.[key] ?? 0), 0);

  const applications = data?.results || [];
  const total = data?.count || 0;
  const totalPages = Math.max(1, Math.ceil(total / PAGE_SIZE));

  return (
    <div className="grid grid-cols-[minmax(0,1fr)] gap-6">
      <PortalPageHead
        title="Student applications"
        subtitle="People who applied to join Cool Nerdz."
      />

      <PortalCard className="overflow-hidden">
        <div className="px-4">
          <PortalTabs
            ariaLabel="Application status"
            value={activeTab}
            onChange={(value) => {
              setActiveTab(value);
              setPage(1);
            }}
            options={QUEUE_TABS.map((entry) => ({
              value: entry.value,
              label: entry.label,
              // Only once the summary has landed, so a tab never reads "0"
              // while its own list is still loading.
              count: summaryQuery.data ? countFor(entry) : undefined,
            }))}
          />
        </div>

        <PortalToolbar>
          <SearchBar
            tone="cobalt"
            size="lg"
            value={searchInput}
            onChange={(value) => {
              setSearchInput(value);
              setPage(1);
            }}
            // Searchable by a guardian's name and email too: a parent writing
            // in gives their own, not the applicant's.
            placeholder="Search by name, school, pathway or guardian"
            className="w-full sm:w-[280px]"
          />
          <PortalToolbarCount>
            {total} application{total === 1 ? "" : "s"}
          </PortalToolbarCount>
        </PortalToolbar>

        {isLoading ? (
          <div className="p-10">
            <Loader tone="cobalt" fullScreen={false} label="Loading applications..." />
          </div>
        ) : isError ? (
          <PortalEmpty
            icon={GraduationCap}
            title="We couldn't load the applications"
            text={getApiErrorMessage(error, "Unable to load student applications.")}
          >
            <PortalButton size="sm" onClick={() => refetch()} className="mt-2">
              Retry
            </PortalButton>
          </PortalEmpty>
        ) : applications.length === 0 ? (
          <PortalEmpty
            icon={GraduationCap}
            title="No applications here"
            text={
              debouncedSearch
                ? "No application matches that search."
                : "Applications appear here as students submit them."
            }
          />
        ) : (
          <>
            <ul className="m-0 list-none px-5 py-0">
              {applications.map((row) => {
                const name = row.student_name || row.student_email || "Applicant";
                const summary = summaryLine(row);
                return (
                  <li
                    key={row.id}
                    className="flex items-center gap-4 border-t border-cn-p-line py-4 first:border-t-0"
                  >
                    <span
                      aria-hidden="true"
                      className="grid h-10 w-10 flex-none place-items-center rounded-full bg-cn-p-soft text-[13px] font-bold text-cn-p-soft-ink"
                    >
                      {initialsOf(name)}
                    </span>
                    <span className="grid min-w-0 flex-1 gap-0.5">
                      <b className="truncate font-semibold text-cn-p-ink">{name}</b>
                      {summary && (
                        <span className="truncate text-sm text-cn-p-muted">{summary}</span>
                      )}
                      <EvidenceChips row={row} />
                    </span>
                    <PortalButton
                      variant="sec"
                      size="sm"
                      onClick={() => setSelectedId(row.id)}
                      className="flex-none"
                      aria-label={`Review ${name}'s application`}
                    >
                      Review
                    </PortalButton>
                  </li>
                );
              })}
            </ul>

            <div className="px-4 pb-4">
              <Pagination
                tone="cobalt"
                size="lg"
                page={page}
                totalPages={totalPages}
                onPageChange={setPage}
                totalLabel={`${total} application${total === 1 ? "" : "s"}`}
              />
            </div>
          </>
        )}
      </PortalCard>

      <StudentOnboardingDetailModal
        isOpen={Boolean(selectedId)}
        onClose={() => setSelectedId(null)}
        applicationId={selectedId}
      />
    </div>
  );
}

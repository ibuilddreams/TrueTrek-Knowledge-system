"use client";

import { useEffect, useState } from "react";
import { useQuery } from "@tanstack/react-query";
import { useSearchParams } from "next/navigation";
import { Check, GraduationCap, Handshake, X } from "lucide-react";
import { useDebouncedValue } from "@/hooks/useDebouncedValue";
import {
  getAdminAdvisorApplicationSummary,
  getAdminAdvisorApplications,
} from "@/services/advisorOnboardingService";
import { getApiErrorMessage } from "@/lib/apiErrors";
import { formatDate } from "@/lib/adminFormatters";
import {
  APPLICATION_ORIGIN,
  APPLICATION_STATUS,
} from "@/constants/advisorOnboarding";
import Loader from "@/components/ui/Loader";
import Tooltip from "@/components/ui/Tooltip";
import SearchBar from "@/components/ui/SearchBar";
import Pagination from "@/components/ui/Pagination";
import AdvisorOnboardingDetailModal from "@/components/features/admin/AdvisorOnboardingDetailModal";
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
    label: "On the council",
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
 * The applicant's one-line summary: the seat they want, what they do, how long
 * they have done it, and when they applied.
 *
 * Every part is omitted when the application does not carry it rather than
 * printed as a dash, because this line is prose — "Legal · Partner · applied
 * Nov 10" reads correctly, "— · — · applied Nov 10" does not.
 */
function summaryLine(row) {
  const parts = [];
  if (row.advisory_category) parts.push(row.advisory_category);
  if (row.headline) parts.push(row.headline);
  if (row.years_of_experience || row.years_of_experience === 0) {
    parts.push(`${row.years_of_experience} year${row.years_of_experience === 1 ? "" : "s"}`);
  }
  const applied = row.submitted_at || row.created_at;
  if (applied) parts.push(`applied ${formatDate(applied)}`);
  return parts.join(" · ");
}

/**
 * The evidence an application carries, as chips on its row.
 *
 * The queue is triaged on these: an application with no video, or nothing
 * listed under where they practise, is one a reviewer can set aside without
 * opening it. **Safeguarding is a chip of its own** and is the one this queue
 * has that the teacher queue does not — an advisor meets a young person
 * alone, and an application that has not accepted those terms is not an
 * application at all.
 */
function EvidenceChips({ row }) {
  const practices = row.practices_count ?? 0;
  const documents = row.credentials_count ?? 0;
  // Every chip carries the sentence behind it (`hint`), because five words in
  // a row are read as a score rather than as five different questions — see
  // `ui/Tooltip`. Safeguarding's says what was actually agreed to, since
  // "signed" on its own tells a reviewer nothing about what was signed.
  const chips = [
    {
      label: `${practices} practice`,
      ok: practices > 0,
      hint:
        practices > 0
          ? `${practices} place${practices === 1 ? "" : "s"} listed where this advisor practices or has practiced. Whether any of them is current — which is what the application requires — is shown inside, not here.`
          : "Nowhere listed where this advisor practices or has practiced. There is nothing here a reviewer can check against.",
    },
    {
      label: `${documents} documents`,
      ok: documents > 0,
      hint:
        documents > 0
          ? `${documents} document${documents === 1 ? "" : "s"} attached. Whether one of them is the required licence or resume is shown inside the application, not here.`
          : "No professional licence, resume or anything else attached.",
    },
    {
      label: "Video",
      ok: Boolean(row.has_verification_video),
      hint: row.has_verification_video
        ? "A video was uploaded. Watch it inside the application and check the face and the spoken code against the documents."
        : "No verification video. Nothing ties the documents to the person who sent them.",
    },
    {
      label: "Identity",
      ok: Boolean(row.identity_declaration_accepted),
      hint: row.identity_declaration_accepted
        ? "This advisor signed the declaration that the video and the documents are their own."
        : "The identity declaration has not been signed.",
    },
    {
      label: "Safeguarding",
      ok: Boolean(row.safeguarding_declaration_accepted),
      hint: row.safeguarding_declaration_accepted
        ? "This advisor agreed to the safeguarding commitments — meetings stay on the platform and never private, harm is reported the same day, nothing is sold in a meeting, and no student is recorded or identified. The full wording is in the application."
        : "The safeguarding commitments have not been agreed to. An advisor meets a young person alone, so this one is not optional.",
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
 * Admin → Advisor applications: the review queue for people who applied to
 * join the advisory council.
 *
 * Shaped exactly like `TeacherOnboardingTab` — four tabs carrying their own
 * counts, then one row per applicant with a Review button — because the two
 * queues are triaged the same way and an admin moving between them should not
 * have to learn a second screen. What differs is what the rows say: the seat
 * they are applying for leads the summary line, and safeguarding is a chip.
 */
export default function AdvisorOnboardingTab() {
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
    queryKey: ["advisor-onboarding", "admin", activeTab, page, debouncedSearch],
    queryFn: async () => {
      const response = await getAdminAdvisorApplications({
        page,
        pageSize: PAGE_SIZE,
        status: tab.statuses.join(","),
        search: debouncedSearch || undefined,
      });
      return response?.data || { count: 0, results: [] };
    },
  });

  const summaryQuery = useQuery({
    queryKey: ["advisor-onboarding", "admin", "summary"],
    queryFn: async () => (await getAdminAdvisorApplicationSummary())?.data || {},
  });

  const countFor = (entry) =>
    entry.countKeys.reduce((total, key) => total + (summaryQuery.data?.[key] ?? 0), 0);

  const applications = data?.results || [];
  const total = data?.count || 0;
  const totalPages = Math.max(1, Math.ceil(total / PAGE_SIZE));

  return (
    <div className="grid grid-cols-[minmax(0,1fr)] gap-6">
      <PortalPageHead
        title="Advisor applications"
        subtitle="People who applied to join the Cool Nerdz advisory council."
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
            placeholder="Search by name, speciality or firm"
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
            icon={Handshake}
            title="We couldn't load the applications"
            text={getApiErrorMessage(error, "Unable to load advisor applications.")}
          >
            <PortalButton size="sm" onClick={() => refetch()} className="mt-2">
              Retry
            </PortalButton>
          </PortalEmpty>
        ) : applications.length === 0 ? (
          <PortalEmpty
            icon={Handshake}
            title="No applications here"
            text={
              debouncedSearch
                ? "No application matches that search."
                : "Applications appear here as advisors submit them."
            }
          />
        ) : (
          <>
            <ul className="m-0 list-none px-5 py-0">
              {applications.map((row) => {
                const name = row.advisor_name || row.advisor_email || "Applicant";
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
                      {row.origin === APPLICATION_ORIGIN.EXISTING_TEACHER && (
                        /* Who the applicant already is here. A teacher on the
                           platform has a history a reviewer can look at — their
                           courses, their classes, their students — which is
                           worth knowing before opening the application, and is
                           never a reason to check it less closely: being
                           approved to teach a course says nothing about
                           sitting alone on video with one young person. */
                        <span className="inline-flex w-fit items-center gap-1 rounded-full border border-cn-p-line bg-cn-p-page px-2 py-0.5 text-[10px] text-cn-p-ink-2">
                          <GraduationCap aria-hidden="true" className="h-2.5 w-2.5" />
                          Already teaching here
                        </span>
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

      <AdvisorOnboardingDetailModal
        isOpen={Boolean(selectedId)}
        onClose={() => setSelectedId(null)}
        applicationId={selectedId}
      />
    </div>
  );
}

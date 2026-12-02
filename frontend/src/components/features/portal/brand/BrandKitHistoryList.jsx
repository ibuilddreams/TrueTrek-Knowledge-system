"use client";

import { useState } from "react";
import { useQuery } from "@tanstack/react-query";
import { AlertCircle, Sparkles } from "lucide-react";
import { getBrandKits } from "@/services/brandValidatorService";
import { getApiErrorMessage } from "@/lib/apiErrors";
import { formatDateTime } from "@/lib/adminFormatters";
import { INTRO_STATUS_LABELS, INTRO_STATUS_TONES } from "@/lib/brandKit";
import Pagination from "@/components/ui/Pagination";
import Loader from "@/components/ui/Loader";
import PortalCard, { PortalCardHead } from "../shell/PortalCard";
import {
  PortalButton,
  PortalEmpty,
  PortalPill,
  PortalTable,
  PortalTd,
  PortalTh,
  PortalTr,
} from "../shell/PortalUI";

const PAGE_SIZE = 10;

const STATUS_TONES = { COMPLETED: "ok", PROCESSING: "warn", PENDING: "warn", FAILED: "bad" };

/** Every kit this student has built. A row opens the kit it names. */
export default function BrandKitHistoryList({ onOpenKit }) {
  const [page, setPage] = useState(1);

  const { data, isLoading, isError, error, refetch } = useQuery({
    queryKey: ["brand-kits", page],
    queryFn: async () => {
      const response = await getBrandKits({ page, pageSize: PAGE_SIZE });
      return response?.data || { count: 0, results: [] };
    },
  });

  const rows = data?.results || [];
  const count = data?.count || 0;
  const totalPages = Math.max(1, Math.ceil(count / PAGE_SIZE));

  if (isLoading) {
    return (
      <PortalCard className="p-10">
        <Loader fullScreen={false} tone="cobalt" label="Loading your kits..." />
      </PortalCard>
    );
  }

  if (isError) {
    return (
      <PortalCard className="flex flex-col items-center gap-3 p-10 text-center">
        <span className="grid h-10 w-10 place-items-center rounded-cn-p-sm bg-cn-p-bad-bg text-cn-p-bad">
          <AlertCircle className="h-5 w-5" />
        </span>
        <p className="text-sm text-cn-p-ink-2">
          {getApiErrorMessage(error, "Unable to load your kits.")}
        </p>
        <PortalButton size="sm" onClick={() => refetch()}>
          Retry
        </PortalButton>
      </PortalCard>
    );
  }

  if (rows.length === 0) {
    return (
      <PortalCard>
        <PortalEmpty
          icon={Sparkles}
          title="No kits yet"
          text="Answer the questions and your first media kit shows up here."
        />
      </PortalCard>
    );
  }

  return (
    <PortalCard>
      <PortalCardHead title="Your kits" />
      <PortalTable>
        <thead>
          <tr>
            <PortalTh>Kit</PortalTh>
            <PortalTh>Built</PortalTh>
            <PortalTh align="right">Score</PortalTh>
            <PortalTh>Status</PortalTh>
          </tr>
        </thead>
        <tbody>
          {rows.map((row) => {
            const isDone = row.status === "COMPLETED";
            return (
              <PortalTr key={row.id} onOpen={() => onOpenKit?.(row.id)}>
                <PortalTd>
                  <span className="block min-w-0">
                    <b className="block truncate font-semibold text-cn-p-ink">
                      {row.athlete_name || "Media kit"}
                    </b>
                    {row.tagline && (
                      <span className="block truncate text-[11px] text-cn-p-ink-2">
                        {row.tagline}
                      </span>
                    )}
                  </span>
                </PortalTd>
                <PortalTd className="text-sm whitespace-nowrap text-cn-p-ink-2">
                  {formatDateTime(row.created_at)}
                </PortalTd>
                <PortalTd align="right" numeric>
                  {typeof row.score === "number" ? (
                    <b className="font-bold text-cn-p-ink">{row.score}/100</b>
                  ) : (
                    <span className="text-cn-p-ink-2">&mdash;</span>
                  )}
                </PortalTd>
                <PortalTd>
                  <span className="inline-flex flex-wrap items-center gap-1.5">
                    <PortalPill tone={STATUS_TONES[row.status] || "neutral"}>
                      {row.status
                        ? row.status.charAt(0) + row.status.slice(1).toLowerCase()
                        : "—"}
                    </PortalPill>
                    {isDone && row.intro_status && row.intro_status !== "NOT_SHARED" && (
                      <PortalPill tone={INTRO_STATUS_TONES[row.intro_status] || "neutral"}>
                        {INTRO_STATUS_LABELS[row.intro_status]}
                      </PortalPill>
                    )}
                  </span>
                </PortalTd>
              </PortalTr>
            );
          })}
        </tbody>
      </PortalTable>

      <div className="px-5 pb-4">
        <Pagination
          size="lg"
          tone="cobalt"
          page={page}
          totalPages={totalPages}
          onPageChange={setPage}
          totalLabel={`${count} kit${count === 1 ? "" : "s"}`}
        />
      </div>
    </PortalCard>
  );
}

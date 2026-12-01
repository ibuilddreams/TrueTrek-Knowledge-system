"use client";

import { AlertCircle, ArrowLeft, CalendarCheck, Flame, Trophy } from "lucide-react";
import { useStreakCalendar } from "@/hooks/student/useStreakCalendar";
import { getApiErrorMessage } from "@/lib/apiErrors";
import { formatPlainDate } from "@/lib/adminFormatters";
import Loader from "@/components/ui/Loader";
import StatCard from "@/components/ui/StatCard";
import PortalCard from "../shell/PortalCard";
import { PortalButton, PortalKicker } from "../shell/PortalUI";
import YearStreakCalendar from "../streak/YearStreakCalendar";

// The dedicated Streak page, reached from the portal header's streak chip.
// It lives apart from Daily Activity so a full year of history is only
// fetched when a student actually asks to see it.
//
// On the cobalt portal design: it was the last student screen still drawn in
// the old porcelain palette (cream card, gold squares, moss buttons), which
// made it the one page that looked like a different product when reached
// from the header chip. `StatCard` already carried a `tone="cobalt"` tile —
// it simply was never asked for here.
function BackToPortalLink({ onBack }) {
  if (!onBack) return null;
  // Wrapped, because a bare button is a grid child here and would stretch
  // the full width of the column.
  return (
    <div>
      <PortalButton variant="sec" size="sm" onClick={onBack}>
        <ArrowLeft className="h-3.5 w-3.5" />
        Back to dashboard
      </PortalButton>
    </div>
  );
}

export default function StreakTab({ onBack }) {
  const { data, isLoading, isError, error, refetch } = useStreakCalendar();

  if (isLoading) {
    return (
      <div className="grid gap-4">
        <BackToPortalLink onBack={onBack} />
        <PortalCard className="flex min-h-[40vh] items-center justify-center p-6">
          <Loader fullScreen={false} tone="portal" label="Loading your streak history..." />
        </PortalCard>
      </div>
    );
  }

  if (isError || !data) {
    return (
      <div className="grid gap-4">
        <BackToPortalLink onBack={onBack} />
        <PortalCard className="p-6">
          <div className="flex flex-col items-center justify-center gap-3 py-10 text-center">
            <span className="grid h-12 w-12 place-items-center rounded-cn-p-sm bg-cn-p-bad-bg text-cn-p-bad">
              <AlertCircle className="h-5 w-5" />
            </span>
            <p className="text-sm text-cn-p-ink-2">
              {getApiErrorMessage(error, "Unable to load your streak history.")}
            </p>
            <PortalButton size="sm" onClick={() => refetch()}>
              Retry
            </PortalButton>
          </div>
        </PortalCard>
      </div>
    );
  }

  return (
    <div className="grid gap-5">
      <BackToPortalLink onBack={onBack} />

      <div className="grid grid-cols-1 gap-4 sm:grid-cols-3">
        <StatCard
          tone="cobalt"
          label="Current streak"
          value={`${data.current_streak} ${data.current_streak === 1 ? "day" : "days"}`}
          icon={Flame}
          accent="amber"
        />
        <StatCard
          tone="cobalt"
          label="Longest streak"
          value={`${data.longest_streak} ${data.longest_streak === 1 ? "day" : "days"}`}
          icon={Trophy}
          accent="emerald"
        />
        <StatCard
          tone="cobalt"
          label="Active days"
          value={data.total_active_days}
          icon={CalendarCheck}
          accent="stone"
          hint={`Since ${formatPlainDate(data.start_date)}`}
        />
      </div>

      <PortalCard className="p-5 sm:p-6">
        <div className="mb-5 flex flex-wrap items-center justify-between gap-3">
          <PortalKicker className="flex items-center gap-1.5">
            <Flame className="h-3.5 w-3.5 text-cn-p-accent" />
            Daily drill activity
          </PortalKicker>
          <div className="flex items-center gap-1.5 text-[11px] font-semibold text-cn-p-muted">
            <span>Missed</span>
            <span className="h-3 w-3 rounded-[3px] border border-cn-p-line bg-cn-p-page" />
            <span className="h-3 w-3 rounded-[3px] border border-cn-p-accent bg-cn-p-accent" />
            <span>Completed</span>
          </div>
        </div>

        <YearStreakCalendar days={data.days} />
      </PortalCard>
    </div>
  );
}

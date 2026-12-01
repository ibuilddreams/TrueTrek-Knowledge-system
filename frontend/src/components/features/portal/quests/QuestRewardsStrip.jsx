"use client";

import { useQuery } from "@tanstack/react-query";
import { ArrowRight, Gift } from "lucide-react";
import { getRewardsCatalog } from "@/services/rewardsService";
import PortalCard, { PortalBar } from "../shell/PortalCard";
import { PortalButton } from "../shell/PortalUI";

/**
 * The "rewards" element the brief lists alongside task cards and progress:
 * what the reward points a student just earned are actually for.
 *
 * Shows the live balance and the next reward within reach, so the daily
 * tasks ladder up to something concrete rather than an abstract score.
 */
export default function QuestRewardsStrip({ onOpenRewards }) {
  const { data } = useQuery({
    queryKey: ["rewards", "catalog"],
    queryFn: async () => {
      const response = await getRewardsCatalog();
      return response?.data || { balance: 0, rewards: [] };
    },
  });

  const balance = data?.balance ?? 0;
  const rewards = data?.rewards || [];

  // The cheapest reward they can't afford yet — the one worth chasing. If
  // they can afford everything, celebrate that instead of inventing a goal.
  const nextReward = rewards
    .filter((reward) => reward.points_required > balance)
    .sort((a, b) => a.points_required - b.points_required)[0];

  const pointsAway = nextReward ? nextReward.points_required - balance : 0;
  const progressPercent = nextReward
    ? Math.min(100, Math.round((balance / nextReward.points_required) * 100))
    : 100;

  return (
    <PortalCard className="relative overflow-hidden p-5">
      <div className="flex items-start gap-4">
        <span className="grid h-11 w-11 flex-none place-items-center rounded-cn-p-sm bg-cn-p-warn-bg text-cn-p-warn">
          <Gift className="h-5 w-5" />
        </span>

        <div className="min-w-0 flex-1">
          <div className="flex flex-wrap items-baseline gap-x-2">
            <p className="text-sm text-cn-p-ink-2">Your reward points</p>
            <p className="text-lg font-bold tabular-nums text-cn-p-ink">
              {balance.toLocaleString()}
              <span className="ml-1 text-sm font-normal text-cn-p-ink-2">reward pts</span>
            </p>
          </div>

          {nextReward ? (
            <>
              <p className="mt-1.5 text-sm leading-relaxed text-cn-p-ink-2">
                <span className="font-semibold text-cn-p-ink">
                  {pointsAway.toLocaleString()} reward points
                </span>{" "}
                away from <span className="font-semibold text-cn-p-ink">{nextReward.name}</span>
              </p>
              <div
                className="mt-2.5"
                role="progressbar"
                aria-valuenow={progressPercent}
                aria-valuemin={0}
                aria-valuemax={100}
                aria-label={`Progress toward ${nextReward.name}`}
              >
                <PortalBar value={progressPercent} />
              </div>
            </>
          ) : (
            <p className="mt-1.5 text-sm leading-relaxed text-cn-p-ink-2">
              {rewards.length > 0
                ? "You can afford every reward in the catalog — go spend them."
                : "Earn reward points by completing your daily quests."}
            </p>
          )}
        </div>

        <PortalButton variant="sec" size="sm" onClick={onOpenRewards} className="flex-none">
          Rewards
          <ArrowRight className="h-3.5 w-3.5" />
        </PortalButton>
      </div>
    </PortalCard>
  );
}

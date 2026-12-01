"use client";

import { PortalKv, PortalKvItem } from "../shell/PortalUI";

/**
 * The four-up stat readout at the top of the quest dashboard — the brief's
 * "progress tracking, completed quests, points, streaks" in one row.
 *
 * Everything a student earns is called **reward points** in full, here and
 * everywhere else they are mentioned. A bare "points" reads as a score on
 * the quest just finished rather than as the balance that buys something
 * out of the rewards catalog, which is the one thing they are for.
 *
 * Rendered with the portal's own `.kv` tiles rather than a bespoke row of
 * oversized numerals: this is the same kind of readout as the drill tab's
 * "Your drill record", the two sit behind one tab strip, and a second type
 * scale across that boundary is what made the two halves of Daily activity
 * look like two products.
 */
export default function QuestStatStrip({ stats }) {
  const items = [
    {
      label: "Reward points today",
      value: (stats?.points_today ?? 0).toLocaleString(),
    },
    {
      label: "Day streak",
      value: stats?.current_streak ?? 0,
    },
    {
      label: "Done today",
      value: `${stats?.completed_today ?? 0} / ${stats?.assigned_today ?? 0}`,
    },
    { label: "All time", value: (stats?.total_completed ?? 0).toLocaleString() },
  ];

  return (
    <PortalKv columns={4}>
      {items.map((item) => (
        <PortalKvItem key={item.label} label={item.label} value={item.value} />
      ))}
    </PortalKv>
  );
}

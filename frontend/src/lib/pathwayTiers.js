// Pathway > Tier > Course — the one place a pathway's flat course list is
// turned into the bands the client's curriculum sheets describe.
//
// The API sends the two halves separately: `pathway_tiers` (the bands, in
// order) and `courses` (every attached course, each carrying the `tier` id it
// is filed under, already sorted band-first by the server). They arrive flat
// rather than nested so that every existing reader of `courses` keeps working
// and a course filed under no band still has somewhere to appear — which is
// what this function gives it.
//
// Note the name. A pathway payload *also* carries `tiers`, and that means
// something else entirely: the rungs of the `tiers` app's nine-step ladder
// that the pathway hangs from. These are the bands inside it.

// What an untiered group is called. A pathway with no bands at all shows one
// group with no heading, which reads as the plain list it was before tiers;
// a pathway that has bands and a few stragglers names the group, because
// "the rest" is a real answer and hiding those courses would lose them.
export const UNTIERED_GROUP_LABEL = "More courses";

/**
 * Groups a pathway's courses into its tiers.
 *
 * @param {Array} courses      `pathway.courses` — each `{ id, course, tier, order }`.
 * @param {Array} tiers        `pathway.pathway_tiers` — each `{ id, name, focus_area, order }`.
 * @returns {Array} groups, in reading order, each
 *   `{ key, tier, label, focusArea, courses, isUntiered }`.
 *   `tier` is null on the trailing group of unfiled courses, which is omitted
 *   when every course is filed.
 */
export function groupCoursesByTier(courses = [], tiers = []) {
  // The list is taken in the order it arrives, never re-sorted on `order`.
  // The server already sorts `courses` band-first (`PATHWAY_COURSE_ORDERING`),
  // and the admin screen hands this an optimistically reordered list whose
  // rows still carry their old `order` values — sorting here would snap that
  // preview back to the server's last answer on every drag.
  const entries = [...(courses || [])];
  const orderedTiers = [...(tiers || [])].sort((a, b) => (a.order || 0) - (b.order || 0));

  if (orderedTiers.length === 0) {
    if (entries.length === 0) return [];
    return [
      {
        key: "untiered",
        tier: null,
        label: "",
        focusArea: "",
        courses: entries,
        isUntiered: true,
      },
    ];
  }

  const byTierId = new Map(orderedTiers.map((tier) => [tier.id, []]));
  const unfiled = [];
  entries.forEach((entry) => {
    const bucket = byTierId.get(entry.tier);
    if (bucket) bucket.push(entry);
    else unfiled.push(entry);
  });

  const groups = orderedTiers.map((tier) => ({
    key: `tier-${tier.id}`,
    tier,
    // Older DBs still hold "Level N:" band names; the UI always says Tier.
    label: String(tier.name || "").replace(/^Level\s+/i, "Tier "),
    focusArea: tier.focus_area || "",
    courses: byTierId.get(tier.id) || [],
    isUntiered: false,
  }));

  if (unfiled.length > 0) {
    groups.push({
      key: "untiered",
      tier: null,
      label: UNTIERED_GROUP_LABEL,
      focusArea: "",
      courses: unfiled,
      isUntiered: true,
    });
  }

  return groups;
}

/**
 * The running number a course carries on the pathway page — its position in
 * the whole bundle, not within its band, so "course 34 of 50" stays true
 * however the bands are drawn.
 */
export function numberCoursesAcrossGroups(groups) {
  let running = 0;
  return groups.map((group) => ({
    ...group,
    courses: group.courses.map((entry) => {
      running += 1;
      return { entry, position: running };
    }),
  }));
}

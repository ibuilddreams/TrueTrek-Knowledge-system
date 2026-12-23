// Bundle discount stops at the highest pathway count that still has a rule.
// The cart reads that count from the live rules so the note stays true if an
// admin changes which bundle sizes are discounted.

export function maxBundleDiscountCount(rules = []) {
  const counts = rules
    .filter((rule) => Number(rule.discount_percent) > 0)
    .map((rule) => Number(rule.pathway_count))
    .filter((count) => Number.isFinite(count) && count > 0);
  return counts.length ? Math.max(...counts) : 0;
}

export function bundleDiscountLimitNote(selectedCount, maxCount) {
  if (!maxCount || selectedCount < 2) return "";
  if (selectedCount > maxCount) {
    return `Bundle discount applies to up to ${maxCount} pathways. This selection is at full price.`;
  }
  return `Bundle discount applies to up to ${maxCount} pathways.`;
}

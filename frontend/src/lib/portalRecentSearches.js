/**
 * Recent portal topbar searches, kept in localStorage the same way the guest
 * cart keeps a small browser-side list (`guestCourseStore`): one key, a short
 * JSON array, and a silent no-op when storage is blocked.
 *
 * Scoped by role so a teacher and a student on the same machine do not share
 * each other's history. The topbar is the only writer.
 */

const MAX_RECENT = 8;

function storageKey(role) {
  return `cn-portal-recent-searches:${role || "unknown"}`;
}

export function getPortalRecentSearches(role) {
  if (typeof window === "undefined") return [];
  try {
    const parsed = JSON.parse(window.localStorage.getItem(storageKey(role)) || "[]");
    if (!Array.isArray(parsed)) return [];
    return parsed
      .filter((entry) => typeof entry === "string" && entry.trim())
      .map((entry) => entry.trim())
      .slice(0, MAX_RECENT);
  } catch {
    return [];
  }
}

export function pushPortalRecentSearch(role, query) {
  const trimmed = String(query || "").trim();
  if (!trimmed || typeof window === "undefined") return getPortalRecentSearches(role);

  const next = [
    trimmed,
    ...getPortalRecentSearches(role).filter(
      (entry) => entry.toLowerCase() !== trimmed.toLowerCase(),
    ),
  ].slice(0, MAX_RECENT);

  try {
    window.localStorage.setItem(storageKey(role), JSON.stringify(next));
  } catch {
    // Storage blocked or full — the session still got the navigation.
  }
  return next;
}

export function removePortalRecentSearch(role, query) {
  const trimmed = String(query || "").trim().toLowerCase();
  if (!trimmed || typeof window === "undefined") return getPortalRecentSearches(role);

  const next = getPortalRecentSearches(role).filter(
    (entry) => entry.toLowerCase() !== trimmed,
  );

  try {
    window.localStorage.setItem(storageKey(role), JSON.stringify(next));
  } catch {
    // ignore
  }
  return next;
}

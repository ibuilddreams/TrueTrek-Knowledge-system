"use client";

/**
 * Messaging avatar corner dot: green while the other person is online,
 * gray when they are not.
 *
 * `isOnline` comes from the messaging API (`users.presence` — recent
 * `last_seen_at` plus an ACTIVE account). Logout clears last_seen so the
 * dot goes gray immediately. Deactivated / suspended accounts stay gray.
 */
export default function AccountStatusDot({
  isOnline,
  accountStatus,
  className = "",
}) {
  const accountActive = String(accountStatus || "").toUpperCase() === "ACTIVE";
  const active =
    typeof isOnline === "boolean" ? Boolean(isOnline) && accountActive : accountActive;

  return (
    <span
      aria-label={active ? "Online" : "Offline"}
      title={active ? "Online" : "Offline"}
      className={`pointer-events-none absolute right-0 bottom-0 h-2.5 w-2.5 rounded-full border-2 border-white ${
        active ? "bg-cn-p-ok" : "bg-cn-p-muted"
      } ${className}`}
    />
  );
}
